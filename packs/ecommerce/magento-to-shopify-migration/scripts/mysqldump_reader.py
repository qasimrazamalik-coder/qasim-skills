#!/usr/bin/env python3
"""Read Magento tables straight from a mysqldump file. No MySQL server needed.

A full Magento dump is often tens of GB. You rarely need more than ~40 catalog tables,
so this reads the dump as a stream and never loads it whole:

    python mysqldump_reader.py list    --src dump.sql.gz
    python mysqldump_reader.py extract --src dump.sql.gz --dst tables/ url_rewrite store ...
    python mysqldump_reader.py csv     --src tables/url_rewrite.sql --out url_rewrite.csv

`extract` is a single pass: ask for every table you need at once, because reading the
dump again costs as much as the first time. It accepts .sql, .sql.gz and .zip.

As a library:

    from mysqldump_reader import iter_rows
    for row in iter_rows(Path("tables/url_rewrite.sql")):
        print(row["request_path"], row["target_path"])

Why no SQL parser: mysqldump emits a narrow, predictable subset. What naive parsers get
wrong is MySQL string escaping and commas or parentheses inside values (product
descriptions are full of both); that part is handled carefully here.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import gzip
import re
import sys
import zipfile
from pathlib import Path
from typing import IO, Iterator

# MySQL escapes with a backslash. \0 and \Z do not mean what they mean in Python.
_UNESCAPE = {"0": "\0", "b": "\b", "n": "\n", "r": "\r", "t": "\t", "Z": "\x1a",
             "\\": "\\", "'": "'", '"': '"'}
_CREATE_COL = re.compile(r"^\s*`([^`]+)`\s+")
_TABLE_MARKER = re.compile(r"^-- Table structure for table `([^`]+)`")
_CREATE_TABLE = re.compile(r"^CREATE TABLE `([^`]+)`")


def column_names(path: Path) -> list[str]:
    """Column names from the CREATE TABLE, in order. INSERTs don't repeat them."""
    cols: list[str] = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        inside = False
        for line in fh:
            if line.startswith("CREATE TABLE"):
                inside = True
                continue
            if not inside:
                continue
            if line.startswith(")"):
                break
            stripped = line.lstrip()
            if stripped.startswith("`"):
                m = _CREATE_COL.match(line)
                if m:
                    cols.append(m.group(1))
            elif stripped.startswith(("PRIMARY KEY", "UNIQUE KEY", "KEY", "CONSTRAINT", "FULLTEXT")):
                break
    return cols


def _split_tuples(payload: str) -> Iterator[list[str | None]]:
    """Split `(...),(...)` honouring quotes and escapes, character by character."""
    i, n = 0, len(payload)
    while i < n:
        while i < n and payload[i] != "(":
            i += 1
        if i >= n:
            return
        i += 1
        row: list[str | None] = []
        buf: list[str] = []
        quoted = False
        was_quoted = False
        while i < n:
            c = payload[i]
            if quoted:
                if c == "\\" and i + 1 < n:
                    buf.append(_UNESCAPE.get(payload[i + 1], payload[i + 1]))
                    i += 2
                    continue
                if c == "'":
                    if i + 1 < n and payload[i + 1] == "'":  # '' is a literal quote
                        buf.append("'")
                        i += 2
                        continue
                    quoted = False
                    i += 1
                    continue
                buf.append(c)
                i += 1
                continue
            if c == "'":
                if not "".join(buf).strip():
                    buf = []  # whitespace before the opening quote is not part of the value
                quoted = was_quoted = True
                i += 1
                continue
            if c in ",)":
                value = "".join(buf) if was_quoted else "".join(buf).strip()
                row.append(None if (not was_quoted and value.upper() == "NULL") else value)
                buf, was_quoted = [], False
                i += 1
                if c == ")":
                    yield row
                    break
                continue
            buf.append(c)
            i += 1


def _closes_cleanly(text: str) -> bool:
    """True if the text ends outside a quoted string (a value may span lines)."""
    quoted, i, n = False, 0, len(text)
    while i < n:
        c = text[i]
        if quoted:
            if c == "\\":
                i += 2
                continue
            if c == "'":
                quoted = False
        elif c == "'":
            quoted = True
        i += 1
    return not quoted


def iter_rows(path: Path) -> Iterator[dict[str, str | None]]:
    """Rows of a single-table dump file as {column: value}. NULL comes back as None.

    Handles both mysqldump layouts: all tuples on the INSERT line (extended insert) or
    one tuple per line.
    """
    cols = column_names(path)
    if not cols:
        raise ValueError(f"{path.name}: no CREATE TABLE found, cannot name the columns")
    ncols = len(cols)

    def emit(payload: str) -> Iterator[dict[str, str | None]]:
        for row in _split_tuples(payload):
            if len(row) != ncols:
                # Better to stop here than to carry misaligned data into the new store.
                raise ValueError(f"{path.name}: row with {len(row)} values for {ncols} columns")
            yield dict(zip(cols, row))

    with path.open("r", encoding="utf-8", errors="replace") as fh:
        in_data, buffer = False, ""
        for line in fh:
            if line.startswith("INSERT INTO"):
                start = line.find("VALUES")
                if start < 0:
                    continue
                buffer, in_data = line[start + 6:], True
            elif in_data:
                buffer += line
            else:
                continue
            if not _closes_cleanly(buffer):
                continue
            stripped = buffer.rstrip()
            ends_statement = stripped.endswith(";")
            yield from emit(stripped.rstrip(";").rstrip().rstrip(","))
            buffer = ""
            if ends_statement:
                in_data = False


@contextlib.contextmanager
def _open_dump(src: Path) -> Iterator[IO[bytes]]:
    name = src.name.lower()
    if name.endswith(".zip"):
        with zipfile.ZipFile(src) as zf:
            sql = [n for n in zf.namelist() if n.lower().endswith(".sql")]
            if len(sql) != 1:
                raise SystemExit(f"{src.name}: expected one .sql inside the zip, found {sql}")
            with zf.open(sql[0]) as fh:
                yield fh
    elif name.endswith(".gz"):
        with gzip.open(src, "rb") as fh:
            yield fh
    else:
        with src.open("rb") as fh:
            yield fh


def _table_of(line: bytes) -> str | None:
    text = line.decode("utf-8", "replace")
    m = _TABLE_MARKER.match(text) or _CREATE_TABLE.match(text)
    return m.group(1) if m else None


def list_tables(src: Path) -> dict[str, int]:
    """{table: bytes} for every table in the dump, in one pass."""
    sizes: dict[str, int] = {}
    current = None
    with _open_dump(src) as fh:
        for line in fh:
            if line.startswith((b"-- Table structure", b"CREATE TABLE")):
                table = _table_of(line)
                if table:
                    current = table
                    sizes.setdefault(current, 0)
            if current:
                sizes[current] += len(line)
    return sizes


def extract(src: Path, dst: Path, tables: list[str]) -> dict[str, int]:
    """Write each requested table to dst/<table>.sql in a single pass over the dump.

    Refuses a destination that already holds .sql files: mixing tables from two dumps
    in one folder gives you data that never existed together.
    """
    dst.mkdir(parents=True, exist_ok=True)
    if any(dst.glob("*.sql")):
        raise SystemExit(f"{dst} already contains .sql files. Use an empty folder per dump.")
    wanted = set(tables)
    written: dict[str, int] = {}
    out: IO[bytes] | None = None
    current = ""
    with _open_dump(src) as fh:
        for line in fh:
            if line.startswith((b"-- Table structure", b"CREATE TABLE")):
                table = _table_of(line)
                if table and (out is None or table != current):
                    if out:
                        out.close()
                        out = None
                    current = table
                    if table in wanted:
                        out = (dst / f"{table}.sql").open("wb")
                        written[table] = 0
            if out:
                out.write(line)
                written[current] += len(line)
    if out:
        out.close()
    missing = wanted - written.keys()
    if missing:
        raise SystemExit(f"Not in the dump: {', '.join(sorted(missing))}")
    return written


def to_csv(table_file: Path, out: Path) -> int:
    n = 0
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = None
        for row in iter_rows(table_file):
            if writer is None:
                writer = csv.DictWriter(fh, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list", help="tables in the dump and their size")
    p.add_argument("--src", type=Path, required=True)
    p = sub.add_parser("extract", help="write the given tables to a folder, one pass")
    p.add_argument("--src", type=Path, required=True)
    p.add_argument("--dst", type=Path, required=True)
    p.add_argument("tables", nargs="+")
    p = sub.add_parser("csv", help="one extracted table to CSV")
    p.add_argument("--src", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)

    if args.cmd == "list":
        sizes = list_tables(args.src)
        for table, size in sorted(sizes.items(), key=lambda kv: -kv[1]):
            print(f"{size / 1e6:>10.1f} MB  {table}")
        print(f"{len(sizes)} tables")
    elif args.cmd == "extract":
        for table, size in sorted(extract(args.src, args.dst, args.tables).items()):
            print(f"{size / 1e6:>10.1f} MB  {table}")
    else:
        print(f"{to_csv(args.src, args.out):,} rows -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Shopify handles: one normaliser for the whole pipeline, plus a collision finder.

Keep two things apart and most redirect bugs disappear:

  - the SOURCE slug belongs to Magento. It is the URL search engines have indexed and
    it is never touched, underscores and all;
  - the TARGET handle belongs to Shopify and is normalised here, in one place.

When two scripts each normalise in their own way you get the same brand split across
`some_brand` and `some-brand`. Import `handle()` everywhere instead.

Magento's url_key is only unique within its level of the category tree; a Shopify
handle is global. `find_collisions()` shows which sources would land on the same handle
before you create anything.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from typing import Iterable

__all__ = ["handle", "find_collisions"]


def handle(text: str) -> str:
    """Lowercase ASCII, hyphen as the only separator.

    >>> handle("Café Crème 100%")
    'cafe-creme-100'
    >>> handle("blue_teapot")
    'blue-teapot'
    """
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def find_collisions(pairs: Iterable[tuple[str, str]]) -> dict[str, list[str]]:
    """{handle: [ids]} for every handle claimed by more than one id.

    `pairs` is (id, raw text) — e.g. (category_id, url_key).
    """
    by_handle: dict[str, list[str]] = defaultdict(list)
    for ident, raw in pairs:
        by_handle[handle(raw)].append(ident)
    return {h: ids for h, ids in by_handle.items() if len(ids) > 1}

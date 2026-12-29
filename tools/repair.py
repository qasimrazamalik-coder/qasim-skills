"""Repair skill headers so strict tools (Codex, Gemini CLI, ...) can load them.
Usage: python tools/repair.py [library-folder] [--write]
Without --write it only reports. Needs: pip install pyyaml"""
import os, re, sys, json, shutil
import yaml

args = [a for a in sys.argv[1:] if not a.startswith('--')]
WRITE = '--write' in sys.argv
ROOT = os.path.abspath(args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
log = {}

def note(kind, path):
    log.setdefault(kind, []).append(os.path.relpath(path, ROOT).replace(os.sep, '/'))

def slug(s):
    s = re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
    return s[:64].strip('-') or 'skill'

def short(s, limit=1000):
    s = re.sub(r'\s+', ' ', str(s)).strip()
    if len(s) <= limit:
        return s
    cut = s[:limit]
    end = max(cut.rfind('. '), cut.rfind('; '))
    return (cut[:end + 1] if end > limit // 2 else cut[:cut.rfind(' ')]).strip()

def body_summary(body):
    lines = [l.strip() for l in body.splitlines() if l.strip() and not l.strip().startswith(('```', '|', '---'))]
    title = re.sub(r'^#+\s*', '', lines[0]) if lines else ''
    para = next((l for l in lines[1:] if not l.startswith('#') and len(l) > 30), '')
    return short(re.sub(r'[*`]', '', (title + '. ' + para).strip('. ')) + '.', 400)

def q(s):
    return json.dumps(s, ensure_ascii=False)

def set_key(head, key, value):
    """Replace a top-level key (and its continuation lines), or add it at the top."""
    pat = re.compile(r'^%s:[^\n]*(?:\n(?:[ \t]+[^\n]*|(?=\n[ \t])))*' % key, re.M)
    line = '%s: %s' % (key, q(value))
    return pat.sub(lambda m: line, head, count=1) if pat.search(head) else line + '\n' + head

def raw(head, key):
    m = re.search(r'^%s:[ \t]*(.*(?:\n[ \t]+.*)*)' % key, head, re.M)
    return re.sub(r'\s+', ' ', m.group(1)).strip().strip('"\'') if m else ''

def fix(path):
    data = open(path, 'rb').read()
    text = data.decode('utf-8', 'replace').lstrip('\ufeff')
    crlf = '\r\n' in text
    text = text.replace('\r\n', '\n')
    folder = os.path.basename(os.path.dirname(path))
    m = re.match(r'---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)', text, re.S)
    if m and re.search(r'^type: tool_used', m.group(1), re.M) or folder in ('bad-frontmatter', 'bad-cross-ref'):
        note('not a skill (test fixture)', path)
        return 'fixture'
    why = []
    head, body = (m.group(1), text[m.end():]) if m else ('', text)
    if not m:
        why.append('header missing')
        head = 'name: %s\ndescription: %s' % (slug(folder), q(body_summary(body)))
    try:
        meta = yaml.safe_load(head)
        assert isinstance(meta, dict)
    except Exception:
        why.append('header unreadable')
        head = set_key(head, 'description', raw(head, 'description'))
        lines = head.split('\n')
        for i, line in enumerate(lines):
            m2 = re.match(r'([A-Za-z_-]+):[ \t]+(\S.*)$', line)
            if m2 and not (i + 1 < len(lines) and lines[i + 1][:1] in ' \t'):
                try:
                    yaml.safe_load(line)
                except Exception:
                    lines[i] = '%s: %s' % (m2.group(1), q(m2.group(2).strip('"\'')))
        head = '\n'.join(lines)
        try:
            meta = yaml.safe_load(head)
        except Exception:
            note('STILL BROKEN', path)
            return
    name, desc = meta.get('name'), meta.get('description')
    if not name or not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', str(name)) or len(str(name)) > 64:
        why.append('name missing or not standard')
        head = set_key(head, 'name', slug(folder))
    if not desc:
        why.append('description missing')
        head = set_key(head, 'description', body_summary(body))
    elif len(str(desc)) > 1024:
        why.append('description too long')
        head = set_key(head, 'description', short(desc))
    if data.startswith(b'\xef\xbb\xbf'):
        why.append('byte-order mark')
    if not why:
        return
    new = '---\n' + head.strip('\n') + '\n---\n' + body
    check = yaml.safe_load(re.match(r'---\n(.*?)\n---', new, re.S).group(1))
    assert check['name'] and check['description'] and len(check['description']) <= 1024, path
    for w in why:
        note(w, path)
    if WRITE:
        open(path, 'w', encoding='utf-8', newline='').write(new.replace('\n', '\r\n') if crlf else new)

fixtures, total = [], 0
for base, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', '_not-skills')]
    if 'SKILL.md' in files:
        total += 1
        if fix(os.path.join(base, 'SKILL.md')) == 'fixture':
            fixtures.append(base)
for f in fixtures:
    rel = os.path.relpath(f, ROOT).split(os.sep)
    if WRITE and rel[0] == 'packs' and len(rel) == 3:
        dst = os.path.join(ROOT, '_not-skills', rel[2])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(f, dst)
        ix = os.path.join(ROOT, 'packs', rel[1], 'INDEX.md')
        t = open(ix, encoding='utf-8', newline='').read()
        t = re.sub(r'^\|\s*`%s`.*\r?\n?' % re.escape(rel[2]), '', t, flags=re.M)
        open(ix, 'w', encoding='utf-8', newline='').write(t)
print('%d skill files checked%s' % (total, '' if WRITE else ' (report only)'))
for k, v in log.items():
    print('%4d  %s' % (len(v), k))
    if k == 'STILL BROKEN' or not WRITE:
        print('      ' + ', '.join(v[:5]))

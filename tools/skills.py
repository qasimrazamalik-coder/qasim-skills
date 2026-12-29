#!/usr/bin/env python3
"""qasim-skills finder. Python 3.8+, nothing to install.

  python tools/skills.py find "make a tri-fold brochure"      best matching skills
  python tools/skills.py show brochure-md                     print one skill
  python tools/skills.py prompt "your task"                   text to paste into any chat AI
  python tools/skills.py ollama "your task" [--model NAME]    answer with a local Ollama model
  python tools/skills.py check                                test that every skill can be found and read
  python tools/skills.py index                                rebuild the catalogue after adding skills
"""
import sys, os, re, json, math, argparse, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = os.path.join(ROOT, 'catalog.json')
SKIP = {'.git', 'node_modules', '_not-skills', '__pycache__'}
STOP = set('a an the and or of to in on for with from by is are be it this that i me my we you your please want need '
           'make making create creating build building use using used when user users skill skills all required any '
           'some new can do how what so as at into like good best help get'.split())
SYN = {'pamphlet': 'brochure', 'leaflet': 'brochure', 'trifold': 'brochure', 'tri-fold': 'brochure',
       'site': 'website', 'webpage': 'website', 'homepage': 'website', 'colour': 'color', 'colours': 'color',
       'song': 'music', 'soundtrack': 'music', 'sfx': 'sound', 'voiceover': 'voice', 'narration': 'voice',
       'subtitle': 'caption', 'subtitles': 'caption', 'film': 'video', 'clip': 'video', 'clips': 'video',
       'shop': 'store', 'fix': 'debug', 'error': 'debug', 'crash': 'debug', 'broken': 'debug', 'bugs': 'bug', 'bugfix': 'debug', 'wp': 'wordpress'}
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def words(text):
    out = []
    for w in re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', text.lower()):
        for p in ([w] + w.split('-') if '-' in w else [w]):
            p = SYN.get(p, p)
            if p in STOP or len(p) < 2:
                continue
            if len(p) > 4 and p.endswith('ing'):
                p = p[:-3]
            elif len(p) > 3 and p.endswith('s') and not p.endswith('ss'):
                p = p[:-1]
            if len(p) > 4 and p.endswith('e'):
                p = p[:-1]
            out.append(p)
    return out


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().lstrip('\ufeff').replace('\r\n', '\n')


def header(text):
    m = re.match(r'---[ \t]*\n(.*?)\n---', text, re.S)
    if not m:
        return '', ''
    def val(key):
        k = re.search(r'^%s:[ \t]*([>|][+-]?)?[ \t]*(.*(?:\n[ \t]+.*|\n(?=\n[ \t]))*)' % key, m.group(1), re.M)
        if not k:
            return ''
        v = re.sub(r'\s+', ' ', k.group(2)).strip()
        if v[:1] == '"' and v[-1:] == '"':
            try:
                return json.loads(v)
            except ValueError:
                pass
        return v.strip('"\'')
    return val('name'), val('description')


def scan():
    rows = []
    for top in ('skills', 'packs'):
        for base, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = sorted(d for d in dirs if d not in SKIP)
            if 'SKILL.md' in files:
                rel = os.path.relpath(base, ROOT).replace(os.sep, '/')
                name, desc = header(read(os.path.join(base, 'SKILL.md')))
                parts = rel.split('/')
                rows.append({'id': parts[-1], 'name': name, 'pack': parts[1] if top == 'packs' else 'core',
                             'path': rel + '/SKILL.md', 'description': desc})
    return rows


def load():
    try:
        rows = json.loads(read(CATALOG))
        if rows and os.path.exists(os.path.join(ROOT, rows[0]['path'])):
            return rows
    except (OSError, ValueError):
        pass
    return scan()


def find(task, limit=5, pack=None):
    rows = [r for r in load() if r['id'] != 'use-all-required-skills' and (not pack or r['pack'] == pack)]
    query = list(dict.fromkeys(words(task)))
    if not query:
        return []
    docs, df = [], {}
    for r in rows:
        d = {}
        for w in words(r['description']):
            d[w] = d.get(w, 0) + 1
        head = set(words(r['id'].replace('-', ' ') + ' ' + r['name']))
        for w in head:
            d[w] = d.get(w, 0) + 3
        docs.append((r, d, sum(d.values()), head))
        for w in d:
            df[w] = df.get(w, 0) + 1
    avg = sum(x[2] for x in docs) / max(1, len(docs))
    scored = []
    for r, d, size, head in docs:
        s, hit = 0.0, 0
        for w in query:
            if w in d:
                hit += 1
                s += math.log(1 + (len(docs) - df[w] + .5) / (df[w] + .5)) * d[w] * 2.2 / (d[w] + 1.2 * (.4 + .6 * size / avg))
        if hit:
            s *= .5 + .5 * hit / len(query)
            if r['pack'] == 'core':
                s *= 1.1
            scored.append((s, r))
    scored.sort(key=lambda x: (-x[0], x[1]['path']))
    out, seen = [], set()
    for s, r in scored:
        key = r['description'][:80]
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
        if len(out) == limit:
            break
    return out


def pick(name):
    rows = load()
    hits = [r for r in rows if name in (r['path'], r['path'].rsplit('/', 1)[0])] or [r for r in rows if r['id'] == name] \
        or [r for r in rows if r['name'] == name]
    if not hits:
        sys.exit('No skill called "%s". Try: python tools/skills.py find "%s"' % (name, name))
    return hits[0]


def build_prompt(task, chosen, budget):
    share, parts = max(2000, budget // max(1, len(chosen))), []
    for r in chosen:
        text = read(os.path.join(ROOT, r['path']))
        if len(text) > share:
            text = text[:share].rsplit('\n', 1)[0] + '\n[skill shortened to fit]'
        parts.append('<skill name="%s">\n%s\n</skill>' % (r['id'], text))
    return ('Follow the skill instructions below to do the task. You may not be able to run programs or open files here. '
            'If a step needs that, write the complete file or the exact command for the user instead, and never claim you ran it.\n\n'
            + '\n\n'.join(parts) + '\n\n<task>\n' + task + '\n</task>')


def ollama(task, chosen, model, budget, host, think=False):
    def call(path, body=None):
        req = urllib.request.Request(host + path, json.dumps(body).encode() if body else None, {'Content-Type': 'application/json'})
        return urllib.request.urlopen(req, timeout=900)
    try:
        models = [m['name'] for m in json.load(call('/api/tags'))['models'] if 'embed' not in m['name']]
    except (urllib.error.URLError, OSError):
        sys.exit('Ollama is not running. Open the Ollama app (or run "ollama serve") and try again.')
    if not models:
        sys.exit('Ollama has no models yet. Get one with: ollama pull qwen3:8b')
    model = model or models[0]
    print('Model: %s\nSkills: %s\n' % (model, ', '.join(r['id'] for r in chosen)), flush=True)
    # num_predict stops small models that would otherwise repeat themselves for ever
    body = {'model': model, 'stream': True, 'think': think,
            'options': {'num_ctx': max(8192, budget // 3 + 4096), 'num_predict': 4096},
            'messages': [{'role': 'user', 'content': build_prompt(task, chosen, budget)}]}
    try:
        try:
            stream = call('/api/chat', body)
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise
            body.pop('think')  # older models do not know this option
            stream = call('/api/chat', body)
        dots = 0
        for line in stream:
            d = json.loads(line)
            if d.get('error'):
                sys.exit('Ollama error: ' + d['error'])
            m = d.get('message', {})
            if m.get('thinking'):
                dots += 1
                if dots % 50 == 1:
                    print('.', end='', file=sys.stderr, flush=True)
            print(m.get('content', ''), end='', flush=True)
            if d.get('done'):
                if d.get('done_reason') == 'length':
                    print('\n[Stopped: the answer reached the length limit. Try a bigger model.]')
                break
    except urllib.error.HTTPError as e:
        sys.exit('Ollama error: ' + e.read().decode('utf-8', 'replace'))
    print()


def check():
    rows, bad = scan(), []
    for r in rows:
        text = read(os.path.join(ROOT, r['path']))
        if not r['name'] or not r['description']:
            bad.append(r['path'] + ': header has no name or description')
        elif len(re.sub(r'^---.*?\n---', '', text, count=1, flags=re.S).strip()) < 20:
            bad.append(r['path'] + ': no instructions inside')
    stale = {r['path'] for r in rows} ^ {r['path'] for r in load()}
    if stale:
        bad.append('catalog.json is out of date (%d differences): run python tools/skills.py index' % len(stale))
    print('%d skills checked, %d problems' % (len(rows), len(bad)))
    print('\n'.join(bad[:40]))
    return 1 if bad else 0


def sync_indexes(rows):
    """Add new skills to each pack's INDEX.md and drop rows for skills that are gone."""
    packs = {}
    for r in rows:
        parts = r['path'].split('/')
        if parts[0] == 'packs' and len(parts) == 4:
            packs.setdefault(parts[1], {})[parts[2]] = r['description']
    for pack, have in packs.items():
        path = os.path.join(ROOT, 'packs', pack, 'INDEX.md')
        old = read(path) if os.path.exists(path) else '# %s pack\n\n| Skill | What it does |\n|---|---|\n' % pack
        row = re.compile(r'^\|\s*`([^`]+)`.*$')
        listed = {m.group(1) for m in map(row.match, old.split('\n')) if m}
        if listed == set(have):
            continue
        lines = [l for l in old.rstrip('\n').split('\n') if not row.match(l) or row.match(l).group(1) in have]
        lines += ['| `%s` | %s |' % (k, have[k][:160].replace('|', '/')) for k in sorted(set(have) - listed)]
        lines[0] = '# %s pack — %d skills' % (pack, len(have))
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        print('updated packs/%s/INDEX.md' % pack)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['find', 'show', 'prompt', 'ollama', 'check', 'index'])
    p.add_argument('text', nargs='*')
    p.add_argument('--limit', type=int)
    p.add_argument('--pack')
    p.add_argument('--skill', action='append', help='use this skill instead of searching')
    p.add_argument('--model')
    p.add_argument('--budget', type=int, default=24000, help='most characters of skill text to send')
    p.add_argument('--host', default='http://localhost:11434')
    p.add_argument('--think', action='store_true', help='let a reasoning model think first (slower)')
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    text = ' '.join(a.text)
    if a.command == 'check':
        sys.exit(check())
    if a.command == 'index':
        rows = scan()
        with open(CATALOG, 'w', encoding='utf-8', newline='\n') as f:
            f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n]\n')
        sync_indexes(rows)
        return print('%d skills in catalog.json' % len(rows))
    if not text:
        p.error('add a task or a skill name in quotes')
    if a.command == 'show':
        r = pick(text)
        return print('File: %s\n\n%s' % (os.path.join(ROOT, *r['path'].split('/')), read(os.path.join(ROOT, r['path']))))
    chosen = [pick(s) for s in a.skill] if a.skill else find(text, a.limit or (6 if a.command == 'find' else 1), a.pack)
    if not chosen:
        sys.exit('No matching skill found. Try other words.')
    if a.command == 'find':
        if a.json:
            return print(json.dumps(chosen, ensure_ascii=False, indent=1))
        for r in chosen:
            print('%s  [%s]\n  %s\n  %s\n' % (r['id'], r['pack'], os.path.join(ROOT, *r['path'].split('/')), r['description'][:220]))
    elif a.command == 'prompt':
        print(build_prompt(text, chosen, a.budget))
    else:
        ollama(text, chosen, a.model, a.budget, a.host.rstrip('/'), a.think)


if __name__ == '__main__':
    main()

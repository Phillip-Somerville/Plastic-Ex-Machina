import json, time, urllib.request, urllib.parse, urllib.error, re
import mwparserfromhell as mw
UA = 'PlasticExMachina-corpus/0.1 (research corpus; github.com/Phillip-Somerville)'
def api(site, **p):
    p.update(format='json', formatversion=2, maxlag=5)
    u = f'https://{site}/w/api.php?' + urllib.parse.urlencode(p)
    for k in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            ra = int(e.headers.get('retry-after') or 5); time.sleep(ra + 2 * k)
        except Exception:
            time.sleep(5 + 3 * k)
    raise RuntimeError('gave up: ' + u[:200])
DROP_SECTIONS = re.compile(r'^(see also|references|notes|further reading|external links|bibliography|sources|footnotes|citations|works cited|gallery|sister projects?)$', re.I)
def wikitext_to_text(wt):
    code = mw.parse(wt)
    for t in code.filter_templates(recursive=False):
        try: code.remove(t)
        except ValueError: pass
    for tag in code.filter_tags(recursive=True):
        if str(tag.tag).lower() in ('ref', 'table', 'gallery', 'math', 'chem', 'score', 'syntaxhighlight', 'source', 'code', 'pre', 'timeline', 'imagemap'):
            try: code.replace(tag, ' <FORMULA> ' if str(tag.tag).lower() in ('math', 'chem') else (' <CODE> ' if str(tag.tag).lower() in ('syntaxhighlight', 'source', 'code', 'pre') else ''))
            except ValueError: pass
    for l in code.filter_wikilinks(recursive=False):
        if re.match(r'(?i)(file|image|category|media):', str(l.title)):
            try: code.remove(l)
            except ValueError: pass
    txt = code.strip_code(normalize=True, collapse=True, keep_template_params=False)
    out = []; skip = False
    for para in re.split(r'\n\s*\n', txt):
        p = para.strip()
        h = re.fullmatch(r'=+\s*(.*?)\s*=+', p)
        if h: skip = bool(DROP_SECTIONS.match(h.group(1))); continue
        if skip or not p: continue
        p = re.sub(r'\{\|.*?\|\}', ' ', p, flags=re.S)
        lines = [ln for ln in p.split('\n') if not re.match(r'^\s*(\||!|\{\||\}|thumb\||\*\s*$)', ln)]
        p = ' '.join(' '.join(lines).split())
        if len(p.split()) >= 8: out.append(p)
    return '\n\n'.join(out)
def fetch_many(site, titles):
    res = {}
    for i in range(0, len(titles), 50):
        d = api(site, action='query', prop='revisions|info', rvprop='content|ids|timestamp', rvslots='main', inprop='url', titles='|'.join(titles[i:i + 50]), redirects=1)
        q = d['query']; back = {r['to']: r['from'] for r in q.get('redirects', [])}
        norm = {n['to']: n['from'] for n in q.get('normalized', [])}
        for p in q['pages']:
            if p.get('missing') or 'revisions' not in p: continue
            rv = p['revisions'][0]; t = p['title']; asked = norm.get(back.get(t, t), back.get(t, t))
            res[asked] = dict(title=t, url=p.get('fullurl'), revid=rv['revid'], timestamp=rv['timestamp'], text=wikitext_to_text(rv['slots']['main']['content']))
        time.sleep(3)
    return res
def category(site, cat, limit=500, ns=0):
    out = []; cont = {}
    while len(out) < limit:
        d = api(site, action='query', list='categorymembers', cmtitle=cat, cmlimit=min(500, limit - len(out)), cmnamespace=ns, **cont)
        out += [m['title'] for m in d['query']['categorymembers']]
        if 'continue' not in d: break
        cont = {'cmcontinue': d['continue']['cmcontinue']}; time.sleep(2)
    return out
def prefix(site, pfx, limit=500, ns=0):
    d = api(site, action='query', list='allpages', apprefix=pfx, aplimit=min(500, limit), apnamespace=ns)
    return [m['title'] for m in d['query']['allpages']]

# Har anime ka alag SEO page (anime/<naam>-<id>.html) + poori sitemap.xml banata hai.
import json, re, shutil, os, time, html, datetime, urllib.request

API  = 'https://asi-api.ikhanking38.workers.dev'
BASE = 'https://asif3543.github.io/asi-anime/'
UA   = {'User-Agent': 'Mozilla/5.0 (ASI page builder)'}

def get(path):
    err = None
    for _ in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API + path, headers=UA), timeout=30))
        except Exception as e:
            err = e; time.sleep(2)
    raise SystemExit(f'API error {path}: {err}')

slug = lambda n, i: re.sub(r'[^a-z0-9]+', '-', str(n).lower()).strip('-') + '-' + str(i)
E = lambda s: html.escape(str(s or ''), quote=True)
tpl = open('index.html', encoding='utf-8').read()

def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:60], s.count(old))
    return s.replace(old, new)

def rx(s, pat, new):
    s, n = re.subn(pat, lambda m: new, s, count=1, flags=re.S)
    assert n == 1, pat
    return s

def page(po):
    id_, name = po['id'], str(po['name'] or '').strip()
    syn = re.sub(r'\s+', ' ', str(po.get('synopsis') or '')).strip()
    img = str(po.get('image') or '')
    gens = [g.replace('-', ' ').title() for g in str(po.get('genres') or '').split() if g]
    url = f'{BASE}anime/{slug(name, id_)}.html'
    title = f'{name} - Watch & Download | ASI Anime'
    desc = (syn[:140] + '... ' if syn else '') + f'Watch & download {name} Hindi Dubbed & Subbed on ASI Anime.'
    ld = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': name, 'url': url,
          'image': img, 'description': desc, 'genre': gens, 'inLanguage': 'hi',
          'publisher': {'@type': 'Organization', 'name': 'ASI Anime'}}
    s = tpl
    s = rx(s, r'<title>.*?</title>', f'<title>{E(title)}</title>')
    s = rx(s, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{E(desc)}">')
    s = rx(s, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{E(url)}">')
    s = rx(s, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{E(title)}">')
    s = rx(s, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{E(desc)}">')
    s = rx(s, r'<meta property="og:url" content="[^"]*">',
           f'<meta property="og:url" content="{E(url)}"><meta property="og:image" content="{E(img)}">')
    s = rx(s, r'<script type="application/ld\+json">.*?</script>',
           '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>')
    s = sub(s, '<meta charset="utf-8">', f'<meta charset="utf-8"><base href="{BASE}">')
    art = (f'<article><h2>{E(name)}</h2>' + (f'<img src="{E(img)}" alt="{E(name)}" style="max-width:100%">' if img else '')
           + (f'<p>{E(syn)}</p>' if syn else '') + (f'<p>Genres: {E(", ".join(gens))}</p>' if gens else '')
           + f'<p>Watch &amp; download {E(name)} Hindi Dubbed &amp; Subbed on ASI Anime.</p></article>')
    s = rx(s, r'<main id=v>.*?</main>', f'<main id=v>{art}</main>')
    s = sub(s, "(new URLSearchParams(location.search).get('a')||'')",
            f"(new URLSearchParams(location.search).get('a')||'x-{id_}')", 2)
    s = sub(s, "$('link[rel=canonical]').href=u;", '')
    up = po.get('updated') or 0
    lm = datetime.datetime.fromtimestamp(up / 1000, datetime.timezone.utc).strftime('%Y-%m-%d') if isinstance(up, (int, float)) and up > 0 else ''
    return slug(name, id_), url, s, lm

ids = get('/api/ids')
if not isinstance(ids, list) or not ids:
    raise SystemExit('Koi post nahi mili, purane pages waise hi rakhe')
out = []
for it in ids:
    d = get(f"/api/post/{it['id']}")
    if d.get('post') and d['post'].get('name'):
        out.append(page(d['post']))

shutil.rmtree('anime', ignore_errors=True)
os.makedirs('anime')
today = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
for sl_, _, h, _ in out:
    open(f'anime/{sl_}.html', 'w', encoding='utf-8').write(h)
home_lm = max([lm for _, _, _, lm in out if lm] or [today])
rows = [(BASE, home_lm)] + [(u, lm) for _, u, _, lm in out]
open('sitemap.xml', 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'  <url><loc>{E(u)}</loc>' + (f'<lastmod>{lm}</lastmod>' if lm else '') + '</url>\n' for u, lm in rows) + '</urlset>\n')
print(f'{len(out)} anime pages + sitemap ({len(rows)} URLs) bane')

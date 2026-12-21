# Фото Module Electronic с module-electronic.ru (поставщик разрешил).
# python tools/me_media.py  -> обходит /catalog/, сопоставляет товары с me.json по модели, качает фото в img/ME-<арт>/, пишет tools/me_media.json
import json, os, re, time, io, urllib.request, html
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = 'https://module-electronic.ru'
UA = {'User-Agent': 'Mozilla/5.0 (alipo.ru catalog sync)'}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
seen, queue, pages = set(), ['/catalog/'], {}
while queue:
    u = queue.pop(0)
    if u in seen: continue
    seen.add(u)
    try: h = get(B + u).decode('utf-8', 'ignore')
    except Exception as e: print('err', u, e); continue
    time.sleep(0.3)
    for l in re.findall(r'href="(/catalog/[^"#?]+)"', h):
        if l not in seen and len(seen) < 1500: queue.append(l)
    if u.endswith('.php'):
        imgs = []
        for i in re.findall(r'<img[^>]+src="(/upload/iblock/[^"]+)"', h):
            if i not in imgs: imgs.append(i)
        t = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
        pages[u] = {'h1': html.unescape(re.sub('<[^>]+>', '', t.group(1))).strip() if t else '', 'imgs': imgs,
                    'text': html.unescape(re.sub(r'<[^>]+>', ' ', h))}
print('pages', len(pages))
P = json.load(open(os.path.join(ROOT, 'me.json'), encoding='utf-8'))
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def model(p):
    m = re.findall(r'[A-Z][A-Z0-9]*-[A-Z0-9.+-]+(?:\s*mini)?', p['name'])
    return m[-1] if m else ''
res = {}
for p in P:
    mo = norm(model(p))
    if not mo: continue
    hit = next((u for u, v in pages.items() if norm(v['h1']) == mo), None) or \
          next((u for u, v in pages.items() if mo and mo in norm(v['h1'])), None) or \
          next((u for u, v in pages.items() if re.search(r'Артикул:?\s*' + p['art'] + r'\b', v['text'])), None)
    if not hit or not pages[hit]['imgs']: continue
    d = os.path.join(ROOT, 'img', p['sku']); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(os.path.join(d, f))
    n = 0
    for i in pages[hit]['imgs'][:6]:
        try:
            im = Image.open(io.BytesIO(get(B + i))); time.sleep(0.2)
            im = im.convert('RGBA'); bg = Image.new('RGB', im.size, 'white'); bg.paste(im, mask=im.split()[-1])
            n += 1; a = bg.copy(); a.thumbnail((900, 900)); a.save(os.path.join(d, f'{n}.jpg'), quality=85)
            if n == 1: b = bg.copy(); b.thumbnail((360, 360)); b.save(os.path.join(d, 't.jpg'), quality=85)
        except Exception as e: print('img err', p['sku'], i, e)
    if n: res[p['sku']] = {'ph': n, 'url': B + hit}
    print(p['sku'], model(p), hit, n, flush=True)
json.dump(res, open(os.path.join(ROOT, 'tools', 'me_media.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('ok', len(res), 'of', len(P))

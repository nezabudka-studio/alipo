# Фото дорожного оборудования с idn500.ru (поставщик разрешил использовать).
# Запуск из корня сайта: python tools/idn_media.py   -> img/<SKU>/t.jpg, 1..N.jpg и tools/idn_media.json {sku: N}
import json, os, re, sys, time, io, urllib.request
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(os.path.join(ROOT, 'idn.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'tools', 'idn_media.json')
done = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
UA = {'User-Agent': 'Mozilla/5.0 (alipo.ru catalog sync)'}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
cache = {}
def page_imgs(u):
    if u in cache: return cache[u]
    h = get(u).decode('utf-8', 'ignore')
    imgs = re.findall(r'class="detail-gallery-big__picture"[^>]*?src="([^"]+)"', h)
    if not imgs:
        imgs = re.findall(r'og:image" content="([^"]+)"', h)
    seen, res = set(), []
    for i in imgs:
        i = re.sub(r'^https://idn500\.ru:443', 'https://idn500.ru', i)
        if i.startswith('/'): i = 'https://idn500.ru' + i
        if i not in seen: seen.add(i); res.append(i)
    cache[u] = res[:6]; time.sleep(0.4)
    return cache[u]
def save(im, path, w):
    im = im.copy(); im.thumbnail((w, w))
    bg = Image.new('RGB', im.size, 'white')
    bg.paste(im, mask=im.split()[-1] if im.mode in ('RGBA', 'LA') else None)
    bg.save(path, 'JPEG', quality=85)
dl = {}
for k, p in enumerate(P):
    s = p['sku']
    if s in done or not p.get('src'): continue
    try:
        urls = page_imgs(p['src']); n = 0
        d = os.path.join(ROOT, 'img', s); os.makedirs(d, exist_ok=True)
        for u in urls:
            try:
                if u not in dl: dl[u] = get(u); time.sleep(0.2)
                im = Image.open(io.BytesIO(dl[u]))
                if im.mode not in ('RGB', 'RGBA', 'LA'): im = im.convert('RGBA')
                n += 1; save(im, os.path.join(d, f'{n}.jpg'), 900)
                if n == 1: save(im, os.path.join(d, 't.jpg'), 360)
            except Exception as e: print('img err', s, u, e)
        done[s] = n
    except Exception as e:
        print('page err', s, p['src'], e)
    if k % 20 == 0:
        json.dump(done, open(OUT, 'w', encoding='utf-8')); print(k, len(P), flush=True)
json.dump(done, open(OUT, 'w', encoding='utf-8'))
print('ok', sum(1 for v in done.values() if v), 'with photos of', len(P))

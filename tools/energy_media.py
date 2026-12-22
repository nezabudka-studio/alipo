# Фото Energy с energyrus.ru (поставщик разрешил, подтверждено владельцем 22.12.2026).
# python tools/energy_media.py -> img/<SKU>/t.jpg, 1..3.jpg, tools/energy_media.json {sku: N}, tools/energy_src.json {sku: [страница, картинки]}
# Привязка по артикулу на странице товара. EXTRA — страницы, где артикул у поставщика другой или с опечаткой (сверено по модели, размеру и цвету).
# С ключом --extra качает только EXTRA и дописывает к уже скачанному.
import json, os, re, time, io, html, urllib.request, urllib.parse as U
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 'https://energyrus.ru/'
UA = {'User-Agent': 'Mozilla/5.0 (alipo.ru catalog sync)'}
def get(u):
    for a in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(U.quote(U.unquote(u), safe=':/%?=&'), headers=UA), timeout=40).read()
        except Exception as e:
            if '404' in str(e) or a == 2: raise
            time.sleep(3)
P = json.load(open(os.path.join(ROOT, 'energy.json'), encoding='utf-8'))
norm = lambda s: re.sub(r'[^A-Z0-9]', '', s.upper().replace('Е', 'E'))
want = {norm(p['sku']): p for p in P}
L = [U.unquote(x) for x in re.findall(r'<loc>([^<]+)</loc>', get(B + 'sitemap.xml').decode())]
L = [x for x in L if re.search(r'/(полотенцесушители|теплый-пол|терморегуляторы)/', x)]
EXTRA = {
    'EFLR00MAT0LDTS01200': 'теплый-пол/energy-mat/1210-вт/',
    'SG8202-1SCH0405-2WHITE': 'полотенцесушители/водяные/аксессуары/вентиль-запорный-угловой-круглый-белый/',
    'EN-403': 'полотенцесушители/водяные/аксессуары/комплектующие/',
    'EWTR0PRES06040R903M': 'полотенцесушители/водяные/energy-prestige/600x400-ral-9016-matov/',
    'EWTR0PRES06040R905M': 'полотенцесушители/водяные/energy-prestige/600x400-ral-9005-matov/',
    'EWTR0PRES08030R905M': 'полотенцесушители/водяные/energy-prestige/800x300-ral-9005-matov/',
    'EWTR0ROSE08060R903M': 'полотенцесушители/водяные/energy-rose/800x600-ral-9016/',
    'EWTR0ROSE08060R905M': 'полотенцесушители/водяные/energy-rose/800x600-ral-9005/',
    'EETRBRAVO26540R905M': 'полотенцесушители/электрические/energy-bravo/650x400-ral-9005/',
    'EETR00EG200000R905M': 'полотенцесушители/электрические/energy-e/chrome-g2-ral-9005/',
    'EETR0ERGO2650R903M': 'полотенцесушители/электрические/energy-ergo/850x500-ral-9003/',
}
import sys
EX = '--extra' in sys.argv
if EX: L = [B + v for v in EXTRA.values()]
BYU = {B + v: k for k, v in EXTRA.items()}
BYS = {p['sku']: p for p in P}
def page(u):
    try: h = get(u).decode('utf-8', 'ignore')
    except Exception as e: print('page err', u, e, flush=True); return None
    time.sleep(0.3)
    arts = [norm(html.unescape(m)) for m in re.findall(r'class="art_product">\s*Арт:?\s*([^<]+)<', h)]
    og = re.search(r'https://energyrus\.ru/(images/katalog/[^"]+?\.(?:jpe?g|png))', h)
    seq = re.findall(r'(?:src|href)="/?(images/[^"]+?\.(?:jpe?g|png))"', h)
    gal = []
    for i, x in enumerate(seq):
        if x.startswith('images/katalog/'): gal.append(x)
        elif gal: break                                   # галерея товара заканчивается первой служебной картинкой
    main = og.group(1) if og else (gal[0] if gal else None)
    return u, arts, main, list(dict.fromkeys(gal))
with ThreadPoolExecutor(3) as ex: R = [r for r in ex.map(page, L) if r]
print('страниц', len(R), 'с артикулом', sum(bool(r[1]) for r in R), flush=True)
src = {}
for u, arts, main, gal in R:
    p = BYS.get(BYU.get(u)) or (want.get(arts[0]) if arts else None)
    if not p or not main: continue
    ex = [g for g in gal if g != main and not re.search(r'scheme|shem|ustanov|ukladk|podkl|gofra', g, re.I) and ('modus' not in g.lower() or 'modus' in p['name'].lower())]
    src.setdefault(p['sku'], [u, [main] + ex[:2]])
if EX:
    old = json.load(open(os.path.join(ROOT, 'tools', 'energy_src.json'), encoding='utf-8')); done0 = json.load(open(os.path.join(ROOT, 'tools', 'energy_media.json'), encoding='utf-8'))
else: old, done0 = {}, {}
json.dump({**old, **src}, open(os.path.join(ROOT, 'tools', 'energy_src.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
cache = {}; done = dict(done0)
for s, (u, ims) in src.items():
    n = 0; d = os.path.join(ROOT, 'img', s)
    for i in ims:
        try:
            if i not in cache: cache[i] = get(B + i); time.sleep(0.15)
            im = Image.open(io.BytesIO(cache[i])).convert('RGBA'); bg = Image.new('RGB', im.size, 'white'); bg.paste(im, mask=im.split()[-1])
            os.makedirs(d, exist_ok=True); n += 1
            a = bg.copy(); a.thumbnail((800, 800)); a.save(os.path.join(d, f'{n}.jpg'), quality=82, optimize=True)
            if n == 1: b = bg.copy(); b.thumbnail((360, 360)); b.save(os.path.join(d, 't.jpg'), quality=82)
        except Exception as e: print('img err', s, i, e, flush=True)
    if n: done[s] = n
json.dump(done, open(os.path.join(ROOT, 'tools', 'energy_media.json'), 'w', encoding='utf-8'))
print('ok', len(done), 'с фото из', len(P), 'разных картинок', len(cache))
print('нет:', [p['name'] for p in P if p['sku'] not in done])

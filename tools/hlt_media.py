# Фото HLT с hlt.su (поставщик разрешил, подтверждено владельцем 22.12.2026).
# python tools/hlt_media.py [лимит] -> img/<SKU>/t.jpg, 1..2.jpg и tools/hlt_media.json {sku: N}. Можно перезапускать: продолжает с места остановки.
import json, os, re, sys, time, io, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIM = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9
MAXP = 2
P = [p for p in json.load(open(os.path.join(ROOT, 'hlt.json'), encoding='utf-8')) if p.get('src')]
OUT = os.path.join(ROOT, 'tools', 'hlt_media.json')
done = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
UA = {'User-Agent': 'Mozilla/5.0 (alipo.ru catalog sync)'}
lock = threading.Lock(); cache = {}
def get(u):
    for a in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
        except Exception as e:
            if '404' in str(e) or a == 2: raise
            time.sleep(3)
def save(im, path, w, q):
    im = im.copy(); im.thumbnail((w, w)); im.save(path, 'JPEG', quality=q, optimize=True)
def work(p):
    s = p['sku']
    try:
        h = get(p['src']).decode('utf-8', 'ignore')
        if s not in h: print('чужая страница', s, p['src'], flush=True); return
        n = 0
        for u in list(dict.fromkeys(re.findall(r'(/UploadFiles/BigImages/[^"\'\s>]+\.(?:jpe?g|png))', h, re.I)))[:MAXP]:
            try:
                raw = cache.get(u) or get('http://www.hlt.su' + u)
                im = Image.open(io.BytesIO(raw)).convert('RGBA'); bg = Image.new('RGB', im.size, 'white'); bg.paste(im, mask=im.split()[-1])
                d = os.path.join(ROOT, 'img', s); os.makedirs(d, exist_ok=True); n += 1
                save(bg, os.path.join(d, f'{n}.jpg'), 700, 80)
                if n == 1: save(bg, os.path.join(d, 't.jpg'), 320, 80)
            except Exception as e: print('img err', s, u, e, flush=True)
        with lock:
            done[s] = n
            if len(done) % 50 == 0: json.dump(done, open(OUT, 'w', encoding='utf-8')); print(len(done), 'из', len(P), flush=True)
        time.sleep(0.3)
    except Exception as e: print('page err', s, p['src'], e, flush=True)
todo = [p for p in P if p['sku'] not in done]
if LIM < len(todo): todo = todo[::max(1, len(todo)//LIM)][:LIM]
with ThreadPoolExecutor(4) as ex: list(ex.map(work, todo))
json.dump(done, open(OUT, 'w', encoding='utf-8'))
print('ok', sum(1 for v in done.values() if v), 'с фото из', len(P), flush=True)

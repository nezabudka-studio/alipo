# Фото Lussole по ссылкам из фида поставщика (tools/lus_src.json): до 2 на товар, 700 px + превью 320 px. Можно перезапускать.
import json, os, io, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T); S = json.load(open(os.path.join(T, 'lus_src.json')))
def get(u):
    for a in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (alipo.ru catalog sync)'}), timeout=40).read()
        except Exception as e:
            if '404' in str(e) or a == 2: raise
            time.sleep(2)
def one(kv):
    sku, L = kv; d = os.path.join(R, 'img', sku); n = 0
    for u in L:
        f = os.path.join(d, f'{n+1}.jpg')
        if not os.path.exists(f):
            try:
                im = Image.open(io.BytesIO(get(u))).convert('RGBA'); bg = Image.new('RGB', im.size, 'white'); bg.paste(im, mask=im.split()[3]); im = bg
            except Exception as e: print('ERR', sku, u, str(e)[:60], flush=True); continue
            os.makedirs(d, exist_ok=True); im.thumbnail((700, 700)); im.save(f, 'JPEG', quality=74, optimize=True, progressive=True)
            if n == 0: im.thumbnail((320, 320)); im.save(os.path.join(d, 't.jpg'), 'JPEG', quality=72, optimize=True)
        n += 1
    return sku, n
N = {}
with ThreadPoolExecutor(8) as ex:
    for i, (k, n) in enumerate(ex.map(one, S.items()), 1):
        if n: N[k] = n
        if i % 200 == 0: print(i, len(S), flush=True)
json.dump(N, open(os.path.join(T, 'lus_media.json'), 'w'), indent=0)
sz = sum(os.path.getsize(os.path.join(R, 'img', k, f)) for k in N for f in os.listdir(os.path.join(R, 'img', k)))
print('FINISHED sku', len(N), 'photos', sum(N.values()), 'MB', round(sz / 1e6, 1), flush=True)

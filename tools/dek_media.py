# Фото Dekomo: список tools/dek_src.json -> img/<АРТИКУЛ>/1..4.jpg (до 900 px) + t.jpg (320 px), tools/dek_media.json. Можно перезапускать.
# Ссылки из файла открываются только после входа в кабинет; те же снимки лежат на открытых страницах товаров.
import io, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T); S = json.load(open(os.path.join(T, 'dek_src.json')))
def url(x):
    d, f = x.split('/', 1); n = f.rsplit('.', 1)[0]
    return 'https://www.dekomo.ru/upload/resize_cache/detailPicture/' + urllib.parse.quote(f[:3] + '/' + n + ('' if d == 'photo' else '_' + d) + '.jpg')
def get(u):
    for a in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (alipo.ru catalog sync)'}), timeout=40).read()
        except urllib.error.HTTPError as e:
            if e.code == 404 or a == 2: raise
        except OSError:
            if a == 2: raise
        time.sleep(3)
def one(kv):
    sku, L = kv; d = os.path.join(R, 'img', sku); n = 0
    for x in L:
        f = os.path.join(d, f'{n+1}.jpg')
        if not os.path.exists(f):
            try: im = Image.open(io.BytesIO(get(url(x)))).convert('RGB')
            except Exception as e:
                print('ERR', sku, x, str(e)[:60], flush=True)
                if n == 0: return sku, 0  # без главного фото товар не публикуем
                continue
            os.makedirs(d, exist_ok=True); im.thumbnail((900, 900)); im.save(f, 'JPEG', quality=78, optimize=True, progressive=True)
            if n == 0: im.thumbnail((320, 320)); im.save(os.path.join(d, 't.jpg'), 'JPEG', quality=74, optimize=True)
        n += 1
    return sku, n
N = {}
with ThreadPoolExecutor(4) as ex:
    for k, n in ex.map(one, S.items()):
        if n: N[k] = n
json.dump(N, open(os.path.join(T, 'dek_media.json'), 'w'), indent=0)
sz = sum(os.path.getsize(os.path.join(R, 'img', k, f)) for k in N for f in os.listdir(os.path.join(R, 'img', k)))
print('FINISHED', len(N), 'из', len(S), 'снимков', sum(N.values()), 'МБ', round(sz / 1e6, 1), flush=True)

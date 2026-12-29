# Выкладка сайта в Yandex Object Storage: страницы в бакет alipo.ru, папка img/ в бакет img.alipo.ru.
# Отправляет только новые и изменённые файлы (сравнение по MD5). Нужен IAM-токен в переменной YC_TOKEN.
#   python tools/yc_deploy.py [--img] [--delete] [--check]
#   --img — проверить и фото; --delete — удалить из хранилища страницы, которых больше нет; --check — только показать разницу
import concurrent.futures as cf, gzip, hashlib, mimetypes, os, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); TOKEN = os.environ['YC_TOKEN'].strip()
S3 = os.environ.get('S3_HOST', 'https://storage.yandexcloud.net')
SKIP_DIR = {'.git', '.github', 'tools', 'img', '__pycache__'}; SKIP = {'CNAME', '.nojekyll', '.gitignore', 'ww.json', 'heat.json', 'measure.json', 'idn.json', 'me.json', 'hlt.json', 'energy.json', 'lussole.json', 'dekomo.json', 'rs.json', 'dekomo.json.gz', 'rs.json.gz', 'search.db', 'price_dk.json', 'price_rs.json'}
GZ = {'cat.json', 'stock.json', 'index.html', 'yml.xml', 'google.xml'}  # большие файлы главной: хранилище само не сжимает
TYPES = {'.html': 'text/html; charset=utf-8', '.json': 'application/json; charset=utf-8', '.xml': 'application/xml; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
         '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml', '.ico': 'image/x-icon'}
def req(method, bucket, key='', q='', data=None, h=None):
    u = f'{S3}/{bucket}/{urllib.parse.quote(key)}' + ('?' + q if q else '')
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=data, method=method, headers={'Authorization': 'Bearer ' + TOKEN, **(h or {})}), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == 5: raise RuntimeError(f'{method} {bucket}/{key}: {e.code} {e.read()[:200]}')
        except OSError:
            if i == 5: raise
        time.sleep(2 ** i / 2)
def listing(bucket):
    out, tok = {}, ''
    while True:
        x = ET.fromstring(req('GET', bucket, q='list-type=2&max-keys=1000' + ('&continuation-token=' + urllib.parse.quote(tok, safe='') if tok else '')))
        n = x.tag.split('}')[0] + '}'
        for c in x.iter(n + 'Contents'): out[c.find(n + 'Key').text] = c.find(n + 'ETag').text.strip('"')
        tok = x.findtext(n + 'NextContinuationToken') or ''
        if not tok: return out
def body(path, rel):
    d = open(path, 'rb').read()
    return ((d if d[:2] == b'\x1f\x8b' else gzip.compress(d, 9, mtime=0)), True) if rel in GZ else (d, False)
def sync(bucket, files, cache, delete):
    have = listing(bucket); up = []
    for rel, path in files.items():
        d, z = body(path, rel)
        if have.get(rel) != hashlib.md5(d).hexdigest(): up.append((rel, path))
    gone = [k for k in have if k not in files and not k.startswith('robot/') and not (os.environ.get('PAGES_OUT') and k.startswith(('p/', 'c/', 'podborki/', 'stati/')))]  # robot/ — отчёты робота
    print(f'{bucket}: файлов {len(files)}, в хранилище {len(have)}, отправить {len(up)}, лишних {len(gone)}', flush=True)
    if '--check' in sys.argv: print(up[:5], gone[:5]); return
    def put(x):
        rel, path = x; d, z = body(path, rel); e = os.path.splitext(rel)[1]
        h = {'Content-Type': TYPES.get(e) or mimetypes.guess_type(rel)[0] or 'application/octet-stream', 'Cache-Control': cache}
        if z: h['Content-Encoding'] = 'gzip'
        req('PUT', bucket, rel, data=d, h=h)
    with cf.ThreadPoolExecutor(24) as ex:
        for i, _ in enumerate(ex.map(put, up), 1):
            if i % 1000 == 0: print(' ', i, flush=True)
    if delete and gone:
        if len(gone) > max(200, len(have) // 5): sys.exit(f'СТОП: лишних слишком много ({len(gone)}), ничего не удалено')
        with cf.ThreadPoolExecutor(16) as ex: list(ex.map(lambda k: req('DELETE', bucket, k), gone))
site = {}
for d, ds, fs in os.walk(ROOT):
    if d == ROOT: ds[:] = [x for x in ds if x not in SKIP_DIR]
    for f in fs:
        if f in SKIP and d == ROOT: continue
        p = os.path.join(d, f); site[os.path.relpath(p, ROOT).replace(os.sep, '/')] = p
PO = bool(os.environ.get('PAGES_OUT'))  # страницы уже выложил build_pages.py, здесь только файлы корня
if len(site) < (10 if PO else 5000): sys.exit(f'СТОП: файлов сайта всего {len(site)}')
if '--img' in sys.argv:
    I = os.path.join(ROOT, 'img'); im = {os.path.relpath(os.path.join(d, f), I).replace(os.sep, '/'): os.path.join(d, f) for d, _, fs in os.walk(I) for f in fs}
    sync('img.alipo.ru', im, 'public, max-age=2592000', False)
sync(os.environ.get('SITE_BUCKET', 'alipo.ru'), site, 'public, max-age=600', '--delete' in sys.argv)
print('ГОТОВО')

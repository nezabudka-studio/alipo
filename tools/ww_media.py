# Сбор фото и документов Wonzon & Woghand из базы материалов designdocs.wonzonwoghand.ru
# Запуск: python tools/ww_media.py crawl   -> tools/ww_index.json (список файлов)
#         python tools/ww_media.py photos  -> img/<SKU>/t.jpg, 1.jpg..N.jpg + tools/ww_media.json
import sys, re, json, os, io, html, urllib.parse, urllib.request, concurrent.futures as cf
BASE = 'https://designdocs.wonzonwoghand.ru'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'tools')
UA = {'User-Agent': 'Mozilla/5.0 alipo.ru catalog sync'}

def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            err = e
    raise err

def listdir(path):
    h = get(BASE + '/f' + urllib.parse.quote(path)).decode('utf-8', 'replace')
    dirs, files = [], []
    for m in re.finditer(r'href="(/f/[^"]+)"', h):
        p = urllib.parse.unquote(html.unescape(m.group(1))[2:])
        if p.startswith(path + '/') and p.count('/') == path.count('/') + 1:
            dirs.append(p)
    for m in re.finditer(r'href="/api/download\?path=([^"]+)"', h):
        p = urllib.parse.unquote(html.unescape(m.group(1)))
        if p.startswith(path + '/') and p.count('/') == path.count('/') + 1:
            files.append(p)
    return sorted(set(dirs)), sorted(set(files))

def crawl():
    roots = ['/3. Фото и видео/Полный фото-контент', '/4. Документы', '/1. Каталоги и презентации']
    out = []
    todo = list(roots)
    seen = set()
    while todo:
        batch = [p for p in todo if p not in seen]; todo = []
        seen.update(batch)
        with cf.ThreadPoolExecutor(8) as ex:
            for p, (d, f) in zip(batch, ex.map(lambda x: listdir(x), batch)):
                todo += d; out += f
        print('folders', len(seen), 'files', len(out), flush=True)
    json.dump(out, open(os.path.join(TOOLS, 'ww_index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

SKU = re.compile(r'^(WW-[A-Za-z0-9\-]+?)(?:[_ ]\(?(\d+)\)?)?\.(jpe?g|png|webp)$', re.I)

def photos():
    from PIL import Image
    idx = json.load(open(os.path.join(TOOLS, 'ww_index.json'), encoding='utf-8'))
    want = set(json.load(open(os.path.join(ROOT, 'ww.json'), encoding='utf-8')) and [p['sku'] for p in json.load(open(os.path.join(ROOT, 'ww.json'), encoding='utf-8'))])
    by = {}
    for p in idx:
        if not p.startswith('/3. Фото'): continue
        name = p.rsplit('/', 1)[1]
        m = SKU.match(name)
        folder = p.rsplit('/', 2)[1]
        sku = m.group(1).upper() if m else (folder.upper() if folder.upper().startswith('WW-') else None)
        if not sku or sku not in want: continue
        n = int(m.group(2)) if m and m.group(2) else 0
        by.setdefault(sku, []).append((n, p))
    MAXN = 8
    jobs = []
    for sku, lst in by.items():
        lst.sort()
        for i, (n, p) in enumerate(lst[:MAXN], 1):
            jobs.append((sku, i, p))
    print('skus with photos', len(by), 'images', len(jobs), flush=True)
    def work(j):
        sku, i, p = j
        d = os.path.join(ROOT, 'img', sku); os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, f'{i}.jpg')
        if os.path.exists(dst): return sku, i, True
        try:
            im = Image.open(io.BytesIO(get(BASE + '/api/download?path=' + urllib.parse.quote(p)))).convert('RGB')
            im.thumbnail((900, 900)); im.save(dst, 'JPEG', quality=78, optimize=True, progressive=True)
            if i == 1:
                t = im.copy(); t.thumbnail((360, 360)); t.save(os.path.join(d, 't.jpg'), 'JPEG', quality=75, optimize=True)
            return sku, i, True
        except Exception as e:
            return sku, i, False
    res = {}; done = 0; fail = 0
    with cf.ThreadPoolExecutor(8) as ex:
        for sku, i, ok in ex.map(work, jobs):
            done += 1
            if ok: res.setdefault(sku, []).append(i)
            else: fail += 1
            if done % 200 == 0: print('done', done, 'fail', fail, flush=True)
    json.dump({k: sorted(v) for k, v in res.items()}, open(os.path.join(TOOLS, 'ww_media.json'), 'w'), indent=0)
    print('FINISHED', done, 'fail', fail, flush=True)

if __name__ == '__main__':
    {'crawl': crawl, 'photos': photos}[sys.argv[1]]()

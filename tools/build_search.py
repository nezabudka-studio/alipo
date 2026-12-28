# База поиска магазина: search.db.gz (SQLite FTS5) и meta.json (счётчики и плитки разделов). Вызывает build_pages.py: build(ROOT, slim, P)
# Функция tools/yc_search/index.py скачивает search.db.gz с сайта и отвечает на запросы главной.
import collections, gzip, json, os, re, sqlite3
LOOK = str.maketrans('авсенкмортхуё', 'abcehkmoptxye')
EXTRA = {'Комплектующие для светильников', 'Комплектующие для мебели', 'Трековые системы', 'Светодиодные ленты и профили'}  # в выдаче поиска после самих товаров
def stem(w):
    if len(w) < 4 or not re.fullmatch('[а-я]+', w): return w
    return re.sub(r'(иями|ями|ами|ого|его|ому|ему|ыми|ими|ием|иях|ая|яя|ое|ее|ые|ие|ый|ий|ой|ую|юю|ых|их|ым|им|ом|ем|ов|ев|ей|ах|ях|ам|ям|а|я|ы|и|о|е|у|ю|ь)$', '', w)
def words(s):
    for w in re.findall(r'[a-zа-я0-9]+', str(s).lower().replace('ё', 'е').replace('×', 'x')):
        yield stem(w) if not re.search(r'\d', w) else w.translate(LOOK)  # Е27 и E27, 160х200 и 160x200 — одно и то же
def size(v):  # 200×160 ищут и как 160х200
    x = re.findall(r'\d+', v or ''); return f'{x[0]}x{x[1]} {x[1]}x{x[0]}' if len(x) == 2 else ''
def build(root, slim, P):
    db = os.path.join(root, 'search.db')
    if os.path.exists(db): os.remove(db)
    D = sqlite3.connect(db)
    D.executescript('pragma journal_mode=off; pragma synchronous=off; pragma page_size=8192;'
        'create table p(id integer primary key, sku text unique, price real, av int, w int, c int, s int, b int, t text, j text, q int, f int);'
        'create table n(id integer primary key, v text unique); create table v(w text primary key, k int);'
        "create virtual table f using fts5(t, content='', detail=none, columnsize=0, prefix='2 3');")
    N = {}
    def nid(v):
        if not v: return None
        if v not in N: N[v] = len(N) + 1
        return N[v]
    fts = []; rows = []
    for i, (d, p) in enumerate(zip(slim, P), 1):
        assert d['sku'] == p['sku']
        av = 1 if p.get('q') is None or p['q'] > 0 else 0
        rows.append((i, d['sku'], d['price'], av, 1 if d['cat'] in EXTRA else 0, nid(d['cat']), nid(d.get('sub') or d['cat']), nid(d.get('br')), d.get('b'), json.dumps(d, ensure_ascii=False, separators=(',', ':')), p.get('q'), 1 if p.get('ph') or p.get('img') else 0))
        sp = dict(tuple(x) for x in p.get('sp', []) if len(x) == 2)
        fts.append((i, ' '.join(dict.fromkeys(words(' '.join(str(x or '') for x in (d['name'], d['sku'], p.get('art'), d.get('br'), d['cat'], d.get('sub'), p.get('u0'), d.get('col'), d.get('color'), d.get('mat'), p.get('bc'), sp.get('Стиль'), sp.get('Цоколь'), sp.get('Обивка'), sp.get('Помещение'), size(sp.get('Спальное место, см')))))))))
    D.executemany('insert into p values(?,?,?,?,?,?,?,?,?,?,?,?)', rows); D.executemany('insert into n values(?,?)', [(v, k) for k, v in N.items()]); D.executemany('insert into f(rowid, t) values(?,?)', fts)
    V = collections.Counter(w for _, t in fts for w in t.split() if re.fullmatch('[а-я]{4,}', w)); D.executemany('insert into v values(?,?)', [(w, k) for w, k in V.items() if k >= 3])
    D.executescript("insert into f(f) values('optimize'); create index pc on p(c, s); create index pt on p(t) where t is not null; analyze;"); D.commit(); D.execute('vacuum'); D.close()
    raw = open(db, 'rb').read(); open(db + '.gz', 'wb').write(gzip.compress(raw, 6, mtime=0)); os.remove(db)
    lite = lambda d: {k: d[k] for k in ('sku', 'ph', 'img') if d.get(k)}
    im = {}
    for av in (True, False):
        for d, p in zip(slim, P):
            if d.get('ph') and d['cat'] not in im and (not av or p.get('q') is None or p['q'] > 0): im[d['cat']] = lite(d)
    new = [d for d in slim if d.get('b') == 'new']; new = [d for d in new if d.get('q') != 0][:8] or new[:8]
    M = {'n': len(slim), 'new': sum(d.get('b') == 'new' for d in slim), 'sale': sum(d.get('b') == 'sale' for d in slim), 'cn': dict(collections.Counter(d['cat'] for d in slim)), 'im': im, 'home': new}
    json.dump(M, open(os.path.join(root, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('поиск: товаров', len(slim), 'база', len(raw) >> 20, 'МБ, сжатая', round(os.path.getsize(db + '.gz') / 2**20, 1), 'МБ')

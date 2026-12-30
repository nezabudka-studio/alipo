# Поиск и фильтры магазина (Yandex Cloud Functions, python312, открытая функция, только чтение публичных данных).
#   ?a=s&q=&c=раздел|#группа&s=подраздел&b=бренд&min=&max=&av=1&o=asc|desc&t=new|sale&off=0&n=48  -> {n, items, subs, brs, drop}
#   ?a=i&k=артикул,артикул -> {items}
import base64, difflib, gzip, json, os, re, sqlite3, time, urllib.parse, urllib.request
SRC = os.environ['DB_URL']; F = '/tmp/search.db'; S = {'t': 0, 'e': None, 'db': None}
LOOK = str.maketrans('авсенкмортхуё', 'abcehkmoptxye')
def stem(w):
    if len(w) < 4 or not re.fullmatch('[а-я]+', w): return w
    return re.sub(r'(иями|ями|ами|ого|его|ому|ему|ыми|ими|ием|иях|ая|яя|ое|ее|ые|ие|ый|ий|ой|ую|юю|ых|их|ым|им|ом|ем|ов|ев|ей|ах|ях|ам|ям|а|я|ы|и|о|е|у|ю|ь)$', '', w)
def words(s):
    return [stem(w) if not re.search(r'\d', w) else w.translate(LOOK) for w in re.findall(r'[a-zа-я0-9]+', s.lower().replace('ё', 'е').replace('×', 'x'))]
# марки, которые набирают по-русски; ищем оба написания
RU = {'дкс': 'dkc', 'иэк': 'iek', 'иек': 'iek', 'экф': 'ekf', 'екф': 'ekf', 'абб': 'abb', 'шнейдер': 'schneider', 'шнайдер': 'schneider', 'легранд': 'legrand', 'легран': 'legrand', 'рексант': 'rexant', 'ферон': 'feron', 'люссол': 'lussole', 'леденц': 'ledvance', 'ледванс': 'ledvance', 'навигатор': 'navigator', 'валфекс': 'valfex', 'тдм': 'tdm', 'осрам': 'osram', 'филипс': 'philips', 'гаусс': 'gauss', 'одеон': 'odeon', 'майтон': 'maytoni', 'майтони': 'maytoni', 'ситилюкс': 'citilux', 'кнх': 'knx', 'эра': 'era'}
RU = {f(stem(k)): v for k, v in RU.items() for f in (str, lambda x: x.translate(LOOK))}
KEY = dict(zip("йцукенгшщзхъфывапролджэячсмитьбю", "qwertyuiop[]asdfghjkl;'zxcvbnm,.")); YEK = {v: k for k, v in KEY.items()}
def swap(w): return ''.join(KEY.get(c, c) for c in w) if re.search('[а-я]', w) else ''.join(YEK.get(c, c) for c in w)  # забыли сменить раскладку
CODE = lambda w: len(re.findall(r'\d', w)) >= 3 and w[-1] != '*'  # похоже на артикул
STOP = {'для', 'на', 'в', 'с', 'и', 'из', 'под', 'от', 'по', 'со', 'к', 'у'}
def db():
    if S['db'] and time.time() - S['t'] < 300: return S['db']
    try:
        r = urllib.request.urlopen(urllib.request.Request(SRC, headers={'If-None-Match': S['e']} if S['e'] else {}), timeout=20)
        e = r.headers.get('ETag'); d = gzip.decompress(r.read()); f = f'{F}.{int(time.time())}'
        open(f, 'wb').write(d); new = sqlite3.connect(f, check_same_thread=False); new.execute('select count(*) from n').fetchone()
        old, S['db'], S['e'] = S.get('f'), new, e; S['f'] = f; S['N'] = {v: i for i, v in new.execute('select id, v from n')}; S['R'] = {i: v for v, i in S['N'].items()}; S['V'] = dict(new.execute('select w, k from v')); S['W'] = [(i, set(words(v))) for i, v in S['R'].items()]
        if old and os.path.exists(old): os.remove(old)
    except urllib.error.HTTPError as x:
        if x.code != 304 and not S['db']: raise
    except Exception:
        if not S['db']: raise
    S['t'] = time.time(); return S['db']
def search(g):
    D = db(); W = []; A = []; drop = []; fix = []; Q = set()
    ws = [w for w in dict.fromkeys(words(g.get('q', '')[:120])) if w not in STOP][:8]; T = []
    if any(CODE(w) for w in ws): ws = [w for w in ws if w not in ('арт', 'артикул', 'код')]
    hit = lambda m: D.execute('select 1 from f where f match ? limit 1', (m,)).fetchone()
    q0 = []
    for w in ws:  # DKC51320 без пробела: делим, если целиком такого нет
        m = re.fullmatch(r'([a-zа-я]{2,})(\d{3,}[a-zа-я0-9]*)', w)
        q0 += [stem(m[1]), m[2]] if m and not hit(f'"{w}"*') else [w]
    for w in dict.fromkeys(q0):
        x = f'"{w}"'; r = RU.get(w)
        if r and hit(f'"{r}"'): T.append(f'({x} OR "{r}")')
        elif hit(x): T.append(x)
        elif len(w) > 1 and hit(x + '*'): T.append(x + '*')
        else:  # опечатка: ближайшее слово из каталога
            m = difflib.get_close_matches(w, [v for v in S['V'] if abs(len(v) - len(w)) < 3], 5, 0.78) if re.fullmatch('[а-я]{4,}', w) else []
            if m: m = max(m, key=lambda v: (round(difflib.SequenceMatcher(None, v, w).ratio(), 1), S['V'][v])); T.append(f'"{m}"'); w = m; fix.append(m)
            else:
                v = next((v for v in (w.translate(LOOK), *(words(swap(w)) or [''])[:1]) if len(v) > 1 and v != w and hit(f'"{v}"')), None)  # русские буквы вместо латинских или не та раскладка
                if not v: drop.append(w); continue
                T.append(f'"{v}"'); w = v; fix.append(v)
        Q.add(w)
    if ws and not T: return {'n': 0, 'items': [], 'subs': [], 'brs': [], 'drop': drop}
    if len(T) > 1 and not hit(' AND '.join(T)):  # вместе не встречаются: убираем одно слово, чтобы нашлось больше всего
        c = [(D.execute('select count(*) from f where f match ?', (' AND '.join(T[:i] + T[i + 1:]),)).fetchone()[0], i) for i in range(len(T)) if not CODE(T[i]) or all(map(CODE, T))]; i = max(c)[1]; drop.append(re.sub(r'["*()]| OR .*', '', T.pop(i)))
    if T: W.append('id in (select rowid from f where f match ?)'); A.append(' AND '.join(T))
    nid = lambda v: S['N'].get(v, -1)
    if g.get('c'):
        c = [nid(x) for x in g['c'].split('|')][:40]; W.append(f"c in ({','.join('?' * len(c))})"); A += c
    if g.get('t') in ('new', 'sale'): W.append('t=?'); A.append(g['t'])
    num = lambda k: float(g[k]) if re.fullmatch(r'\d{1,9}(\.\d+)?', g.get(k, '')) else None
    base, ba = ' and '.join(W) or '1', list(A)
    cnt = lambda col, w, a: [S['R'][x] for x, in D.execute(f'select {col} from p where {w} and {col} is not null group by 1', a)]
    subs = sorted(cnt('s', base, ba)) if g.get('c') and '|' not in g['c'] else []
    if g.get('s'): W.append('s=?'); A.append(nid(g['s']))
    w2, a2 = ' and '.join(W) or '1', list(A); brs = sorted(cnt('b', w2, a2), key=str.lower)
    if g.get('b'): W.append('b=?'); A.append(nid(g['b']))
    if num('min') is not None: W.append('price>=?'); A.append(num('min'))
    if num('max'): W.append('price<=?'); A.append(num('max'))
    if g.get('av') == '1': W.append('av=1')
    w = ' and '.join(W) or '1'; n = D.execute(f'select count(*) from p where {w}', A).fetchone()[0]
    o = {'asc': 'price, id', 'desc': 'price desc, id'}.get(g.get('o'), '')
    if not o:
        m = [i for i, v in S['W'] if Q & v and Q <= v | set(drop)] or [i for i, v in S['W'] if Q & v]  # сначала разделы, в названии которых есть слова запроса
        o = (f"(s in ({','.join(map(str, m[:200]))})) desc, " if T and m else '') + ('w, ' if T else '') + 'f desc, av desc, id'
    lim = min(int(num('n') or 48), 96); off = int(num('off') or 0)
    return {'n': n, 'items': [json.loads(j) for j, in D.execute(f'select j from p where {w} order by {o} limit {lim} offset {off}', A)], 'subs': subs, 'brs': brs, 'drop': drop, 'fix': fix}
def handler(event, context):
    g = event.get('queryStringParameters') or {}; h = {'Access-Control-Allow-Origin': '*', 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'public, max-age=120'}
    try:
        if g.get('a') == 'i':
            k = g.get('k', '').split('|')[:100]; R = db().execute(f"select sku, j, q from p where sku in ({','.join('?' * len(k))})", k).fetchall(); r = {'items': [json.loads(x[1]) for x in R], 'stk': {x[0]: x[2] for x in R if x[2] is not None}}
        else: r = search(g)
        code = 200
    except Exception as e: print('ОШИБКА', repr(e)); r = {'error': 1}; code = 500; h['Cache-Control'] = 'no-store'
    b = json.dumps(r, ensure_ascii=False, separators=(',', ':')).encode()
    if 'gzip' in str({k.lower(): v for k, v in (event.get('headers') or {}).items()}.get('accept-encoding', '')):
        h['Content-Encoding'] = 'gzip'; h['Vary'] = 'Accept-Encoding'; return {'statusCode': code, 'headers': h, 'isBase64Encoded': True, 'body': base64.b64encode(gzip.compress(b, 5)).decode()}
    return {'statusCode': code, 'headers': h, 'body': b.decode()}

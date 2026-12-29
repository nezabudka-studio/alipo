# Цены и остатки Русского Света и Dekomo (Yandex Cloud Functions, python312). Таймеры каждую ночь, режимы rs и dk.
# Входы лежат в Lockbox (секрет alipo-suppliers: RS_LOGIN, RS_PASSWORD, DEKOMO_TOKEN), функция получает их через переменные. В журнал и файлы не пишутся.
# Результат в закрытом бакете alipo-robot: price_rs.json, price_dk.json = {"t": время, "p": {артикул: [цена, остаток]}}; закупочных цен там нет.
# Цена null = не продавать (розница не выше закупки). Утренний робот подставляет цены при сборке (tools/build_pages.py).
import base64, gzip, json, os, time, urllib.error, urllib.parse, urllib.request
S3 = os.environ.get('S3_HOST', 'https://storage.yandexcloud.net'); B = 'alipo-robot'; MSK = 14030
RS = os.environ.get('RS_HOST', 'https://cdis.russvet.ru/rs/'); DK = os.environ.get('DK_HOST', 'https://www.dekomo.ru/b2bentire/reservation/remains.php'); GAP = float(os.environ.get('GAP', '0.8')); last = [0.0]
class Stop(Exception): pass
def s3(m, key, tok, d=None):
    return urllib.request.urlopen(urllib.request.Request(f'{S3}/{B}/{key}', data=d, method=m, headers={'Authorization': 'Bearer ' + tok}), timeout=120).read()
def call(url, data=None, h={}):
    for i in range(5):
        w = last[0] + GAP - time.time()
        if w > 0: time.sleep(w)
        last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers={'User-Agent': 'alipo.ru', **h}), timeout=60) as r: return json.loads(r.read().decode('utf-8-sig')), r.headers
        except urllib.error.HTTPError as e:
            if e.code == 401: raise Stop('поставщик не принял вход (401)')
            if e.code in (403, 429): raise Stop(f'поставщик просит паузу ({e.code})')
            if e.code in (400, 404): return None, {}
        except (OSError, ValueError): pass
        time.sleep(5 * (i + 1))
    raise Stop('поставщик не отвечает')
def items(tok, f): return json.loads(gzip.decompress(s3('GET', f, tok)))
def rs(tok, dk):
    A = {'Authorization': 'Basic ' + base64.b64encode(f"{os.environ['RS_LOGIN']}:{os.environ['RS_PASSWORD']}".encode()).decode(), 'Content-Type': 'application/json'}
    P = items(tok, 'rs.json.gz'); ref = {p['sku'][3:]: p.get('ref') for p in P}; C = list(ref); R = {}; q = {}
    for i in range(0, len(C), 50):
        for x in call(RS + 'massprice', json.dumps({'items': [int(c) for c in C[i:i + 50]]}).encode(), A)[0] or []:
            v = x['Price']; c = str(x.get('rscode') or x.get('RSCode')); pr = v.get('Retail_w_VAT') or 0; cost = v.get('Personal_w_VAT') or 0
            if ref.get(c) and (dk.get(ref[c]) or [0])[0]: pr = dk[ref[c]][0]  # тот же товар есть на dekomo.ru: цена оттуда (решение владельца)
            if pr: R[c] = pr if pr > cost * 1.001 else None
    p = n = 1
    while p <= n and p < 4000:
        d, h = call(RS + f'residue/all/{MSK}?page={p}&rows=200&category=all&partnerstock=N', None, A)
        if d is None: break
        n = int(h.get('x-pagination-page-count') or 1); p += 1
        for x in d['residues']:
            if str(x['CODE']) in ref: q[str(x['CODE'])] = max(0, int(x['RESIDUE'] or 0))
        if len(q) == len(ref): break
    if len(q) < len(ref) * 0.5: raise Stop(f'остатки неполные: {len(q)} из {len(ref)}')
    return {'RS-' + c: [v, q.get(c, 0)] for c, v in R.items()}, len(ref)
def dekomo(tok):
    P = items(tok, 'dekomo.json.gz'); K = {p['sku'][3:] if p['sku'].startswith('DK-') else p['sku']: p['sku'] for p in P}; C = list(K); R = {}
    for i in range(0, len(C), 50):
        d, _ = call(DK, json.dumps({'TOKEN': os.environ['DEKOMO_TOKEN'].strip(), 'ACTION': 'remains', 'ITEMS': C[i:i + 50]}).encode(), {'Content-Type': 'application/json'})  # только JSON: обычную форму их сервер не разбирает
        d = {k.lower(): v for k, v in (d or {}).items()}
        if str(d.get('status', '')).lower() != 'ok': raise Stop('Dekomo: ' + str(d.get('status'))[:150])
        for a, x in (d.get('items') or {}).items():
            if not isinstance(x, dict) or a not in K: continue
            pr = float(x.get('MRC') or 0); w = int(float(x.get('WHAREHOUSE') or 0))
            if pr > 0: R[K[a]] = [int(pr) if pr == int(pr) else pr, max(0, w)]  # наличие = склад в Москве; удалённый склад = под заказ
    return R, len(K)
def handler(event, context):
    tok = context.token['access_token']; mode = 'rs'
    try: mode = event['messages'][0]['details'].get('payload') or 'rs'
    except (KeyError, IndexError, TypeError): mode = event.get('mode', 'rs') if isinstance(event, dict) else 'rs'
    st = {'mode': mode, 'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'ok': False, 'error': ''}
    try:
        dk = {}
        if mode == 'rs':
            try: dk = json.loads(s3('GET', 'price_dk.json', tok))['p']
            except urllib.error.HTTPError: pass
        R, n = dekomo(tok) if mode == 'dk' else rs(tok, dk)
        if len(R) < n * 0.7: raise Stop(f'цены неполные: {len(R)} из {n}')
        s3('PUT', f'price_{mode}.json', tok, json.dumps({'t': int(time.time()), 'p': R}, separators=(',', ':')).encode()); st.update(ok=True, all=n, got=len(R), stock=sum(v[1] > 0 for v in R.values()))
    except Exception as e: st['error'] = str(e)[:300] if isinstance(e, Stop) else repr(e)[:300]
    s3('PUT', f'price_{mode}_report.json', tok, json.dumps(st, ensure_ascii=False).encode()); print(json.dumps(st, ensure_ascii=False)); return {'statusCode': 200, 'body': json.dumps(st, ensure_ascii=False)}

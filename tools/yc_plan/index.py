# Проекты с доски /plan/ в базе YDB (Yandex Cloud Functions, python312, открытая функция).
#   GET ?id=НОМЕР -> {id, n, d, u};  POST {n, d} -> {id, key};  POST {id, key, n, d} -> правка;  POST {id, key, del: 1} -> удаление
# Кто знает номер, видит проект. Менять и удалять может только браузер, у которого есть key; в базе лежит его sha256.
# Имён, телефонов и IP-адресов в базе нет. Таблица plans: id, k, n, d, c (создан), u (изменён).
import base64, hashlib, hmac, json, os, re, secrets, time, urllib.error, urllib.request
EP = os.environ['DOC_API']; ABC = '23456789ABCDEFGHJKMNPQRSTUVWXYZ'; HITS = {}
class Bad(Exception): pass
class Db(Exception): pass
def db(tok, op, **a):
    r = urllib.request.Request(EP, data=json.dumps({'TableName': 'plans', **a}).encode(), headers={'Authorization': 'Bearer ' + tok, 'X-Amz-Target': 'DynamoDB_20120810.' + op, 'Content-Type': 'application/x-amz-json-1.0'})
    for n in range(5):  # перегрузка и обрывы связи: повторяем, все операции можно повторять безопасно
        try:
            with urllib.request.urlopen(r, timeout=6) as x: return json.loads(x.read() or b'{}')
        except urllib.error.HTTPError as e:
            t = e.read().decode('utf-8', 'replace')[:300]
            if n == 4 or e.code < 500 and not re.search('Throughput|Throttl|Limit|Overload', t): raise Db(f'{op} {e.code} ' + ''.join(re.findall(r'#(\w+)', t)[:1]))
        except OSError as e:
            if n == 4: raise Db(f'{op} {type(e).__name__}')
        time.sleep(.25 * 2 ** n)
def get(tok, i): return db(tok, 'GetItem', Key={'id': {'S': i}}, ConsistentRead=True).get('Item')
def limit(ip):  # не больше 40 записей за 10 минут с одного адреса; адрес живёт только в памяти
    t = time.time(); L = HITS[ip] = [x for x in HITS.get(ip, []) if t - x < 600] + [t]
    if len(HITS) > 5000: HITS.clear()
    if len(L) > 40: raise Bad(429)
def check(d):
    if not isinstance(d, dict) or not isinstance(d.get('f'), list) or not 1 <= len(d['f']) <= 4: raise Bad(400)
    for f in d['f']:
        if not isinstance(f, dict) or not isinstance(f.get('r'), list) or not isinstance(f.get('i'), list) or len(f['r']) > 60 or len(f['i']) > 600: raise Bad(400)
    if not any(f['r'] for f in d['f']): raise Bad(400)
    s = json.dumps({'f': d['f'], 'ep': str(d.get('ep') or '')[:10]}, ensure_ascii=False, separators=(',', ':'))
    if len(s.encode()) > 150000: raise Bad(413)
    return s
def run(e, tok):
    if e.get('httpMethod') != 'POST':
        i = str((e.get('queryStringParameters') or {}).get('id', ''))
        if not re.fullmatch(f'[{ABC}]{{8}}', i): raise Bad(404)
        x = get(tok, i)
        if not x: raise Bad(404)
        return {'id': i, 'n': x['n']['S'], 'd': json.loads(x['d']['S']), 'u': int(x['u']['N'])}
    limit(((e.get('requestContext') or {}).get('identity') or {}).get('sourceIp', ''))
    b = e.get('body') or ''; b = base64.b64decode(b) if e.get('isBase64Encoded') else b.encode()
    if len(b) > 400000: raise Bad(413)
    try: q = json.loads(b)
    except ValueError: raise Bad(400)
    if not isinstance(q, dict): raise Bad(400)
    now = int(time.time()); i = q.get('id'); old = None
    if i:
        if not re.fullmatch(f'[{ABC}]{{8}}', str(i)): raise Bad(404)
        old = get(tok, i)
        if not old: raise Bad(404)
        if not hmac.compare_digest(old['k']['S'], hashlib.sha256(str(q.get('key', '')).encode()).hexdigest()): raise Bad(403)
        if q.get('del'): db(tok, 'DeleteItem', Key={'id': {'S': i}}); return {'id': i, 'del': 1}
    d = check(q.get('d')); n = re.sub(r'[\x00-\x1f<>]', ' ', str(q.get('n') or '')).strip()[:60] or 'Проект'
    key = None if old else secrets.token_urlsafe(24); k = old['k'] if old else {'S': hashlib.sha256(key.encode()).hexdigest()}
    for _ in range(3):
        j = i or ''.join(secrets.choice(ABC) for _ in range(8))
        it = {'id': {'S': j}, 'k': k, 'n': {'S': n}, 'd': {'S': d}, 'c': old['c'] if old else {'N': str(now)}, 'u': {'N': str(now)}}
        if not old and get(tok, j): continue
        db(tok, 'PutItem', Item=it); return {'id': j, 'n': n, 'u': now, **({'key': key} if key else {})}
    raise Bad(503)
def handler(e, c):
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Allow-Methods': 'GET, POST', 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store'}
    if e.get('httpMethod') == 'OPTIONS': return {'statusCode': 204, 'headers': H}
    try: return {'statusCode': 200, 'headers': H, 'body': json.dumps(run(e, c.token['access_token']), ensure_ascii=False)}
    except Bad as x: return {'statusCode': x.args[0], 'headers': H, 'body': '{"error":1}'}
    except (Db, KeyError) as x:
        print('ошибка базы:', repr(x)); return {'statusCode': 503, 'headers': H, 'body': json.dumps({'error': str(x)[:80]})}

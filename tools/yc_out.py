# Страницы сразу в хранилище, без записи на диск (в функции Яндекса только 512 МБ места, а страниц больше 700 МБ).
# Включается переменной PAGES_OUT=<бакет> (нужен YC_TOKEN). Отправляются только изменившиеся страницы (MD5), исчезнувшие удаляются в finish().
import concurrent.futures as cf, hashlib, os, threading, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET
S3 = os.environ.get('S3_HOST', 'https://storage.yandexcloud.net'); B = os.environ.get('PAGES_OUT', ''); DIRS = ('p/', 'c/', 'podborki/', 'stati/')
def req(m, key='', q='', d=None, h=None):
    u = f'{S3}/{B}/{urllib.parse.quote(key)}' + ('?' + q if q else '')
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=d, method=m, headers={'Authorization': 'Bearer ' + os.environ['YC_TOKEN'], **(h or {})}), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == 5: raise RuntimeError(f'{m} {key}: {e.code}')
        except OSError:
            if i == 5: raise
        time.sleep(2 ** i / 2)
def _list(prefix):
    out, tok = {}, ''
    while True:
        x = ET.fromstring(req('GET', q='list-type=2&max-keys=1000&prefix=' + urllib.parse.quote(prefix, safe='') + ('&continuation-token=' + urllib.parse.quote(tok, safe='') if tok else ''))); n = x.tag.split('}')[0] + '}'
        for c in x.iter(n + 'Contents'): out[c.find(n + 'Key').text] = c.find(n + 'ETag').text.strip('"')
        tok = x.findtext(n + 'NextContinuationToken') or ''
        if not tok: return out
HAVE = {}; SEEN = set(); EX = cf.ThreadPoolExecutor(32); SEM = threading.Semaphore(400); ERR = []; N = [0]
def start():
    P = ['p/' + c for c in 'abcdefghijklmnopqrstuvwxyz0123456789'] + list(DIRS[1:])  # список частями параллельно
    for d in EX.map(_list, P): HAVE.update(d)
def write(rel, text):
    """True, если страница новая или изменилась."""
    k = rel + '/index.html'; d = text.encode(); SEEN.add(k)
    if HAVE.get(k) == hashlib.md5(d).hexdigest(): return False
    if ERR: raise RuntimeError('выкладка: ' + ERR[0])
    SEM.acquire(); N[0] += 1
    def go():
        try: req('PUT', k, d=d, h={'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'public, max-age=600'})
        except Exception as e: ERR.append(str(e)[:200])
        finally: SEM.release()
    EX.submit(go); return True
def finish():
    EX.shutdown(wait=True)
    if ERR: raise RuntimeError('выкладка: ' + ERR[0])
    gone = [k for k in HAVE if k not in SEEN]
    if len(gone) > max(500, len(HAVE) // 4) and not os.environ.get('MASS_DELETE'): raise RuntimeError(f'лишних страниц слишком много ({len(gone)}), ничего не удалено')
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(lambda k: req('DELETE', k), gone))
    print(f'страницы в хранилище: всего {len(SEEN)}, отправлено {N[0]}, удалено {len(gone)}', flush=True)

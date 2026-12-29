# Робот магазина в Yandex Cloud Functions (python312). Запускают таймеры:
#   stock — каждое утро: остатки и цены W&W (tools/ww_stock.py), сборка, выкладка;
#   sync  — каждые 30 минут: если на GitHub изменились исходники (статьи, код, прайсы), взять их, собрать и выложить.
# Рабочая копия сайта без фото — state.zip в закрытом бакете alipo-robot. Отчёт — https://alipo.ru/robot/status.json, его проверяет GitHub.
import hashlib, io, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
SRC = 'alipo-robot'; S3 = os.environ.get('S3_HOST', 'https://storage.yandexcloud.net'); GH = os.environ.get('GH_API', 'https://api.github.com'); RAW = os.environ.get('GH_RAW', 'https://raw.githubusercontent.com'); REPO = 'nezabudka-studio/alipo'; REF = os.environ.get('GH_REF', 'main'); W = os.environ.get('WORK', '/tmp') + '/w'  # каталог большой: рабочая папка на временном диске функции
SELF = ('cat.json', 'stock.json', 'meta.json', 'search.db.gz', 'sitemap.xml', 'yml.xml', 'google.xml', 'robots.txt')  # робот собирает их сам
GEN = ('p/', 'c/', 'podborki/', 'stati/', 'img/', 'tools/me/', 'tools/yc_robot/')  # собираются роботом или ему не нужны
def http(url, method='GET', data=None, h=None, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers={'User-Agent': 'alipo-robot', **(h or {})}), timeout=120) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1: raise
        except OSError:
            if i == tries - 1: raise
        time.sleep(3 * (i + 1))
def s3(method, bucket, key, tok, data=None, **h):
    return http(f'{S3}/{bucket}/{urllib.parse.quote(key)}', method, data, {'Authorization': 'Bearer ' + tok, **{k.replace('_', '-'): v for k, v in h.items()}})
def github(seen):
    """Исходники, которые изменились на GitHub с прошлого раза: {путь: sha}."""
    J = lambda u: json.loads(http(f'{GH}/repos/{REPO}/git/trees/{u}', tries=2))
    root = J(REF); now = {}
    for t in root['tree']:
        if t['type'] == 'blob': now[t['path']] = t['sha']
        elif t['path'] == 'tools':
            sub = J(t['sha'] + '?recursive=1'); assert not sub.get('truncated')
            now.update({'tools/' + x['path']: x['sha'] for x in sub['tree'] if x['type'] == 'blob'})
    now = {k: v for k, v in now.items() if not k.startswith(GEN) and k not in SELF}
    return now, {k: v for k, v in now.items() if seen.get(k) != v}, [k for k in seen if k not in now]
def sha(d): return hashlib.sha1(b'blob %d\0' % len(d) + d).hexdigest()
def run(cmd, env=None):
    r = subprocess.run([sys.executable, *cmd], cwd=W, env={**os.environ, 'TZ': 'Europe/Moscow', 'PYTHONDONTWRITEBYTECODE': '1', **(env or {})}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
    print(r.stdout[-6000:], flush=True); return r.returncode, r.stdout
def main(mode, tok):
    st = {'mode': mode, 'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'ok': False, 'held': '', 'big': '', 'error': ''}
    seen = json.loads(s3('GET', SRC, 'seen.json', tok)); err = ''
    try: now, new, gone = github(seen)
    except Exception as e: now, new, gone, err = seen, {}, [], f'GitHub недоступен: {e!r}'; print(err)
    if mode == 'sync' and not new and not gone: print('изменений нет'); return st
    shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
    zipfile.ZipFile(io.BytesIO(s3('GET', SRC, 'state.zip', tok))).extractall(W)
    have = lambda k: os.path.exists(os.path.join(W, k)) and sha(open(os.path.join(W, k), 'rb').read())
    new = {k: v for k, v in new.items() if have(k) != v}; gone = [k for k in gone if have(k)]  # копия, которую GitHub забрал у робота, пересборки не требует
    for k, v in new.items():
        d = http(f'{RAW}/{REPO}/{REF}/{urllib.parse.quote(k)}')
        if sha(d) != v: raise RuntimeError('GitHub отдал не ту версию ' + k)  # кеш GitHub до 5 минут: повторим в следующий раз
        p = os.path.join(W, k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(d)
    for k in gone: os.remove(os.path.join(W, k))
    for f in ('price_dk.json', 'price_rs.json'):  # ночные цены поставщиков (tools/yc_prices)
        try: open(os.path.join(W, f), 'wb').write(s3('GET', SRC, f, tok))
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
        else:
            rep = json.loads(s3('GET', SRC, f.replace('.json', '_report.json'), tok))
            if rep.get('error'): st['prices'] = st.get('prices', '') + f"{f}: {rep['error']}. "
    for f in ('dekomo.json.gz', 'rs.json.gz'):  # список артикулов для ночной программы
        if f in new: s3('PUT', SRC, f, tok, open(os.path.join(W, f), 'rb').read())
    print('с GitHub:', list(new)[:20], 'удалено:', gone[:20]); ch = bool(new or gone) or mode == 'build'  # build — пересобрать без изменений
    if mode == 'stock':
        c, out = run(['tools/ww_stock.py'])
        g = lambda t: next((l[len(t) + 1:] for l in out.splitlines() if l.startswith(t)), '').strip().removeprefix('-') if not any(l == t + ' -' for l in out.splitlines()) else ''
        st['big'] = g('изменились больше чем вдвое, применены:'); st['held'] = g('НЕ применены, проверить:')
        m = re.search(r'^changed=(\d+)$', out, re.M); st['changed'] = int(m[1]) if m else 0
        if c: st['error'] = 'W&W: ' + (re.search('СТОП: (.*)', out) or [0, out[-300:]])[1]
        ch = ch or st['changed'] > 0 or os.path.exists(os.path.join(W, 'price_rs.json')) or os.path.exists(os.path.join(W, 'price_dk.json'))
    if ch:
        c, out = run(['tools/build_pages.py', 'https://alipo.ru'], {'YC_TOKEN': tok, 'PAGES_OUT': 'alipo.ru'})  # страницы сразу в хранилище: на диск функции не помещаются
        if c: raise RuntimeError('сборка: ' + out[-400:])
        c, out = run(['tools/yc_deploy.py', '--delete'], {'YC_TOKEN': tok, 'PAGES_OUT': 'alipo.ru'})
        if c: raise RuntimeError('выкладка: ' + out[-400:])
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for a, _, fs in os.walk(W):
                for f in fs:
                    if f in ('cat.json', 'yml.xml', 'google.xml', 'search.db', 'search.db.gz'): continue  # собираются заново каждый раз
                    p = os.path.join(a, f); z.write(p, os.path.relpath(p, W))
        s3('PUT', SRC, 'state.zip', tok, b.getvalue())
        s3('PUT', 'alipo.ru', 'robot/ww.json', tok, open(os.path.join(W, 'ww.json'), 'rb').read(), Content_Type='application/json; charset=utf-8', Cache_Control='no-cache')
    if not err and now != seen: s3('PUT', SRC, 'seen.json', tok, json.dumps(now).encode())
    st['ok'] = not st['error']; return st
def handler(event, context):
    tok = context.token['access_token']; mode = 'sync'
    try: mode = event['messages'][0]['details'].get('payload') or 'sync'
    except (KeyError, IndexError, TypeError): mode = event.get('mode', 'sync') if isinstance(event, dict) else 'sync'
    try: st = main(mode, tok)
    except Exception as e: st = {'mode': mode, 'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'ok': False, 'held': '', 'big': '', 'error': repr(e)[:500]}; print('ОШИБКА', repr(e))
    if mode == 'stock' or st['ok'] or st['error']:
        s3('PUT', 'alipo.ru', f'robot/{mode}.json', tok, json.dumps(st, ensure_ascii=False).encode(), Content_Type='application/json; charset=utf-8', Cache_Control='no-cache')
    print(json.dumps(st, ensure_ascii=False)); return {'statusCode': 200, 'body': json.dumps(st, ensure_ascii=False)}

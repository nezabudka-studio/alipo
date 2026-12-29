# Запускает GitHub (.github/workflows/ww-stock.yml): забирает у робота в Яндексе свежий ww.json и проверяет его отчёты.
#   python tools/yc_robot/mirror.py pull    — ww.json в копию сайта, changed=0/1
#   python tools/yc_robot/mirror.py check   — ошибка (письмо владельцу), если робот не отработал или есть цены на проверку
import calendar, json, os, sys, time, urllib.request
B = 'https://storage.yandexcloud.net/alipo.ru/robot/'; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def get(f):
    for i in range(4):
        try: return urllib.request.urlopen(B + f, timeout=60).read()
        except OSError:
            if i == 3: raise
            time.sleep(15)
if sys.argv[1] == 'pull':
    d = get('ww.json'); assert len(json.loads(d)) > 1500
    p = os.path.join(ROOT, 'ww.json'); ch = int(open(p, 'rb').read() != d); open(p, 'wb').write(d); print(f'changed={ch}')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write(f'changed={ch}\n')
else:
    bad = []; s = json.loads(get('stock.json')); print(s)
    if time.time() - calendar.timegm(time.strptime(s['time'], '%Y-%m-%dT%H:%M:%SZ')) > 20 * 3600: bad.append('Робот в Яндексе сегодня не запускался, последний раз: ' + s['time'])
    if s['error']: bad.append('Робот: ' + s['error'])
    if s['big']: bad.append('Цена изменилась больше чем вдвое, новая цена уже на сайте: ' + s['big'])
    if s.get('prices'): bad.append('Ночные цены поставщиков не обновились, на сайте прошлые: ' + s['prices'])
    if s['held']: bad.append('Цена изменилась в 5 раз или больше, на сайте оставлена прежняя: ' + s['held'])
    try: y = json.loads(get('sync.json')); print(y)
    except OSError: y = {'error': ''}
    if y['error']: bad.append('Статьи и правки с GitHub не выложены: ' + y['error'])
    for b in bad: print('::error::' + b)
    sys.exit(bool(bad))

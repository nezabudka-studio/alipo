# Ежедневные остатки Wonzon & Woghand -> поле q в ww.json. Запускает .github/workflows/ww-stock.yml, вручную:
#   python tools/ww_stock.py [файл.csv]     (без файла качает с сайта поставщика)
#   затем python tools/build_pages.py https://alipo.ru
# Код выхода 0 — всё хорошо (строка changed=N), 1 — файл подозрительный, остатки не тронуты.
# Цены НЕ меняет, только сообщает о расхождении с РРЦ. Товара нет в файле = «Под заказ» (q=0), так же делает build_ww.py.
import csv, json, os, sys, time, urllib.request, email.utils
URL = 'https://wonzonwoghand.ru/upload/ww.csv'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def stop(m): print('СТОП:', m); sys.exit(1)

if len(sys.argv) > 1: raw = open(sys.argv[1], 'rb').read()
else:
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0 (alipo.ru stock sync)'}), timeout=60) as r:
                raw = r.read(); lm = r.headers.get('Last-Modified')
            break
        except Exception as e:
            print('попытка', i + 1, e)
            if i == 3: stop('файл остатков не скачался')
            time.sleep(30)
    if lm:
        age = (time.time() - email.utils.parsedate_to_datetime(lm).timestamp()) / 86400; print(f'файл обновлён {lm}, {age:.1f} дн. назад')
        if age > 4: stop('поставщик не обновлял файл больше 4 дней')
R = list(csv.reader(raw.decode('utf-8-sig').splitlines(), delimiter=';'))
if len(R) < 1000 or len(R[0]) != 5 or 'Артикул' not in R[0][1] or 'оличество' not in R[0][3]: stop(f'неожиданный формат: строк {len(R)}, заголовок {R[0] if R else None}')
S = {r[1].strip(): (max(0, int(float(r[3] or 0))), float(r[4] or 0)) for r in R[1:] if len(r) == 5}
f = os.path.join(ROOT, 'ww.json'); W = json.load(open(f, encoding='utf-8'))
was = sum((p.get('q') or 0) > 0 for p in W); now = sum(S.get(p['sku'], (0,))[0] > 0 for p in W)
if now < was * 0.7: stop(f'в наличии было {was}, стало бы {now}: похоже на неполный файл')
ch = 0
for p in W:
    q = S.get(p['sku'], (0,))[0]
    if p.get('q') != q: p['q'] = q; ch += 1
if ch: open(f, 'w', encoding='utf-8', newline='\n').write(json.dumps(W, ensure_ascii=False, separators=(',', ':')))
A = {p['sku']: p for p in W}
print('нет на сайте:', ', '.join(k for k in S if k not in A) or '-')
print('цена не совпадает с РРЦ:', ', '.join(f"{k} {p.get('old') or p['price']} -> {S[k][1]:.0f}" for k, p in A.items() if k in S and S[k][1] and abs(S[k][1] - (p.get('old') or p['price'])) >= 1) or '-')
print(f'в наличии {was} -> {now} из {len(W)}'); print(f'changed={ch}')
if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write(f'changed={ch}\n')

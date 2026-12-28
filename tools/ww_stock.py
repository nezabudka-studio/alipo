# Ежедневные остатки и цены (РРЦ) Wonzon & Woghand -> поля q, price, old в ww.json. Запускает .github/workflows/ww-stock.yml, вручную:
#   python tools/ww_stock.py [файл.csv]     (без файла качает с сайта поставщика)
#   затем python tools/build_pages.py https://alipo.ru
# Код выхода 0 — всё хорошо (строка changed=N), 1 — файл подозрительный, остатки не тронуты.
# Цена = РРЦ из файла (решение владельца 25.12.2026). У товара со скидкой (old) меняется старая цена, а размер скидки сохраняется.
# Цена изменилась больше чем вдвое — применяется, но попадает в big; в 5 раз и больше (лишняя или потерянная цифра) — не применяется, попадает в held.
# Если есть big или held, последний шаг workflow завершается ошибкой, чтобы GitHub прислал письмо. Остальное к этому моменту уже опубликовано.
# Товара нет в файле = «Под заказ» (q=0), так же делает build_ww.py.
import csv, json, os, sys, time, urllib.request, email.utils
URL = os.environ.get('WW_URL', 'https://wonzonwoghand.ru/upload/ww.csv')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def stop(m): print('СТОП:', m); sys.exit(1)

FILES = [a for a in sys.argv[1:] if not a.startswith('--')]
if FILES: raw = open(FILES[0], 'rb').read()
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
ch = 0; pc = []; held = []; big = []; kf = []
for p in W:
    q = S.get(p['sku'], (0,))[0]
    if p.get('q') != q: p['q'] = q; ch += 1
    rrp = round(S.get(p['sku'], (0, 0))[1]); base = p.get('old') or p['price']
    if rrp <= 0 or rrp == base: continue  # нет в файле — цена прежняя
    k = rrp / base; note = f"{p['sku']} {base} -> {rrp}"
    if k >= 5 or k <= 0.2: held.append(note); continue
    if k > 2 or k < 0.5: big.append(note)
    was_p = p['price']; kf.append(abs(rrp / base - 1))
    if p.get('old'): p['price'] = round(rrp * p['price'] / p['old']); p['old'] = rrp
    else: p['price'] = rrp
    pc.append(f"{p['sku']} {was_p} -> {p['price']}")
if len(pc) > len(W) * 0.5 and sorted(kf)[len(kf)//2] > 0.3 and '--mass' not in sys.argv: stop(f'цены изменились больше чем на 30% сразу у {len(pc)} товаров: проверьте файл и запустите с --mass')
ch += len(pc)
if ch: open(f, 'w', encoding='utf-8', newline='\n').write(json.dumps(W, ensure_ascii=False, separators=(',', ':')))
A = {p['sku']: p for p in W}
print('нет на сайте:', ', '.join(k for k in S if k not in A) or '-')
print('цены изменены:', len(pc), '; '.join(pc) or '-')
print('изменились больше чем вдвое, применены:', '; '.join(big) or '-')
print('НЕ применены, проверить:', '; '.join(held) or '-')
print(f'в наличии {was} -> {now} из {len(W)}'); print(f'changed={ch}')
if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write(f'changed={ch}\nheld={"; ".join(held)}\nbig={"; ".join(big)}\n')

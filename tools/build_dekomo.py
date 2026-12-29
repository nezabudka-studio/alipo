# Dekomo: светильники. Файл из кабинета (https://www.dekomo.ru/terms/skachat-kontent/, CSV) -> dekomo.json.gz
# python tools/build_dekomo.py <файл.csv> [ещё.csv …]
# Цена = МРЦ (решение владельца 28.12.2026: продаём по МРЦ, ниже нельзя). «Закупочная цена» нигде не выводится.
# Остатки пока не обновляются каждый день, поэтому все товары «Под заказ» (q=0). Фото: tools/dek_media.py -> img/<АРТИКУЛ>/, tools/dek_media.json
import collections, csv, gzip, json, os, re, sys
csv.field_size_limit(10**9)
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T); sys.path.insert(0, T); from dek_cats import classify
LIGHT = ('Люстры', 'Подвесные светильники', 'Потолочные светильники и споты', 'Бра и подсветка', 'Торшеры и настольные лампы')
ONLY = {a[8:] for a in sys.argv if a.startswith('--brand=')}; SKIPB = {'Lussole'}  # Lussole берём напрямую у поставщика
ELS = (('рамк', 'Рамки'), ('розетк', 'Розетки'), ('выключател', 'Выключатели'), ('диммер', 'Диммеры и терморегуляторы'), ('термо', 'Диммеры и терморегуляторы'))
STYLE = {'классический': 'Классика', 'модерн': 'Модерн', 'флористика': 'Флористика', 'техно': 'Техно', 'лофт': 'Лофт', 'хай-тек': 'Хай-тек'}
yo = lambda s: re.sub(r'\bчерн', 'чёрн', s).replace('зелен', 'зелён').replace('желт', 'жёлт')
def cm(v):
    try: x = float(v) / 10
    except ValueError: return None
    return None if x <= 0 else (f'{x:g}').replace('.', ',')
P, SRC, skip, seen = [], {}, collections.Counter(), set()
BUSY = {p['sku'] for x in ('ww', 'heat', 'measure', 'idn', 'me', 'hlt', 'energy', 'lussole') if os.path.exists(os.path.join(R, x + '.json')) for p in json.load(open(os.path.join(R, x + '.json'), encoding='utf-8'))}
for f in [a for a in sys.argv[1:] if not a.startswith('--')]:
    for r in csv.DictReader(open(f, encoding='utf-8-sig'), delimiter=';'):
        r = {k: re.sub(r'\s+', ' ', v or '').strip() for k, v in r.items() if k}
        kind = r['Наименование на Яндексе']; price = float(r['МРЦ/РРЦ'] or 0)
        if r.get('Активность') != 'true': skip['снят с продажи'] += 1; continue
        if r['Бренд'] in SKIPB: skip['бренд напрямую'] += 1; continue
        if ONLY and r['Бренд'] not in ONLY: continue
        if r['Артикул'] in seen: skip['повтор'] += 1; continue
        seen.add(r['Артикул'])
        if price <= 0: skip['нет цены'] += 1; continue
        cat, sub = classify(kind, r['Запись типов'], r['Место размещения']); sub = sub[0].upper() + sub[1:]
        sub = re.sub(r'\b([TX])-образ', lambda m: {'T': 'Т', 'X': 'Х'}[m[1]] + '-образ', sub)  # латинские T и X в названиях подразделов
        if cat == 'Розетки и выключатели': sub = next((b for a, b in ELS if kind.lower().startswith(a)), 'Накладки и механизмы')
        br, art, ser = r['Бренд'], r['Артикул поставщика'], r['Серия']
        if not ser or ser.lower() in art.lower() or re.search(r'\d', ser): ser = ''
        col = yo(r['Цвет арматуры'].lower())
        name = f'{kind} {br} ' + (ser + ' ' if ser else '') + art + (f', {col}' if col else '')
        if cat not in LIGHT:  # название поставщика + бренд, если его там нет
            name = r['Наименование']; bw = br.split(' (')[0]
            if bw.lower() not in name.lower(): name = f'{name} {bw}'
            col = yo((r['Цвет арматуры'] or r.get('Цвет корпуса') or r.get('Цвет обивки') or r.get('Цвет') or '').lower())
            name = re.sub(r'\b(\S+)( \1\b)+', r'\1', name)
            if col and len(col) < 25 and col not in name.lower().replace('ё', 'е') and col not in name.lower(): name += f', {col}'
        d = {'sku': ('DK-' if r['Артикул'] in BUSY else '') + r['Артикул'], 'name': name, 'cat': cat, 'sub': sub, 'price': int(price) if price == int(price) else round(price, 2), 'unit': 'шт', 'br': br, 'art': art, 'dk': 1, 'q': 0}
        if ser: d['col'] = ser
        m = r['Материал арматуры'] or r.get('Материал корпуса') or r.get('Материал')
        if m: d['mat'] = m.capitalize()
        if col: d['color'] = col[0].upper() + col[1:]
        if r['Гарантия, месяцы'].isdigit(): n = int(r['Гарантия, месяцы']); d['war'] = f'{n} месяц' + ('' if n % 10 == 1 and n != 11 else 'а' if n % 10 in (2, 3, 4) and n not in (12, 13, 14) else 'ев')
        ean = r['Штрих-код']
        if re.fullmatch(r'\d{13}', ean) and not ean.startswith('2'): d['bc'] = ean  # коды на 2 — внутренние, не GTIN
        led = 'светодиодн' in r['Лампы в комплекте'] and not r['Тип цоколя лампы']
        base = 'LED' if led else r['Тип цоколя лампы']; n = r['Общее кол-во ламп']; w1 = r['Максимальная мощность лампы, Вт']; w1 = '' if w1 == '0' else w1; w = r['Общая мощность, Вт']; w = '' if w == '0' else w
        none = r['Лампы в комплекте'] == 'отсутствуют'
        lo, hi = cm(r['Высота (мин), мм']), cm(r['Высота, мм']); ht = lo or hi
        if lo and hi and float(hi.replace(',', '.')) > float(lo.replace(',', '.')): ht = f'{lo}–{hi}'
        dia, ln, wd, dp, cut = (cm(r.get(k) or '') for k in ('Диаметр, мм', 'Длина, мм', 'Ширина, мм', 'Выступ, мм', 'Размер врезного отверстия, мм'))
        s = []
        if led: s.append('Встроенные светодиоды' + (f', {w} Вт' if w else '') + '.')
        elif base: s.append('Цоколь: ' + (f'{n} × ' if n.isdigit() and int(n) > 1 else '') + base + (f', до {w1} Вт' if w1 else '') + ('. Лампы в комплект не входят.' if none else '.'))
        dim = [f'{a} {v} см' for a, v in (('диаметр', dia), ('длина', ln), ('ширина', wd), ('высота', ht), ('отступ от стены', dp if cat in LIGHT else None)) if v]
        if dim: s.append('Размеры: ' + ', '.join(dim) + '.')
        st = STYLE.get(r['Стиль'].lower(), r['Стиль'].capitalize())
        if st: s.append(f'Стиль: {st.lower()}.')
        if s: d['desc'] = ' '.join(s)
        pk = [cm(x) for x in r['Размер упаковки, мм'].split('x')]
        rows = [('Глубина, см', cm(r.get('Глубина, мм') or '') if cat not in LIGHT else ''), ('Спальное место, см', '×'.join(x for x in (cm(r.get('Длина спального места, мм') or ''), cm(r.get('Ширина спального места, мм') or '')) if x)), ('Обивка', ', '.join(x for x in (r.get('Материал обивки'), yo(r.get('Цвет обивки') or '')) if x)), ('Наполнитель', r.get('Наполнитель')), ('Механизм', r.get('Механизм трансформации')), ('Столешница', ', '.join(x for x in (r.get('Материал столешницы'), yo(r.get('Цвет столешницы') or '')) if x)), ('Фасад', ', '.join(x for x in (r.get('Материал фасада'), yo(r.get('Цвет фасада') or '')) if x)), ('Упругость', r.get('Упругость')), ('Максимальная нагрузка, кг', r.get('Максимальная нагрузка, кг')), ('В комплекте', r.get('Компоненты набора')), ('Цветовая температура, К', r.get('Цветовая температура, K')), ('Световой поток, лм', r.get('Световой поток, лм')),
         ('Цоколь', base), ('Количество ламп', n if n != '0' else ''), ('Мощность лампы, Вт', w1), ('Суммарная мощность, Вт', w), ('Лампы в комплекте', 'без ламп' if none and base else 'встроенный LED' if led else r['Лампы в комплекте']),
         ('Высота, см', ht), ('Диаметр, см', dia), ('Длина, см', ln), ('Ширина, см', wd), ('Отступ от стены, см', dp if cat in LIGHT else ''), ('Врезное отверстие, см', cut),
         ('Материал плафона', r['Материал плафонов и подвесок']), ('Цвет плафона', yo(r['Цвет плафонов и подвесок'])), ('Количество плафонов', r['Количество плафонов'] if r['Количество плафонов'] != '0' else ''), ('Форма плафона', r['Форма плафонов']),
         ('Диммер', r['Возможность подключения диммера']), ('Управление', r['Наличие выключателя, диммера или пульта ДУ']), ('Крепление', r['Способ крепления к поверхности'] if r['Способ крепления к поверхности'] != 'без крепления' else ''),
         ('Защита', 'IP' + r['Степень пылевлагозащиты, IP'] if r['Степень пылевлагозащиты, IP'] not in ('', '0') else ''), ('Стиль', st), ('Помещение', r['Помещение'].replace(',', ', ').lower()), ('Особенности', r['Дополнительные параметры']),
         ('Вес нетто, кг', r['Масса нетто, кг'].replace('.', ',')), ('Размер упаковки, см', '×'.join(pk) if len(pk) == 3 and all(pk) else '')]
        d['sp'] = [[k, v] for k, v in rows if v and v != '0']; P.append(d)
        ph = [r['photo_big'], r['Большое дополнительное фото'], r['Большое дополнительное фото 2'], r['Большое фото в интерьере'], r['Большое дополнительное фото 3']]
        SRC[d['sku']] = [u.replace('https://www.dekomo.ru/', '') for u in ph if u][:4]
assert all(re.fullmatch(r'[\w.()+ ,=-]+', p['sku']) for p in P), [p['sku'] for p in P if not re.fullmatch(r'[\w.()+ ,=-]+', p['sku'])][:5]
cs = collections.Counter((p['cat'], p['sub']) for p in P)  # подразделы меньше 8 товаров собираем в «Другое»
for p in P:
    if cs[p['cat'], p['sub']] < 8 and p['cat'] not in LIGHT: p['sub'] = 'Другое'
mp = os.path.join(T, 'dek_media.json')
if os.path.exists(mp):
    N = json.load(open(mp))
    for d in P:
        if N.get(d['sku']): d['ph'] = N[d['sku']]
    P = [d for d in P if d.get('ph')]
open(os.path.join(R, 'dekomo.json.gz'), 'wb').write(gzip.compress(json.dumps(P, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
print(len(P), collections.Counter(p['cat'] for p in P), 'подразделов', len({(p['cat'], p['sub']) for p in P}), 'пропущены', dict(skip), 'с фото', sum('ph' in p for p in P), 'снимков', sum(map(len, SRC.values())))

# Dekomo: светильники. Файл из кабинета (https://www.dekomo.ru/terms/skachat-kontent/, CSV) -> dekomo.json + tools/dek_src.json (фото)
# python tools/build_dekomo.py <файл.csv> [ещё.csv …]
# Цена = МРЦ (решение владельца 28.12.2026: продаём по МРЦ, ниже нельзя). «Закупочная цена» нигде не выводится.
# Остатки пока не обновляются каждый день, поэтому все товары «Под заказ» (q=0). Фото: tools/dek_media.py -> img/<АРТИКУЛ>/, tools/dek_media.json
import collections, csv, json, os, re, sys
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T)
L, S, C, B, F = 'Люстры', 'Подвесные светильники', 'Потолочные светильники и споты', 'Бра и подсветка', 'Торшеры и настольные лампы'
KIND = {'Подвесная люстра': (L, 'Люстры подвесные'), 'Потолочная люстра': (L, 'Люстры потолочные'), 'Люстра на штанге': (L, 'Люстры потолочные'),
 'Подвесной светильник': (S, S), 'Накладной светильник': (C, 'Потолочные светильники'), 'Потолочный светильник': (C, 'Потолочные светильники'), 'Светильник на штанге': (C, 'Потолочные светильники'),
 'Встраиваемый светильник': (C, 'Встраиваемые светильники'), 'Бра': (B, 'Бра'), 'Подсветка для картины': (B, 'Подсветка для картин'),
 'Настольная лампа декоративная': (F, 'Настольные лампы'), 'Настольная лампа': (F, 'Настольные лампы'), 'Торшер': (F, 'Торшеры')}
STYLE = {'классический': 'Классика', 'модерн': 'Модерн', 'флористика': 'Флористика', 'техно': 'Техно', 'лофт': 'Лофт', 'хай-тек': 'Хай-тек'}
yo = lambda s: re.sub(r'\bчерн', 'чёрн', s).replace('зелен', 'зелён').replace('желт', 'жёлт')
def cm(v):
    try: x = float(v) / 10
    except ValueError: return None
    return None if x <= 0 else (f'{x:g}').replace('.', ',')
P, SRC, skip = [], {}, collections.Counter()
for f in sys.argv[1:]:
    for r in csv.DictReader(open(f, encoding='utf-8-sig'), delimiter=';'):
        r = {k: re.sub(r'\s+', ' ', v or '').strip() for k, v in r.items() if k}
        kind = r['Наименование на Яндексе']; price = float(r['МРЦ/РРЦ'] or 0)
        if r.get('Активность') != 'true': skip['снят с продажи'] += 1; continue
        if kind not in KIND: skip['вид: ' + kind] += 1; continue
        if price <= 0: skip['нет цены'] += 1; continue
        cat, sub = KIND[kind]
        if kind == 'Накладной светильник' and r['Место размещения'] == 'Стена': cat, sub = B, 'Бра'
        br, art, ser = r['Бренд'], r['Артикул поставщика'], r['Серия']
        if not ser or ser.lower() in art.lower() or re.search(r'\d', ser): ser = ''
        col = yo(r['Цвет арматуры'].lower())
        name = f'{kind} {br} ' + (ser + ' ' if ser else '') + art + (f', {col}' if col else '')
        d = {'sku': r['Артикул'], 'name': name, 'cat': cat, 'sub': sub, 'price': int(price) if price == int(price) else round(price, 2), 'unit': 'шт', 'br': br, 'art': art, 'q': 0}
        if ser: d['col'] = ser
        if r['Материал арматуры']: d['mat'] = r['Материал арматуры'].capitalize()
        if col: d['color'] = col[0].upper() + col[1:]
        if r['Гарантия, месяцы'].isdigit(): n = int(r['Гарантия, месяцы']); d['war'] = f'{n} месяц' + ('' if n % 10 == 1 and n != 11 else 'а' if n % 10 in (2, 3, 4) and n not in (12, 13, 14) else 'ев')
        ean = r['Штрих-код']
        if re.fullmatch(r'\d{13}', ean) and not ean.startswith('2'): d['bc'] = ean  # коды на 2 — внутренние, не GTIN
        led = 'светодиодн' in r['Лампы в комплекте'] and not r['Тип цоколя лампы']
        base = 'LED' if led else r['Тип цоколя лампы']; n = r['Общее кол-во ламп']; w1 = r['Максимальная мощность лампы, Вт']; w1 = '' if w1 == '0' else w1; w = r['Общая мощность, Вт']; w = '' if w == '0' else w
        none = r['Лампы в комплекте'] == 'отсутствуют'
        lo, hi = cm(r['Высота (мин), мм']), cm(r['Высота, мм']); ht = lo or hi
        if lo and hi and float(hi.replace(',', '.')) > float(lo.replace(',', '.')): ht = f'{lo}–{hi}'
        dia, ln, wd, dp, cut = (cm(r[k]) for k in ('Диаметр, мм', 'Длина, мм', 'Ширина, мм', 'Выступ, мм', 'Размер врезного отверстия, мм'))
        s = []
        if led: s.append('Встроенные светодиоды' + (f', {w} Вт' if w else '') + '.')
        elif base: s.append('Цоколь: ' + (f'{n} × ' if n.isdigit() and int(n) > 1 else '') + base + (f', до {w1} Вт' if w1 else '') + ('. Лампы в комплект не входят.' if none else '.'))
        dim = [f'{a} {v} см' for a, v in (('диаметр', dia), ('длина', ln), ('ширина', wd), ('высота', ht), ('отступ от стены', dp)) if v]
        if dim: s.append('Размеры: ' + ', '.join(dim) + '.')
        st = STYLE.get(r['Стиль'].lower(), r['Стиль'].capitalize())
        if st: s.append(f'Стиль: {st.lower()}.')
        if s: d['desc'] = ' '.join(s)
        pk = [cm(x) for x in r['Размер упаковки, мм'].split('x')]
        rows = [('Цоколь', base), ('Количество ламп', n if n != '0' else ''), ('Мощность лампы, Вт', w1), ('Суммарная мощность, Вт', w), ('Лампы в комплекте', 'без ламп' if none else 'встроенный LED' if led else r['Лампы в комплекте']),
         ('Высота, см', ht), ('Диаметр, см', dia), ('Длина, см', ln), ('Ширина, см', wd), ('Отступ от стены, см', dp), ('Врезное отверстие, см', cut),
         ('Материал плафона', r['Материал плафонов и подвесок']), ('Цвет плафона', yo(r['Цвет плафонов и подвесок'])), ('Количество плафонов', r['Количество плафонов'] if r['Количество плафонов'] != '0' else ''), ('Форма плафона', r['Форма плафонов']),
         ('Диммер', r['Возможность подключения диммера']), ('Управление', r['Наличие выключателя, диммера или пульта ДУ']), ('Крепление', r['Способ крепления к поверхности'] if r['Способ крепления к поверхности'] != 'без крепления' else ''),
         ('Защита', 'IP' + r['Степень пылевлагозащиты, IP'] if r['Степень пылевлагозащиты, IP'] not in ('', '0') else ''), ('Стиль', st), ('Помещение', r['Помещение'].replace(',', ', ').lower()), ('Особенности', r['Дополнительные параметры']),
         ('Вес нетто, кг', r['Масса нетто, кг'].replace('.', ',')), ('Размер упаковки, см', '×'.join(pk) if len(pk) == 3 and all(pk) else '')]
        d['sp'] = [[k, v] for k, v in rows if v]; P.append(d)
        ph = [r['photo_big'], r['Большое дополнительное фото'], r['Большое дополнительное фото 2'], r['Большое фото в интерьере'], r['Большое дополнительное фото 3']]
        SRC[d['sku']] = [u.replace('https://www.dekomo.ru/', '') for u in ph if u][:4]
assert len({p['sku'] for p in P}) == len(P) and all(re.fullmatch(r'[\w.()+ -]+', p['sku']) for p in P), [p['sku'] for p in P if not re.fullmatch(r'[\w.()+ -]+', p['sku'])]
mp = os.path.join(T, 'dek_media.json')
if os.path.exists(mp):
    N = json.load(open(mp))
    for d in P:
        if N.get(d['sku']): d['ph'] = N[d['sku']]
    P = [d for d in P if d.get('ph')]
json.dump(P, open(os.path.join(R, 'dekomo.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(SRC, open(os.path.join(T, 'dek_src.json'), 'w'), indent=0)
print(len(P), collections.Counter((p['cat'], p['sub']) for p in P), 'пропущены', dict(skip), 'с фото', sum('ph' in p for p in P), 'снимков', sum(map(len, SRC.values())))

# Lussole: светильники. Фид поставщика info_lussoleru_yandex.xml (YML) -> lussole.json + tools/lus_src.json (ссылки на фото)
# python tools/build_lussole.py <фид.xml> lussole.json
# Цена = price (розница поставщика), old = oldprice, если она выше. Остаток = stock. Фото: tools/lus_media.py -> img/<SKU>/, tools/lus_media.json
import sys, os, re, json, collections
import xml.etree.ElementTree as ET
src, out = sys.argv[1:3]
T = os.path.dirname(os.path.abspath(__file__))
O = ET.parse(src).getroot().find('shop/offers').findall('offer')
L, S, C, B, F, M = 'Люстры', 'Подвесные светильники', 'Потолочные светильники и споты', 'Бра и подсветка', 'Торшеры и настольные лампы', 'Лампы'
KIND = {'Подвесной светильник': (S, S, 'Подвесной светильник'), 'Линейно-подвесной светильник': (S, 'Линейные подвесные светильники', 'Линейный подвесной светильник'),
 'Люстра подвесная': (L, 'Люстры подвесные', 'Люстра подвесная'), 'Люстра потолочная': (L, 'Люстры потолочные', 'Люстра потолочная'), 'Люстра мультиплекс': (L, 'Люстры мультиплекс', 'Люстра мультиплекс'),
 'Бра настенное': (B, 'Бра', 'Бра'), 'Подсветка для картин': (B, 'Подсветка для картин', 'Подсветка для картин'),
 'Торшер': (F, 'Торшеры', 'Торшер'), 'Настольная лампа': (F, 'Настольные лампы', 'Настольная лампа'),
 'Потолочный светильник': (C, 'Потолочные светильники', 'Потолочный светильник'), 'Спотовый светильник': (C, 'Споты', 'Спот'), 'Линейный спотовый светильник': (C, 'Споты', 'Линейный спот'),
 'Трековый светильник': (C, 'Трековые светильники и аксессуары', 'Трековый светильник'), 'Аксессуары': (C, 'Трековые светильники и аксессуары', ''),
 'Лампа накаливания': (M, 'Лампы накаливания', 'Лампа накаливания'), 'Лампа светодиодная': (M, 'Лампы светодиодные', 'Лампа светодиодная')}
FIX = {'черый': 'черный', 'никель матовый': 'матовый никель', 'LOFT': 'Лофт', 'ХайТек': 'Хай-тек', 'встроенный cветодиод (LED)': 'встроенный LED', 'Лампа в комплекте': 'есть', 'LED': 'LED'}
ODD = {'LB-10 мини-лампа светодиодная Е14': ('LB-10', 'Мини-лампа светодиодная Lussole LB-10, E14'), '10340 1м Шинопровод черный': ('10340', 'Шинопровод Lussole 10340, 1 м, чёрный'),
 '10341 2м Шинопровод черный': ('10341', 'Шинопровод Lussole 10341, 2 м, чёрный'), '10325 угловой коннектор черный': ('10325', 'Коннектор угловой Lussole 10325, чёрный'), '10324 прямой коннектор черный': ('10324', 'Коннектор прямой Lussole 10324, чёрный')}
yo = lambda s: re.sub(r'\bчерн', 'чёрн', s).replace('зелен', 'зелён').replace('желт', 'жёлт').replace('Черн', 'Чёрн')
num = lambda s: s.replace('.', ',')
P, SRC = [], {}
for o in O:
    a = {}
    for p in o.findall('param'):
        v = re.sub(r'\s+', ' ', (p.text or '')).strip()
        if v and v.lower() not in ('#n/a', 'n/a', 'не применимо', 'без плафона'): a[p.get('name').strip()] = FIX.get(v, v)
    code = re.sub(r'\s+', ' ', o.findtext('vendorCode')).strip()
    cat, sub, kind = KIND[a['Категория']]
    sku, name = ODD.get(code, (code, None))
    base = a.get('Цоколь', '').replace('Е', 'E').replace('Светодиод (LED)', 'LED').replace(' + ', '+')
    n, w1, w = a.get('Количество ламп'), a.get('Макс. мощность лампы'), a.get('Суммарная мощность')
    ser = a.get('Серия'); ser = ser if ser and ser.lower() not in ('lussole',) else None
    col = yo(a.get('Преобладающий цвет основания', '').lower())
    if not name:
        if cat == M: name = f'{kind} Lussole {sku}' + (f', {base}' if base else '') + (f', {num(w1 or w)} Вт' if w1 or w else '')
        else: name = f'{kind} Lussole ' + (f'{ser} ' if ser else '') + sku + (f', {col}' if col else '')
    price = float(o.findtext('price')); old = float(o.findtext('oldprice') or 0)
    price = int(price) if price == int(price) else round(price, 2)
    d = {'sku': sku, 'name': name, 'cat': cat, 'sub': sub, 'price': price, 'unit': 'шт', 'br': 'Lussole', 'q': max(0, int(float(o.findtext('stock') or 0)))}
    if old > price: d['old'] = int(old) if old == int(old) else round(old, 2)
    if ser and cat != M: d['col'] = ser
    if a.get('Материал основания'): d['mat'] = a['Материал основания'].capitalize()
    if col: d['color'] = col[0].upper() + col[1:]
    bc = re.sub(r'\D', '', o.findtext('barcode') or '')
    if len(bc) == 13: d['bc'] = bc
    lo, hi, wd, dg, fw = (a.get(k) for k in ('Высота min', 'Высота max', 'Ширина', 'Диагональ', 'Размер от стены'))
    ht = None if not (lo or hi) else num(lo or hi) if (not lo or not hi or lo == hi) else f'{num(lo)}–{num(hi)}'
    ct = re.sub(r'(\d{4})K?', r'\1', a.get('Цветовая температура', '')).replace('-', '–')
    ip = a.get('Класс влагозащиты'); inc = a.get('Лампа в комплекте', '')
    s = []
    if cat != M:
        if base == 'LED': s.append('Встроенные светодиоды' + (f', {num(w)} Вт' if w else '') + (f', {ct} К' if ct else '') + '.')
        elif base:
            q = (f'{n} × ' if n and n.isdigit() and int(n) > 1 else '') + base
            s.append(f'Цоколь: {q}' + (f', до {num(w1)} Вт' if w1 and re.fullmatch(r'[\d.,]+', w1) else '') + ('. Лампы в комплект не входят.' if inc == 'без ламп' else '.'))
        dim = [x for x in (f'ширина {num(wd)} см' if wd else '', f'высота {ht} см' if ht else '', f'отступ от стены {num(fw)} см' if fw else '') if x]
        if dim: s.append('Размеры: ' + ', '.join(dim) + '.')
        if a.get('Стилистика'): s.append(f"Стиль: {a['Стилистика'].lower()}.")
    if s: d['desc'] = ' '.join(s)
    rows = [('Цоколь', base), ('Количество ламп', n), ('Мощность лампы, Вт', w1), ('Суммарная мощность, Вт', w), ('Лампы в комплекте', inc), ('Световой поток, лм', a.get('Общий световой поток') or a.get('Световой поток лампы (люмен)')),
     ('Цветовая температура, К', ct), ('Высота, см', ht), ('Ширина, см', wd), ('Диагональ, см', dg), ('Отступ от стены, см', fw), ('Материал плафона', a.get('Материал плафона')), ('Цвет плафона', yo(a.get('Цвет стекла', ''))),
     ('Дополнительный цвет', yo(a.get('Дополнительный цвет основания', ''))), ('Подвес на тросе', a.get('На тросе') if a.get('На тросе') in ('да', 'нет') else None), ('Защита', ip), ('Стиль', a.get('Стилистика')), ('Особенности', a.get('Особенность')),
     ('Вес в упаковке, кг', a.get('Вес брутто (kgs)')), ('Размер упаковки, см', (a.get('Размер упаковки LxWxH (cm)') or '').replace('x', '×'))]
    d['sp'] = [[k, num(v) if re.fullmatch(r'[\d.]+', v) else v] for k, v in rows if v]
    SRC[sku] = [x.text.strip() for x in o.findall('picture') if x.text][:2]
    P.append(d)
assert len({p['sku'] for p in P}) == len(P)
mp = os.path.join(T, 'lus_media.json')
if os.path.exists(mp):
    N = json.load(open(mp))
    for d in P:
        if N.get(d['sku']): d['ph'] = N[d['sku']]
json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(SRC, open(os.path.join(T, 'lus_src.json'), 'w'), indent=0)
print(len(P), collections.Counter((p['cat'], p['sub']) for p in P), 'old', sum('old' in p for p in P), 'stock', sum(p['q'] > 0 for p in P), 'ph', sum('ph' in p for p in P), 'pics', sum(map(len, SRC.values())))

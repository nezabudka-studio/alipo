# Русский Свет: список с ценами и остатками (rs_items.json) + карточки (rs_specs.jsonl) + число фото (rs_media.json) -> rs.json.gz
# python tools/build_rs.py <папка с файлами> [dekomo.json]    Цена = «Розничная цена с НДС» (как на rs24.ru). Закупочная цена НИКУДА не выводится: исходные файлы в репозиторий не класть.
import collections, gzip, json, os, re, sys
T = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(T); sys.path.insert(0, T); from rs_cats import classify
D = sys.argv[1]; I = json.load(open(os.path.join(D, 'rs_items.json'), encoding='utf-8')); S = {}
f = os.path.join(D, 'rs_specs.jsonl')
if os.path.exists(f):
    for l in open(f, encoding='utf-8'):
        try: x = json.loads(l); S[x['c']] = x['s']
        except ValueError: pass
M = json.load(open(os.path.join(D, 'rs_media.json'))) if os.path.exists(os.path.join(D, 'rs_media.json')) else {}
key = lambda s: re.sub(r'[^a-zа-я0-9]', '', (s or '').lower().translate(str.maketrans('авсенкмортх', 'abcehkmoptx')))
wb = lambda s: set(re.findall(r'[a-zа-яё0-9]+', (s or '').lower()))
CP = {}  # цены Dekomo: ориентир владельца для одинаковых товаров
for a in sys.argv[2:]:
    import csv; csv.field_size_limit(10**9)
    for r in csv.DictReader(open(a, encoding='utf-8-sig', newline=''), delimiter=';'):
        if r['Активность'] == 'true': CP.setdefault(key(r['Артикул поставщика']), []).append((wb(r['Бренд']), float(r['МРЦ/РРЦ'] or 0), r['Артикул']))
K = collections.defaultdict(list); df = os.path.join(R, 'dekomo.json.gz')
DK = json.loads(gzip.decompress(open(df, 'rb').read())) if os.path.exists(df) else []
for p in DK: K[key(p.get('art'))].append(p)
UP = re.compile(r'уп\.?\s*([\d.,]+)\s*(шт|м)', re.I); P = []; st = collections.Counter()
BAD = ('Высота', 'Ширина', 'Длина', 'Глубина')
for c, x in I.items():
    pr = x.get('price')
    if not pr or not pr.get('Retail_w_VAT'): st['без цены'] += 1; continue
    price, cost = pr['Retail_w_VAT'], pr.get('Personal_w_VAT') or 0; q = int(x.get('q') or 0); name = re.sub(r'\s+', ' ', x['NAME']).strip(); br = (x['BRAND'] or '').strip()
    br = re.sub(r'\s*КПП$', '', br)  # КПП = кабельно-проводниковая продукция
    if price <= cost * 1.001: st['без наценки'] += 1; continue
    same = [p for p in K.get(key(x['VENDOR_CODE']), []) if len(key(x['VENDOR_CODE'])) >= 5 and wb(p['br']) & wb(br)]
    if same:  # тот же товар есть у Dekomo: одна карточка, цена Dekomo; наличие в Москве берём у Русского Света, если закупка ниже цены
        if q > 0 and cost < same[0]['price'] and x['UOM'] == 'Штука': same[0]['q'] = q; st['наличие для Dekomo'] += 1
        st['совпали с Dekomo'] += 1; continue
    dp, ref = next(((v, a) for b, v, a in CP.get(key(x['VENDOR_CODE']), []) if b & wb(br) and v > 0), (0, '')) if x['UOM'] == 'Штука' and len(key(x['VENDOR_CODE'])) >= 5 else (0, '')
    if dp:
        if dp <= cost * 1.001: st['у Dekomo дешевле нашей закупки'] += 1; continue
        price = dp; st['цена как у Dekomo'] += 1
    s = S.get(c) or {}; i = (s.get('INFO') or [{}])[0]; cat, sub = classify(name, br); u = UP.match(x['UOM'] or '')
    unit = f'упак. {u[1]} {u[2]}' if u and u[1] != '1' else 'м' if x['UOM'] == 'Метр' else 'шт'
    d = {'sku': 'RS-' + c, 'name': name, 'cat': cat, 'sub': sub, 'price': int(price) if price == int(price) else price, 'unit': unit, 'br': br, 'art': x['VENDOR_CODE'] or c, 'q': q, 'rs': 1}
    if dp: d['ref'] = ref  # цена берётся с dekomo.ru
    t = re.sub(r'\s+', ' ', i.get('LONG_DESCRIPTION') or '').strip()
    if t: d['desc'] = t[:900].rsplit('. ', 1)[0].rstrip('.') + '.' if len(t) > 900 else t
    if i.get('ORIGIN_COUNTRY'): d['country'] = i['ORIGIN_COUNTRY'].replace(';', ', ')
    if i.get('WARRANTY'): d['war'] = i['WARRANTY']
    sp = [[z['NAME'], f"{z['VALUE']} {z.get('UOM') or ''}".strip()] for z in s.get('SPECS') or [] if z.get('VALUE') not in (None, '', 'Нет') and z.get('NAME')][:28]
    g = (i.get('LOGISTIC_DETAILS') or [{}])[0] or {}
    if g.get('WEIGHT'): sp.append(['Вес', f"{g['WEIGHT']} {g.get('WEIGHT_UOM') or 'кг'}"])
    if i.get('SERIES') and i['SERIES'] != br: d['col'] = i['SERIES']
    if int(x.get('MULTIPLICITY') or 1) > 1: sp.append(['Кратность заказа', str(x['MULTIPLICITY'])])
    e = next((b['EAN'].lstrip('0') for b in s.get('BARCODE') or [] if re.fullmatch(r'0?4\d{12}', str(b.get('EAN', '')))), None)
    if e and len(e) == 13: d['bc'] = e
    if sp: d['sp'] = sp
    if M.get(d['sku']): d['ph'] = M[d['sku']]
    P.append(d); st['с фото'] += 'ph' in d; st['в наличии'] += q > 0
n = collections.Counter((p['cat'], p['sub']) for p in P)
for p in P:
    if n[p['cat'], p['sub']] < 8: p['sub'] = 'Другое'
save = lambda f, d: open(f, 'wb').write(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
save(os.path.join(R, 'rs.json.gz'), P)
if DK: save(df, DK)
print(len(P), dict(st), 'разделов', len({p['cat'] for p in P}))

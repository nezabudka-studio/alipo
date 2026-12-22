# ENERGY: тёплые полы, терморегуляторы, полотенцесушители (energyrus.ru). Прайс "Energy__прайс_лист_ОПТ_*.xlsx" -> energy.json
# python tools/build_energy.py <прайс.xlsx> energy.json
# Цена = «Рекомендуемая Розничная цена (РРЦ)». Колонка «Опт» на сайт НЕ выводится. Остатков в прайсе нет.
import openpyxl, json, re, sys, os, io, collections, warnings; warnings.filterwarnings('ignore')
from PIL import Image
src, out = sys.argv[1:3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ws = openpyxl.load_workbook(src, data_only=True).active
T, F = 'Полотенцесушители', 'Тёплый пол'
def section(h):
    u = h.upper()
    if 'СABLE' in u or 'CABLE' in u: return 'cable', F, 'Нагревательный кабель Energy Cable в стяжку', 'Классический нагревательный кабель в стяжку, мощность 18 Вт на метр.'
    if 'UNIVERSAL' in u: return 'univ', F, 'Нагревательный кабель Energy Universal', 'Нагревательный кабель под ламинат, ковролин, кварц-винил, в стяжку, в клей, под деревянные лаги, в грунт для теплиц, на трубу. Мощность 10 Вт на метр.'
    if 'ENERGY MAT' in u: return 'mat', F, 'Нагревательные маты Energy Mat под плитку', 'Сверхтонкий мат для укладки под плитку и керамогранит в слой плиточного клея, 165 Вт на м². Терморегулятор заказывается отдельно.'
    if 'ДЛЯ ТЕПЛОГО ПОЛА' in u: return 'reg', F, 'Терморегуляторы для тёплого пола', ''
    if 'ВЕНТИЛИ' in u: return 'valve', T, 'Вентили для водяных полотенцесушителей Energy', ''
    if 'ВОДЯНЫЕ' in u: return 'water', T, 'Полотенцесушители Energy водяные', ''
    if 'СЕРИИ N' in u: return 'el', T, 'Полотенцесушители Energy электрические, серия N', ''
    if 'СЕРИИ G' in u: return 'el', T, 'Полотенцесушители Energy электрические, серия G', ''
    if 'ДЛЯ ЭЛЕКТРИЧЕСКИХ' in u: return 'eco', T, 'Терморегуляторы для полотенцесушителей Energy', 'Заказывается вместе с электрическим полотенцесушителем Energy, установка бесплатно.'
    raise SystemExit('неизвестный раздел: ' + h)
def nice(n, k):
    n = re.sub(r'\s+', ' ', n).replace('G4К', 'G4K').strip()
    if k == 'cable':
        m = re.match(r'Energy кабель (\d+) Вт ?\( ?([\d,.]+) м/п\)', n)
        return f"Нагревательный кабель Energy Cable {m[1]} Вт, {m[2].replace('.', ',').replace(',50', ',5')} м"
    if k == 'mat':
        m = re.match(r'Теплый пол Energy мат ([\d,]+) - (\d+) Вт', n)
        a = m[1].rstrip('0').rstrip(',') if ',' in m[1] else m[1]
        return f'Нагревательный мат Energy Mat {a} м², {m[2]} Вт, без терморегулятора'
    if k == 'univ': return n.replace('Теплый пол', 'Тёплый пол').replace(' комплект', ', комплект')
    if k == 'reg':
        n = re.sub(r'Терморегулятор(?=[TB])', 'Терморегулятор ', n)
        return re.sub(r'\s*,\s*', ', ', n.replace('Терморегулятор ', 'Терморегулятор Energy ', 1)).replace('NEW design', 'New Design').replace('черный', 'чёрный').replace(', (', ' (')
    if k == 'valve':
        n = re.sub(r'\s*\((SG|SMT)[^)]*\)', '', re.sub(r'\s*,\s*', ', ', n))
        for x, y in (('Кран-Вентиль угл/квадр.', 'Вентили угловые квадратные Energy'), ('Кран-Вентиль угловой', 'Вентили угловые Energy'), ('ручка квадр,', 'квадратная ручка,'), ('ручка колп.,', 'ручка-колпачок,'), ('ручка крест', 'ручка-крест'), ('черный', 'чёрный')): n = n.replace(x, y)
        n = re.sub(r'3/4"\s*х\s*1/2"\s*г/ш', '3/4"×1/2" г/ш', n)
        return re.sub(r'(?<!,) пара$', ', пара', n)
    n = re.sub(r'(\d)\*(\d)', r'\1×\2', n); n = re.sub(r'(×\d+)(?!\d|×)', r'\1 мм', n)
    if 'белый' in n: n = re.sub(r'\s*RAL ?9005', '', n)            # опечатка прайса: RAL 9005 — чёрный
    n = re.sub(r'RAL(\d)', r'RAL \1', n).replace('черный', 'чёрный').replace(' (новинка)', '').replace('ENERGY', 'Energy').replace('бок.подкл', 'боковое подключение')
    n = re.sub(r'Полка для эл\. ?пол/суш', 'Полка для электрического полотенцесушителя', n).replace('Комплектация для водяных п/с', 'Комплект подключения для водяных полотенцесушителей')
    if k == 'water': n = n.replace('Полотенцесушитель Energy', 'Полотенцесушитель водяной Energy')
    if k == 'el' and 'электрическ' not in n: n = n.replace('Полотенцесушитель Energy', 'Полотенцесушитель электрический Energy')
    return re.sub(r'\s+', ' ', n).strip()
P = []; sec = None
for r in ws.iter_rows(min_row=4, values_only=True):
    a, n, u, rrp = r[:4]; note = str(r[5] or '').strip()
    if a and not n: sec = section(str(a)); ctr = 'Чехия' if 'Чехия' in str(a) else None; continue
    if not n or not isinstance(rrp, (int, float)) or rrp <= 0: continue
    k, cat, sub, desc = sec; name = nice(str(n), k)
    sku = re.sub(r'\s', '', str(a or '')).replace('Е', 'E').replace('/', '-').upper()
    if k == 'eco': sku = 'EN-' + ('ECO1' if 'ECO1' in name else 'ECO2-BLACK' if 'чёрный' in name else 'ECO2-WHITE')
    if sku == '403': sku = 'EN-403'
    d = {'sku': sku, 'name': name, 'cat': cat, 'sub': sub, 'price': int(rrp + .5), 'unit': (u or 'шт').strip(), 'br': 'Energy'}
    col = next((c for c in ('белый матовый', 'чёрный матовый', 'белый', 'чёрный', 'бронза', 'золото микс', 'хром') if c in name), None)
    if col: d['color'] = col[0].upper() + col[1:]
    if ctr: d['country'] = ctr
    if 'новинка' in note or 'новинка' in str(n): d['b'] = 'new'
    if 'выводятся' in note: desc = (desc + ' Модель выводится из ассортимента производителя.').strip()
    if desc: d['desc'] = desc
    P.append(d)
# фото терморегуляторов ECO — из самого прайса
for sku, im in zip(('EN-ECO1', 'EN-ECO2-BLACK', 'EN-ECO2-WHITE'), ws._images):
    g = Image.open(io.BytesIO(im._data())).convert('RGB'); dd = os.path.join(ROOT, 'img', sku); os.makedirs(dd, exist_ok=True)
    g.save(os.path.join(dd, '1.jpg'), quality=88); t = g.copy(); t.thumbnail((320, 320)); t.save(os.path.join(dd, 't.jpg'), quality=85)
    next(p for p in P if p['sku'] == sku)['ph'] = 1
mf = os.path.join(ROOT, 'tools', 'energy_media.json')
if os.path.exists(mf):
    M = json.load(open(mf, encoding='utf-8'))
    for p in P:
        if M.get(p['sku']): p['ph'] = M[p['sku']]
assert len({p['sku'] for p in P}) == len(P)
json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(P), collections.Counter(p['sub'] for p in P), 'новинки', sum('b' in p for p in P))

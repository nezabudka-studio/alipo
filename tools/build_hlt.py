# Электротехника HLT/FATO (hlt.su): прайс "Прайс-лист_FATO-*.xlsx", лист "Прайс" -> hlt.json
# python tools/build_hlt.py <прайс.xlsx> hlt.json
# Цена = «Цена РРЦ с НДС». Колонка «с учетом скидки» и лист «АКЦИЯ» — цены для партнёра, на сайт НЕ выводятся.
import openpyxl, json, re, sys, os, collections, warnings; warnings.filterwarnings('ignore')
src, out = sys.argv[1:3]
CAT = {1:'Щитовые аксессуары',2:'Монтажные изделия',3:'Наконечники и зажимы',4:'Силовые разъёмы',5:'Патроны для ламп',
       6:'Кнопки и переключатели',7:'Предохранители и рубильники',8:'Щиты и корпуса',9:'Арматура СИП'}
UNIT = {'шт.':'шт','уп.':'уп','рул.':'рул','M.':'м','М.':'м'}
def clean(s):
    s = re.sub(r'\s+', ' ', str(s)).strip().replace('（','(').replace('）',')')
    s = re.sub(r'\bX(?=[а-яё])', 'Х', s)          # латинская X в «Xомуты»
    return s
ws = openpyxl.load_workbook(src, data_only=True)['Прайс']
P = []; ch = sub = None; skip = []
for row in ws.iter_rows(min_row=5):
    v = [c.value for c in row]
    if v[0] and not v[1]:
        s = clean(v[0]); m = re.match(r'^(\d+)\s*\.', s)
        if m: ch = CAT[int(m.group(1))]; sub = None
        else: sub = s
        continue
    if not v[1]: continue
    rrp = v[6]
    if not isinstance(rrp, (int, float)) or rrp <= 0: skip.append(str(v[0])); continue
    name = re.sub(r'\s+', ' ', re.sub(r'\bHLT\b', '', clean(v[1]))).strip() + ' HLT'
    d = {'sku': str(v[0]).strip(), 'name': name, 'cat': ch, 'sub': sub or ch,
         'price': round(rrp, 2) if rrp < 100 else int(round(rrp)), 'unit': UNIT.get(v[2], 'шт'), 'br': 'HLT',
         'q': int(v[7]) if isinstance(v[7], (int, float)) and v[7] > 0 else 0}
    k = v[10]
    if isinstance(k, (int, float)) and k > 1: d['desc'] = f'Количество в упаковке: {int(k)}.'
    b = re.sub(r'\D', '', str(v[17] or ''))
    if len(b) == 13: d['bc'] = b
    l = row[15].hyperlink
    if l and l.target: d['src'] = l.target
    P.append(d)
mf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hlt_media.json')
if os.path.exists(mf):
    M = json.load(open(mf, encoding='utf-8'))
    for p in P:
        if M.get(p['sku']): p['ph'] = M[p['sku']]
json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(P), 'пропущено без цены', len(skip), collections.Counter(p['cat'] for p in P), 'в наличии', sum(p['q'] > 0 for p in P))

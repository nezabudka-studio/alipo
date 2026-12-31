# Статические страницы для SEO: /p/<slug>/ (товар), /c/<slug>/ (раздел), sitemap.xml, фиды yml.xml (Яндекс) и google.xml (Merchant Center).
# Запуск из корня сайта: python tools/build_pages.py [https://alipo.ru]
import json, os, re, sys, html, shutil, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://alipo.ru').rstrip('/')
TODAY = datetime.date.today().isoformat()
E = lambda s: html.escape(str(s or ''), quote=True)
TR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя', ['a','b','v','g','d','e','e','zh','z','i','y','k','l','m','n','o','p','r','s','t','u','f','h','ts','ch','sh','sch','','y','','e','yu','ya']))
def slug(s):
    s = ''.join(TR.get(c, c) for c in str(s).lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:80] or 'x'

def load(f):
    p = os.path.join(ROOT, f)
    if os.path.exists(p + '.gz'):  # большие каталоги храним сжатыми
        import gzip; return json.loads(gzip.decompress(open(p + '.gz', 'rb').read()))
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
P = load('ww.json') + load('heat.json') + load('measure.json') + load('idn.json') + load('me.json') + load('hlt.json') + load('energy.json') + load('lussole.json') + load('dekomo.json') + load('rs.json')
for _f in ('price_dk.json', 'price_rs.json'):  # свежие цены и остатки поставщиков (tools/yc_prices), кладёт робот
    _p = os.path.join(ROOT, _f)
    if not os.path.exists(_p): continue
    _d = json.load(open(_p, encoding='utf-8'))['p']; _n = [0, 0, 0, 0]
    for p in P:
        v = _d.get(p['sku'])
        if v is None:
            if p.get('dk' if _f == 'price_dk.json' else 'rs') and p['q']: p['q'] = 0; _n[3] += 1  # поставщик о товаре молчит: под заказ
            continue
        p['q'] = v[1]
        if v[0] is None: p['off'] = 1; _n[1] += 1
        elif not p['price'] / 3 <= v[0] <= p['price'] * 3: _n[2] += 1; p['q'] = 0; print('цена изменилась больше чем втрое, не применена:', p['sku'], p['price'], v[0]) if _n[2] <= 20 else None
        elif v[0] != p['price']: p['price'] = v[0]; _n[0] += 1
    print(f'{_f}: новых цен {_n[0]}, сняты (розница не выше закупки) {_n[1]}, на проверку {_n[2]}, нет ответа {_n[3]}')
P = [p for p in P if not p.get('off')]
_s = set(); DUP = [p for p in P if p['sku'] in _s or _s.add(p['sku'])]  # повторы артикула в прайсах
_i = {id(p) for p in DUP}; P = [p for p in P if id(p) not in _i]
if DUP: print('дубли артикулов пропущены:', [p['sku'] for p in DUP])
P.sort(key=lambda p: not (p.get('ph') or p.get('img')))  # товары без фото — в конце списков
GROUP = {'Смесители':'Сантехника','Душевые системы':'Сантехника','Аксессуары для ванной':'Сантехника','Полотенцесушители':'Сантехника',
         'Унитазы, инсталляции, трапы':'Сантехника','Раковины и слив':'Сантехника','Обогрев труб':'Сантехника',
         'Измерительный инструмент':'Инструмент','Дорожное оборудование':'Дорожное оборудование','KNX и умный дом':'Электрика'}
BRAND = lambda p: p['br'] if p.get('br') else 'Wonzon & Woghand' if p['sku'].startswith('WW-') else ('ПК «Технология»' if p['cat']=='Дорожное оборудование' else 'Module Electronic' if p['cat']=='KNX и умный дом' else
         next((b for b in ('Nunucho','Ice Free','Эталон') if b in p['name']), None))
def img(p, full=False):
    if p.get('ph'): return f"https://img.alipo.ru/{p['sku']}/{'1' if full else 't'}.jpg"
    return p.get('img')

def rub(n):
    return (f'{n:,}' if n == int(n) else f'{n:,.2f}').replace(',', ' ').replace('.', ',')
seen = {}
for p in P:
    s = slug(p['name']) if p.get('br') == 'Lussole' else slug(p['name'])[:60].strip('-') + '-' + slug(p['sku']) if p.get('br') in ('HLT', 'Energy') or p.get('dk') or p.get('rs') else slug(p['sku'] if p['sku'].startswith('WW-') else p['name'] + '-' + p['sku'][-4:])
    while s in seen: s += '-2'
    seen[s] = 1; p['slug'] = s; p['name'] = p['name'].replace('Ice Free Ice Free', 'Ice Free')
# электротехника: мелкие подразделы прайса HLT собраны в крупные (tools/hlt_subs.py); старый вид — в строке «Тип»
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.dont_write_bytecode = True
from hlt_subs import R as HR, group as hgroup
OLD = {}
for p in P:
    if p['cat'] in HR and p.get('sub'):
        o = p['u0'] = p['sub']; p['sub'] = hgroup(p['cat'], o); OLD.setdefault((p['cat'], p['sub']), {}).setdefault(o, 0); OLD[p['cat'], p['sub']][o] += 1
        p['sp'] = [['Тип', re.sub(r'\s*\(розн\. упак\.\)', '', o)]] + p.get('sp', [])
# описания из данных прайса (tools/descr.py); исходное описание остаётся в d0 для окна товара на главной
from descr import describe, USE
for p in P: p['d0'] = p.get('desc'); p['desc'] = describe(p, BRAND(p)) or None
# короткое уникальное имя для title: длиннее 60 знаков — обрезаем по слову, артикул сохраняем
MART = lambda p: str(p['art']) if (p.get('rs') or p.get('dk')) and p.get('art') else p['sku']  # что видит покупатель: артикул производителя; sku (RS-…, NN_…) — наш внутренний ключ для цен, фото и корзины
def tname(p):
    n = re.sub(r'\s+', ' ', p['name']).strip()
    if p.get('br') == 'Energy' and len(n) > 60: n = re.sub(r' (электрический|водяной)(?= Energy)| RAL \d+', '', n)
    if n.startswith('Греющий кабель'): n = n.replace(' (снаружи)', '').replace(', с сальником', '')
    if len(n) <= 60: return n
    s = p['sku']; code = s if (s.startswith('WW-') or p.get('br') in ('HLT', 'Lussole')) else p['art'] if p.get('art') and p['cat'] != 'KNX и умный дом' else ''
    if s.startswith('WW-'):
        n = re.sub(r'\s*WONZON & WOGHAND', '', re.sub(r'\s*\(WW-[^)]*\)', '', n)); col = (p.get('color') or '').lower().replace('темный ', '').replace('черный', 'чёрный')
        n = re.sub(r',[^,]*$', '', n) + (f', {col}' if col else '')
    n = re.sub(r'\s*\(уп[^)]*\)| HLT$', '', n).replace(code, '').strip(' ,') if code else n
    lim = 60 - (len(code) + 1 if code else 0)
    if len(n) > lim: n = re.sub(r'[\s,(\-–/+"«]+$', '', re.sub(r'\s+(с|и|для|на|в|под|из|без)$', '', n[:lim + 1].rsplit(' ', 1)[0]))
    if n.count('(') > n.count(')'): n = n[:n.rindex('(')].strip(' ,')
    return f'{n} {code}'.strip()
TN = {}
for p in P: p['tn'] = tname(p); TN.setdefault(p['tn'], []).append(p)
for n, v in TN.items():
    if len(v) > 1:
        one = len({MART(p) for p in v}) == len(v)
        for p in v: p['tn'] = f"{n[:48].rsplit(' ', 1)[0] if len(n) > 48 else n}, арт. {MART(p) if one else p['sku']}"
# та же модель в других цветах: W&W — артикул без цветового хвоста
MODEL = {}
def model(p):
    m = re.fullmatch(r'(WW-.+?)(?:-(BG|LG|GM|BL|BGM|MB|CR|BN|RG|BRG|MW|GW|BR|BS|MG|GB))?', p['sku']); return (p['cat'], p['sub'], m[1]) if m else None
for p in P:
    if model(p): MODEL.setdefault(model(p), []).append(p)
SER = {}
LIGHT = ('Люстры', 'Подвесные светильники', 'Потолочные светильники и споты', 'Бра и подсветка', 'Торшеры и настольные лампы')
def var_html(p):
    v = [q for q in MODEL.get(model(p), []) if q is not p and q.get('color')] if model(p) else []
    if v: return '<p><b>Эта модель в других цветах:</b> ' + ', '.join(f'<a href="/p/{q["slug"]}/">{E(q["color"].lower().replace("темный", "тёмный").replace("черный", "чёрный") + (" " + {"Брашированная": "брашированный", "Глянцевая": "глянцевый", "Матовая": "матовый"}.get(q.get("surf"), "")))}</a>' for q in v[:12]) + '</p>'
    if p['cat'] in LIGHT and p.get('col'):
        if not SER:
            for q in P: SER.setdefault((q.get('br'), q.get('col')), []).append(q)
        s = [q for q in SER[p['br'], p['col']] if q is not p][:10]
        if s: return f'<p><b>Ещё из серии «{E(p["col"])}»:</b> ' + ', '.join(f'<a href="/p/{q["slug"]}/">{E(q["name"].split(" " + q["br"])[0].lower() + " " + q.get("art", q["sku"]))}</a>' for q in s) + '</p>'
    return ''
# подборки под частые запросы (tools/podborki.py), минимум 6 товаров
from podborki import L as PL, T as PT
PB = []
for ps, pt, pf in PL:
    v = [p for p in P if pf(p)]
    if len(v) < 6: print('подборка пропущена:', pt, len(v)); continue
    PB.append((ps, pt, v))
    for p in v: p.setdefault('pb', []).append((ps, pt, len(v)))
def pb_links(names): return ' · '.join(f'<a href="/podborki/{s}/">{E(t)}</a>' for s, t in names)
def pb_html(p):
    b = sorted(p.get('pb', []), key=lambda t: t[2])[:4]
    return f'<p><b>Подборки:</b> {pb_links([t[:2] for t in b])}</p>' if b else ''
cats = {}
for p in P:
    cats.setdefault(p['cat'], {}).setdefault(p.get('sub') or p['cat'], []).append(p)

# главные разделы (tools/groups.json): раздел из одного подраздела ведёт сразу на его страницу
GR = json.load(open(os.path.join(ROOT, 'tools', 'groups.json'), encoding='utf-8'))
for g in GR: g['c'] = [c for c in g['c'] if c in cats]  # пустые разделы не показываем
GR = [g for g in GR if g['c']]
G_OF = {c: g for g in GR for c in g['c']}
assert not (set(cats) - set(G_OF)), set(cats) - set(G_OF)
for g in GR: g['u'] = slug(g['n']) if len(g['c']) > 1 else slug(g['c'][0]); g['q'] = sum(len(v) for c in g['c'] for v in cats.get(c, {}).values())
assert not {g['u'] for g in GR if len(g['c']) > 1} & {slug(c) for c in cats}
GNAV = '<nav class="gn"><div class="w">' + ''.join(f'<a href="/c/{g["u"]}/">{E(g["n"])}</a>' for g in GR) + '</div></nav>'
def gpath(c):  # крошка главного раздела
    g = G_OF[c]; return [(g['n'], f"/c/{g['u']}/")] if len(g['c']) > 1 else []

CSS = """body{margin:0;font:16px/1.5 'Manrope','Segoe UI',Roboto,Arial,sans-serif;background:#F4F7F7;color:#0E2230}a{color:#007F7A}
header{background:#007F7A;color:#fff}header .w{display:flex;align-items:center;gap:16px;height:60px}header a{color:#fff;text-decoration:none}.logo{display:flex;align-items:center}
.w{max-width:1100px;margin:0 auto;padding:0 16px}.bc{font-size:14px;color:#5d6675;margin:16px 0}.bc a{color:#5d6675}
.card{background:#fff;border:1px solid #e3e6eb;border-radius:10px;padding:20px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px}
.card img{max-width:100%;max-height:420px;object-fit:contain;display:block;margin:auto}.pr{font-size:28px;font-weight:700;margin:8px 0}.pr s{font-size:16px;color:#5d6675;font-weight:400}
.ok{color:#1a7f4b}.no{color:#b26b00}.btn{display:inline-block;background:#007F7A;color:#fff;border:0;border-radius:6px;padding:12px 22px;font-weight:700;text-decoration:none;cursor:pointer;font-size:16px}
table{border-collapse:collapse;width:100%;font-size:14px}td{border-bottom:1px solid #e3e6eb;padding:6px 4px}td:first-child{color:#5d6675;width:40%}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}.it{background:#fff;border:1px solid #e3e6eb;border-radius:10px;padding:12px;text-decoration:none;color:inherit;display:flex;flex-direction:column}
.it img{height:130px;object-fit:contain;margin-bottom:8px}.it b{margin-top:auto}h1{font-size:26px;line-height:1.2}footer{margin-top:40px;background:#0E2230;color:#aeb6c2;padding:24px 0;font-size:14px}footer a{color:#cfd6e0}
.gn{background:#fff;border-bottom:1px solid #DCE4E6}.gn .w{display:flex;gap:20px;overflow-x:auto}.gn a{padding:11px 0;color:#0E2230;text-decoration:none;font-weight:600;font-size:14px;white-space:nowrap}.gn a:hover{color:#007F7A}
@media(max-width:700px){.card{grid-template-columns:1fr}}"""

METRIKA = open(os.path.join(ROOT, 'tools', 'metrika.html'), encoding='utf-8').read() if os.path.exists(os.path.join(ROOT, 'tools', 'metrika.html')) else ''
def ptitle(name, price):
    # title до 65 знаков: сначала с ценой, затем короче; длинное название остаётся как есть
    for suf in (f' — купить, цена {price} ₽ | ALIPO', ' — купить | ALIPO', ' | ALIPO'):
        if len(name + suf) <= 65: return name + suf
    return name

def plural(n):
    w = 'товар' if n % 10 == 1 and n % 100 != 11 else 'товара' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'товаров'
    return f'{n} {w}'

def page(title, desc, canon, body, ld, ogimg=None, ogtype="website", thin=False):
    og = f'<meta property="og:type" content="{ogtype}"><meta property="og:image" content="{E(ogimg or BASE + "/og.png")}"><meta property="og:locale" content="ru_RU"><meta name="twitter:card" content="summary_large_image">'
    return f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{'<meta name="robots" content="noindex,follow">' if thin else ''}<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta property="og:site_name" content="ALIPO">{og}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;700;800&display=swap"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><style>{CSS}</style>{METRIKA}<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script></head><body>
<header><div class="w"><a class="logo" href="/" aria-label="ALIPO"><img src="/logo-white.svg" alt="ALIPO" height="34"></a><a href="/">Каталог</a><a href="mailto:info@alipo.ru" style="margin-left:auto">info@alipo.ru</a></div></header>{GNAV}
<div class="w">{body}</div><footer><div class="w">ALIPO — сантехника, светильники, электротехника, обогрев труб, инструмент, дорожное оборудование. <a href="/">Каталог</a> · <a href="/dostavka.html">Доставка и оплата</a> · <a href="/about.html">О компании</a> · <a href="/offer.html">Оферта</a> · <a href="/privacy.html">Конфиденциальность</a> · <a href="mailto:info@alipo.ru">info@alipo.ru</a></div></footer><script defer src="/chat.js"></script></body></html>"""

def crumbs(items):
    ld = {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i+1,'name':n,'item':BASE+u} for i,(n,u) in enumerate(items)]}
    return '<nav class="bc">' + ' › '.join(f'<a href="{u}">{E(n)}</a>' for n,u in items[:-1]) + f' › {E(items[-1][0])}</nav>', ld

# lastmod в sitemap: новая дата только у страниц, чьё содержимое изменилось
import glob; LM = {}
for _sm in glob.glob(os.path.join(ROOT, 'sitemap*.xml')): LM.update(re.findall(r'<loc>([^<]+)</loc><lastmod>([^<]+)', open(_sm, encoding='utf-8').read())); os.remove(_sm)
WAS = {}; CHG = set(); OUT = None
if os.environ.get('PAGES_OUT'):  # сразу в хранилище Яндекса
    import yc_out as OUT; OUT.start()
else:
    for d in ('p','c','podborki','stati'):
        for a, _, fs in os.walk(os.path.join(ROOT, d)):
            if 'index.html' in fs: WAS[os.path.relpath(a, ROOT).replace(os.sep, '/')] = hash(open(os.path.join(a, 'index.html'), encoding='utf-8').read())
    for d in ('p','c','podborki','stati'):
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
MADE = set()
def write(rel, text):
    MADE.add(rel)
    if OUT:
        if OUT.write(rel, text): CHG.add(f'{BASE}/{rel}/')
        return
    path = os.path.join(ROOT, rel, 'index.html'); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)
    if WAS.get(rel) != hash(text): CHG.add(f'{BASE}/{rel}/')

urls = [(BASE + '/', '1.0')]
import konstruktor, elektroproekt; KON = konstruktor.build(P, ROOT); ELP = elektroproekt.build(P, ROOT)
KBAN = '<p style="margin:14px 0"><a class="btn" href="/konstruktor-rozetok/">Собрать набор розеток и рамок в конструкторе</a></p>' if KON else ''
PBAN = '<p style="background:#E5F3F2;border-radius:10px;padding:14px 18px;margin:14px 0"><a href="/plan/" style="font-weight:700">Соберите электропроект сами</a><br>Нарисуйте план, и сайт сделает схему щита, планы света и розеток и список материалов с ценами. Бесплатно.</p>' if ELP else ''
SBAN = '<p style="background:#E5F3F2;border-radius:10px;padding:14px 18px;margin:14px 0"><a href="/santehproekt/" style="font-weight:700">Соберите сантехнический проект сами</a><br>Нарисуйте план, и сайт сделает схемы воды и канализации и список труб и фитингов с ценами. Бесплатно.</p>' if ELP else ''
SCAT = {'Трубы и фитинги', 'Смесители', 'Душевые системы', 'Раковины и слив', 'Унитазы, инсталляции, трапы'}
PCAT = {'Розетки и выключатели', 'Кабель и провод', 'Модульная автоматика', 'Щиты и корпуса', 'Щитовые аксессуары', 'KNX и умный дом', 'Тёплый пол', 'Лотки, трубы и кабель-каналы'}
cslug = {c: slug(c) for c in cats}; sslug = {}
for c, subs in cats.items():
    for s in subs: sslug[(c, s)] = cslug[c] + '/' + slug(s) if s != c else cslug[c]

def ec_json(p):
    # товар для электронной коммерции Метрики, те же поля, что ecP() в index.html
    c, s = p['cat'], p.get('sub')
    cat = c.replace('/', '-') + ('/' + s.replace('/', '-') if s and s != c else '')
    d = {'id': p['sku'], 'name': p['name'], 'price': p['price'], 'brand': BRAND(p) or '', 'category': cat, 'quantity': 1}
    return json.dumps(d, ensure_ascii=False).replace('<', '\\u003c')

import bisect; SIM = {}
def sim_html(p):
    k = (p['cat'], p.get('sub') or p['cat'])
    if k not in SIM:  # один раз сортируем подраздел по цене, соседей ищем делением пополам
        L = cats[k[0]][k[1]]; SIM[k] = [(sorted(q['price'] for q in v), sorted(v, key=lambda q: q['price'])) for v in ([q for q in L if q.get('ph') or q.get('img')], [q for q in L if not q.get('ph') and not q.get('img')])]
    pool = []
    for pr, v in SIM[k]:
        if len(pool) >= 8: break
        i = bisect.bisect_left(pr, p['price']); pool += sorted((q for q in v[max(0, i - 9):i + 9] if q is not p), key=lambda q: abs(q['price'] - p['price']))
    if not pool: return ''
    return '<h2 style="font-size:20px;margin-top:28px">Похожие товары</h2><div class="grid">' + ''.join(
        f'<a class="it" href="/p/{q["slug"]}/">' + (f'<img src="{E(img(q))}" alt="{E(q["name"])}" loading="lazy">' if img(q) else '') +
        f'<span>{E(q["name"])}</span><b>{rub(q["price"])} ₽</b></a>' for q in pool[:8]) + '</div>'
for p in P:
    c, s = p['cat'], p.get('sub') or p['cat']
    cu, su, pu = f"/c/{cslug[c]}/", f"/c/{sslug[(c,s)]}/", f"/p/{p['slug']}/"
    canon = BASE + pu
    path = [('Главная','/')] + gpath(c) + [(c, cu)] + ([(s, su)] if su != cu else []) + [(p['name'], pu)]
    bc, bld = crumbs(path)
    avail = None if p.get('q') is None else p['q'] > 0
    imgs = [f"https://img.alipo.ru/{p['sku']}/{i}.jpg" for i in range(1, p['ph']+1)] if p.get('ph') else ([p['img']] if p.get('img') else [])
    thin = not imgs and not p.get('d0') and bool(p.get('rs'))  # без фото и описания: в поиск не отдаём, пока карточка пустая
    rows = [('Артикул', MART(p)), ('Бренд', BRAND(p)), ('Коллекция', p.get('col')), ('Материал', p.get('mat')), ('Цвет', p.get('color')),
            ('Поверхность', p.get('surf')), ('Монтаж', p.get('mount')), ('Гарантия', p.get('war')), ('Страна', p.get('country'))] + [tuple(r) for r in p.get('sp', [])]
    spec = ''.join(f'<tr><td>{a}</td><td>{E(b)}</td></tr>' for a, b in rows if b)
    stock = '' if avail is None else (f'<p class="ok">● В наличии{", осталось мало" if p["q"] <= 3 else ""}</p>' if avail else '<p class="no">● Под заказ — срок уточнит менеджер</p>')
    docs = ''.join(f'<p><a href="{E(u)}" target="_blank" rel="noopener">{t}</a></p>' for u, t in ((p.get('man'),'Руководство по эксплуатации (PDF)'),(p.get('m3d'),'3D-модель'),(p.get('det'),'Детальное описание')) if u)
    gal = (f'<img src="{E(imgs[0])}" alt="{E(p["name"])}" loading="eager">' + ''.join(f'<img src="{E(u)}" alt="{E(p["name"])}, фото {i+2}" loading="lazy" style="max-height:200px;margin-top:10px">' for i, u in enumerate(imgs[1:4]))) if imgs else '<div style="height:260px;border-radius:10px;background:#F4F7F7;display:flex;align-items:center;justify-content:center;color:#4F6170">Фото скоро добавим</div>'
    price = rub(p['price'])
    old = f' <s>{rub(p["old"])} ₽</s>' if p.get('old') else ''
    body = f"""{bc}<div class="card"><div>{gal}</div><div><h1>{E(p['name'])}</h1><div class="pr">{price} ₽{old} <small style="font-size:15px;font-weight:400;color:#5d6675">/ {p.get('unit') or 'шт'}</small></div>{stock}
<p><button class="btn" onclick="try{{ymGoal('cart_add')}}catch(e){{}};try{{ymEcNext('add',[EC])}}catch(e){{}};try{{var c=JSON.parse(localStorage.getItem('alipo_cart2')||'{{}}');c['{E(p['sku'])}']=(c['{E(p['sku'])}']||0)+1;localStorage.setItem('alipo_cart2',JSON.stringify(c))}}catch(e){{}};location.href='/#cart'">В корзину</button></p>
{f'<p>{E(p["desc"])}</p>' if p.get('desc') else ''}{var_html(p)}{pb_html(p)}<table>{spec}</table>{docs}
<p style="font-size:14px;color:#5d6675">Заказ оформляется на сайте, менеджер подтвердит наличие и сроки. Вопросы: <a href="mailto:info@alipo.ru">info@alipo.ru</a></p></div></div>
<script>var EC={ec_json(p)};ymEc("detail",[EC])</script>{sim_html(p)}<p><a href="{su}">← Все товары раздела «{E(s)}»</a></p>"""
    offer = {'@type':'Offer','url':canon,'priceCurrency':'RUB','price':p['price'],'itemCondition':'https://schema.org/NewCondition'}
    if avail is not None: offer['availability'] = 'https://schema.org/' + ('InStock' if avail else 'PreOrder')  # остаток неизвестен — не заявляем
    ld = {'@context':'https://schema.org','@graph':[{'@type':'Product','name':p['name'],'sku':p['sku'],'gtin13':p.get('bc'),'image':imgs[:4] or None,
          'brand':{'@type':'Brand','name':BRAND(p)} if BRAND(p) else None,'category':f'{c} / {s}','description':p.get('desc') or p['name'],'offers':offer}, bld]}
    ld['@graph'][0] = {k: v for k, v in ld['@graph'][0].items() if v}
    desc = f"{p['tn']}{' Wonzon & Woghand' if p['sku'].startswith('WW-') and 'WOGHAND' not in p['tn'] else ''} — купить в ALIPO за {price} ₽." + (' В наличии.' if avail else ' Под заказ.' if avail is False else '') + ' ' + (re.search(r'Параметры: [^.]*(?:\.\d[^.]*)*\.|Материал — [^.]*\.|Цоколь: [^.]*\.|Встроенные светодиоды[^.]*\.|Размер: [^.;]*', p.get('desc') or '') or [''])[0].rstrip('. ') + '. Доставка по России.'
    desc = re.sub(r'\s+', ' ', desc).replace('₽. . ', '₽. ').replace('. . ', '. ')
    write('p/' + p['slug'], page(ptitle(p['tn'], price), desc, canon, body, ld, imgs[0] if imgs else None, 'product', thin))
    if not thin: urls.append((canon, '0.6'))
    p['url'] = canon

TX = json.load(open(os.path.join(ROOT, 'tools', 'cat_texts.json'), encoding='utf-8')) if os.path.exists(os.path.join(ROOT, 'tools', 'cat_texts.json')) else {}
import articles
ART = []
for _a in articles.load(ROOT):  # статья с ошибкой пропускается и не останавливает обновление цен
    try: articles.render(articles.fill(_a['body'], P, rub, plural)); assert _a['title'] and _a['short'] and _a['desc'] and _a['cards'] and re.fullmatch(r'\d{4}-\d\d-\d\d', _a['date']) and all(c in cslug for c in _a['cats']); ART.append(_a)
    except Exception as e: print('::warning::Статья пропущена:', _a['slug'], repr(e))
ART.sort(key=lambda a: a['date'], reverse=True)
def art_block(cs):
    L = [a for a in ART if set(a['cats']) & set(cs)]
    return '<h2 style="font-size:20px;margin-top:28px">Полезные статьи</h2><p>' + '<br>'.join(f'<a href="/stati/{a["slug"]}/">{E(a["title"])}</a>' for a in L[:5]) + '</p>' if L else ''
PAGE = 120  # товаров на странице раздела; дальше — /page-2/ и т. д.
def listing(title, rel, path, items, intro, subs=None, key=None, root='c', more='', pg=1):
    total = len(items); pages = max(1, -(-total // PAGE)); allitems = items; items = items[(pg - 1) * PAGE:pg * PAGE]; rel0 = rel
    if pg > 1: rel = f'{rel}/page-{pg}'; intro = ''; key = None; more = ''; path = path[:-1] + [(path[-1][0], f'/{root}/{rel0}/'), (f'Страница {pg}', f'/{root}/{rel}/')]
    nums = [n for n in range(1, pages + 1) if n <= 2 or n > pages - 1 or abs(n - pg) <= 2]
    pager = '' if pages == 1 else '<p style="margin:20px 0;display:flex;gap:6px;flex-wrap:wrap">' + ''.join(('<span style="padding:8px 4px">…</span>' if k and n - nums[k-1] > 1 else '') + (f'<b style="padding:8px 14px;background:#007F7A;color:#fff;border-radius:6px">{n}</b>' if n == pg else f'<a style="padding:8px 14px;background:#fff;border:1px solid #e3e6eb;border-radius:6px" href="/{root}/{rel0}/{"" if n == 1 else f"page-{n}/"}">{n}</a>') for k, n in enumerate(nums)) + '</p>'
    bc, bld = crumbs(path)
    sl = ''.join(f'<a class="btn" style="margin:4px;padding:6px 12px;font-weight:400;background:#fff;border:1px solid #e3e6eb" href="/c/{u}/">{E(n)} ({k})</a>' for n, u, k in (subs or []))
    cards = ''.join(f'<a class="it" href="/p/{p["slug"]}/">' + (f'<img src="{E(img(p))}" alt="{E(p["name"])}" loading="lazy">' if img(p) else '') +
                    f'<span>{E(p["name"])}</span><b>{rub(p["price"])} ₽</b></a>' for p in items)
    tx = TX.get(key) if key else None
    extra = ''
    graph = [{'@type':'CollectionPage','name':title,'url':BASE+f'/{root}/{rel}/'}, bld]
    if tx:
        extra = f'<section class="seo" style="background:#fff;border:1px solid #e3e6eb;border-radius:10px;padding:8px 20px;margin-top:24px">{tx["html"]}'
        if tx.get('faq'):
            extra += '<h2>Частые вопросы</h2>' + ''.join(f'<h3 style="font-size:16px;margin-bottom:4px">{E(q)}</h3><p style="margin-top:0">{E(a)}</p>' for q, a in tx['faq'])
            graph.append({'@type':'FAQPage','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q, a in tx['faq']]})
        extra += '</section>'
    if root == 'c' and items and pg == 1: more += art_block([items[0]['cat']])
    body = f'{bc}<h1>{E(title)}</h1><p>{E(intro)}</p><div>{sl}</div>{KBAN if root == 'c' and pg == 1 and allitems and allitems[0]['cat'] == 'Розетки и выключатели' else ''}{PBAN if root == 'c' and pg == 1 and allitems and allitems[0]['cat'] in PCAT else ''}{SBAN if root == 'c' and pg == 1 and allitems and allitems[0]['cat'] in SCAT else ''}<p>{plural(total)}</p><div class="grid">{cards}</div>{pager}{more}{extra}'
    ld = {'@context':'https://schema.org','@graph':graph}
    write(root + '/' + rel, page(f'{title} — купить, цены{f", страница {pg}" if pg > 1 else ""} | ALIPO', f'{title}{f", страница {pg}" if pg > 1 else ""}: {plural(total)} с ценами и наличием. Интернет-магазин ALIPO, доставка по России.', BASE+f'/{root}/{rel}/', body, ld))
    urls.append((BASE + f'/{root}/{rel}/', '0.8' if pg == 1 else '0.4'))
    if pg == 1:
        for n in range(2, pages + 1): listing(title, rel0, path, allitems, '', subs, None, root, '', n)

INTRO = {'Люстры':'Люстры Lussole и Abrasax: подвесные, потолочные и мультиплекс, со сменными лампами и со встроенными светодиодами.',
 'Подвесные светильники':'Подвесные светильники Lussole и Abrasax для кухни, столовой и барной стойки: одиночные и линейные.',
 'Потолочные светильники и споты':'Потолочные и встраиваемые светильники, споты и трековые светильники Lussole и Abrasax для основного и направленного света.',
 'Бра и подсветка':'Настенные бра и подсветка для картин Lussole и Abrasax.',
 'Торшеры и настольные лампы':'Торшеры и настольные лампы Lussole и Abrasax для чтения, работы и мягкого вечернего света.',
 'Лампы':'Декоративные лампы накаливания и светодиодные лампы Lussole.',
 'Щитовые аксессуары':'Шины N и PE, кросс-модули, распределительные блоки, DIN-рейки, изоляторы, клеммы на DIN-рейку, сальники, кабельные вводы и маркеры HLT для сборки электрощитов.',
 'Монтажные изделия':'Клеммы, хомуты и стяжки, крепёж, термоусаживаемая трубка и другие изделия HLT для электромонтажа.',
 'Наконечники и зажимы':'Кабельные наконечники, гильзы, зажимы и инструмент HLT для оконцевания и соединения проводов.',
 'Силовые разъёмы':'Силовые вилки и розетки HLT на 16–125 А для подключения оборудования на стройке и производстве.',
 'Патроны для ламп':'Патроны HLT: керамические, пластиковые, карболитовые, подвесные и для галогенных ламп.',
 'Кнопки и переключатели':'Кнопки управления, кнопочные посты, кулачковые переключатели и сигнальная арматура HLT.',
 'Предохранители и рубильники':'Плавкие вставки ППН и ПВЦ, держатели предохранителей и выключатели-разъединители ВР32 и ПВР HLT.',
 'Щиты и корпуса':'Пластиковые щиты ЩРН-П и ЩРВ-П, модульные корпуса КМП HLT для установки автоматики.',
 'Арматура СИП':'Анкерные и прокалывающие зажимы, кронштейны, крюки, лента и скрепы HLT для монтажа самонесущего изолированного провода.',
 'Смесители':'Смесители Wonzon & Woghand для кухни, раковины, ванны, душа и биде: однорычажные, термостатические, встраиваемые и с гигиеническим душем.',
 'Душевые системы':'Душевые стойки, встраиваемые душевые системы, верхние души, лейки, шланги и комплектующие Wonzon & Woghand.',
 'Аксессуары для ванной':'Полотенцедержатели, крючки, держатели для туалетной бумаги, полки, дозаторы, мыльницы и ершики Wonzon & Woghand.',
 'Полотенцесушители':'Электрические и водяные полотенцесушители Wonzon & Woghand и Energy: настенные, встраиваемые и напольные, а также вентили и терморегуляторы к ним.',
 'Тёплый пол':'Электрические тёплые полы Energy: нагревательный кабель в стяжку, маты под плитку, кабель Universal и терморегуляторы.',
 'Унитазы, инсталляции, трапы':'Унитазы, инсталляции, кнопки смыва, душевые лотки и решётки для трапов Wonzon & Woghand.',
 'Раковины и слив':'Раковины, сифоны, выпуски и системы слива Wonzon & Woghand.',
 'Обогрев труб':'Греющий кабель для защиты водопровода и канализации от замерзания: для установки внутрь трубы и на трубу снаружи. Nunucho, Ice Free, Эталон.',
 'Измерительный инструмент':'Штангенциркули, микрометры, индикаторы, нутромеры, кронциркули, угольники и другой измерительный инструмент по ГОСТ.',
 'KNX и умный дом':'Оборудование KNX Module Electronic для умного дома: релейные актуаторы, диммеры, актуаторы штор и отопления, модули входов/выходов, системные устройства, датчики, алюминиевые выключатели, термостаты, розетки и рамки.',
 'Дорожное оборудование':'Лежачие полицейские, кабель-каналы, колесоотбойники, делиниаторы, конусы, столбики, зеркала, защита углов и стеллажей, светофоры и другое оборудование для дорог и парковок.'}
def pb_block(cs):
    n = [(s, t) for s, t, v in PB if sum(p['cat'] in cs for p in v) * 2 > len(v)]
    return f'<h2 style="font-size:20px;margin-top:28px">Популярные подборки</h2><p>{pb_links(n)}</p>' if n else ''
for c, subs in cats.items():
    allp = [p for v in subs.values() for p in v]
    sublist = [(s, sslug[(c, s)], len(v)) for s, v in sorted(subs.items()) if sslug[(c, s)] != cslug[c]]
    listing(c, cslug[c], [('Главная','/')] + gpath(c) + [(c, f'/c/{cslug[c]}/')], allp, INTRO.get(c, c), sublist, key=c, more=pb_block([c]))
    for s, v in subs.items():
        if sslug[(c, s)] == cslug[c]: continue
        listing(s, sslug[(c, s)], [('Главная','/')] + gpath(c) + [(c, f'/c/{cslug[c]}/'), (s, f'/c/{sslug[(c,s)]}/')], v, (f'{USE.get(s, s + " HLT.")} Виды в подразделе: ' + '; '.join(dict.fromkeys(re.sub(r'\s*\((розн\. упак\.|\d+шт\./упак\.)\)', '', o) for o in OLD[c, s])) + '.') if (c, s) in OLD else USE.get(s) or f'{s} — раздел «{c}» в каталоге ALIPO.', key=f'{c}|{s}')


# страницы главных разделов: плитки подразделов, без сотен карточек
def tile_img(c, sku=None):
    A = [p for v in cats[c].values() for p in v if p.get('ph')]
    b = next((p for p in A if p['sku'] == sku), None) or next((p for p in A if p.get('q') is None or p['q'] > 0), None) or (A[0] if A else None)
    return img(b) if b else None
for g in GR:
    if len(g['c']) < 2: continue
    bc, bld = crumbs([('Главная','/'), (g['n'], f"/c/{g['u']}/")]); h = ''
    for c in g['c']:
        im = tile_img(c); n = sum(map(len, cats[c].values()))
        top = [s for s in sorted(cats[c], key=lambda s: -len(cats[c][s])) if sslug[(c, s)] != cslug[c]][:8]
        h += (f'<section class="it" style="margin-bottom:14px;flex-direction:row;gap:16px;align-items:center;flex-wrap:wrap">' + (f'<img src="{E(im)}" alt="{E(c)}" loading="lazy" style="width:130px;margin:0">' if im else '') +
              f'<div style="flex:1;min-width:220px"><h2 style="margin:0 0 6px;font-size:19px"><a href="/c/{cslug[c]}/">{E(c)}</a> <small style="font-weight:400;color:#4F6170">{n}</small></h2><p style="margin:0 0 6px;font-size:14px">{E(INTRO.get(c, ""))}</p>' +
              '<p style="margin:0;font-size:14px">' + ' · '.join(f'<a href="/c/{sslug[(c, s)]}/">{E(s)}</a>' for s in top) + '</p></div></section>')
    write('c/' + g['u'], page(f"{g['n']} — каталог и цены | ALIPO", f"{g['d']} {plural(g['q'])} с ценами. Доставка по России."[:200], f"{BASE}/c/{g['u']}/", f"{bc}<h1>{E(g['n'])}</h1><p>{E(g['d'])}</p>{h}{pb_block(g['c'])}",
          {'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','name':g['n'],'url':f"{BASE}/c/{g['u']}/"}, bld]}))
    urls.append((f"{BASE}/c/{g['u']}/", '0.9'))

# страницы подборок и общий список
import collections
for ps, pt, v in PB:
    top = collections.Counter(p['cat'] for p in v).most_common(1)[0][0]
    lo, hi = min(p['price'] for p in v), max(p['price'] for p in v)
    bs = sorted({BRAND(p) for p in v if BRAND(p)}); kinds = collections.Counter(p['sub'] for p in v).most_common(5)
    near = [(s, t) for s, t, w in PB if s != ps and collections.Counter(p['cat'] for p in w).most_common(1)[0][0] == top][:14]
    more = f'<section class="seo" style="background:#fff;border:1px solid #e3e6eb;border-radius:10px;padding:8px 20px;margin-top:24px"><p>В подборке {plural(len(v))}, цены от {rub(lo)} до {rub(hi)} ₽. ' + (f'Бренд: {E(", ".join(bs))}. ' if len(bs) == 1 else f'Бренды: {E(", ".join(bs))}. ' if bs else '') + (('Что внутри: ' + ', '.join(f'<a href="/c/{sslug[(top, k)]}/">{E(k[0].lower() + k[1:] if k[1:2].islower() else k)}</a> ({n})' for k, n in kinds if (top, k) in sslug) + '.') if len(kinds) > 1 else '') + '</p></section>' + (f'<h2 style="font-size:20px;margin-top:28px">Другие подборки</h2><p>{pb_links(near)}</p>' if near else '')
    listing(pt, ps, [('Главная','/')] + gpath(top) + [(top, f'/c/{cslug[top]}/'), (pt, f'/podborki/{ps}/')], sorted(v, key=lambda p: not (p.get('q') is None or p['q'] > 0)), PT[ps], root='podborki', more=more)
bc, bld = crumbs([('Главная','/'), ('Подборки','/podborki/')])
def pb_group(g):
    b = pb_block(g['c'])
    return b.replace('Популярные подборки', E(g['n']))
write('podborki', page('Подборки товаров по цвету, стилю и назначению | ALIPO', 'Готовые подборки: чёрные и золотые смесители, люстры в стиле лофт, полотенцесушители по цвету, силовые разъёмы и другое.', BASE + '/podborki/', f'{bc}<h1>Подборки</h1>' + ''.join(pb_group(g) for g in GR), {'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','name':'Подборки','url':BASE + '/podborki/'}, bld]}))
urls.append((BASE + '/podborki/', '0.6')); print('podborki', len(PB))

# статьи /stati/<slug>/ и общий список (tools/articles.py, тексты в tools/articles/)
def art_cards(a):
    if a['cards'] == 'lamps': v = [p for m in re.findall(r'\{\{price:([^}]+)\}\}', a['body']) for p in P if p['sku'] == m]
    elif a['cards'] == 'heat': v = [p for p in P if p['cat'] == 'Обогрев труб' and ' м' in p['name'] and re.search(r' Вт/м, 10 м', p['name'])]
    elif a['cards'].startswith('sku '): k = a['cards'][4:].split('; '); v = [p for x in k for p in P if p['sku'] == x]
    elif a['cards'].startswith('cat '):  # из каждого раздела недорогой и средний по цене товар с фото, в наличии
        v = []; k = a['cards'][4:].split('; '); n = max(1, 8 // len(k) // 2)
        for x in k:
            c_, _, s_ = x.partition('|'); c = sorted((p for p in P if p['cat'] == c_ and (not s_ or p.get('sub') == s_) and p.get('ph') and p.get('q') != 0), key=lambda p: p['price']); m_ = len(c)//2; v += [p for p in c[:n] + c[m_:m_+n] if p not in v]
        v = v[:8]
    else:
        v = []
        for s_ in dict.fromkeys(re.findall(r'\{\{rng:([^}]+)\}\}', a['body'])):
            c = sorted((p for p in P if p.get('sub') == s_ and p.get('ph') and (p.get('q') or 0) > 5), key=lambda p: p['price']); v += c[:1] + c[len(c)//2:len(c)//2+1]
    return ''.join(f'<a class="it" href="/p/{p["slug"]}/">' + (f'<img src="{E(img(p))}" alt="{E(p["name"])}" loading="lazy">' if img(p) else '') + f'<span>{E(p["name"])}</span><b>{rub(p["price"])} ₽</b></a>' for p in v)
RU_M = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
for a in ART:
    u = f"/stati/{a['slug']}/"; bc, bld = crumbs([('Главная','/'), ('Статьи','/stati/'), (a['title'], u)])
    h, faq = articles.render(articles.fill(a['body'], P, rub, plural)); y, m, d = a['date'].split('-')
    others = ''.join(f'<li><a href="/stati/{b["slug"]}/">{E(b["title"])}</a></li>' for b in sorted((b for b in ART if b is not a), key=lambda b: not set(b['cats']) & set(a['cats']))[:6])
    links = ' · '.join(f'<a href="/c/{cslug[c]}/">Все товары раздела «{E(c)}»</a>' for c in a['cats'])
    g = [{'@type':'Article','headline':a['title'],'description':a['desc'],'datePublished':a['date'],'dateModified':a.get('updated', a['date']),'inLanguage':'ru','mainEntityOfPage':BASE + u,'image':BASE + '/og.png','author':{'@type':'Organization','name':'ALIPO','url':BASE + '/about.html'},'publisher':{'@type':'Organization','name':'ALIPO','url':BASE + '/','logo':{'@type':'ImageObject','url':BASE + '/logo.svg'}}}, bld]
    if faq: g.append({'@type':'FAQPage','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)}} for q, t in faq]})
    write('stati/' + a['slug'], page(a['short'] + (' | ALIPO' if len(a['short']) <= 57 else ''), a['desc'], BASE + u,
          f'{articles.CSS}{bc}<article class="art"><h1>{E(a["title"])}</h1><p class="dt">{int(d)} {RU_M[int(m)-1]} {y}</p>{h}</article><h2 style="font-size:20px;margin-top:28px">Товары по теме</h2><div class="grid">{art_cards(a)}</div><p>{links}</p>' + (f'<h2 style="font-size:20px;margin-top:28px">Другие статьи</h2><ul>{others}</ul>' if others else ''),
          {'@context':'https://schema.org','@graph':g}, None, 'article'))
    urls.append((BASE + u, '0.7'))
bc, bld = crumbs([('Главная','/'), ('Статьи','/stati/')])
write('stati', page('Статьи: как выбрать сантехнику, свет и обогрев | ALIPO', 'Советы ALIPO по выбору: греющий кабель для трубы, смеситель для ванной и кухни, люстра по площади комнаты.', BASE + '/stati/', f'{bc}<h1>Статьи</h1><div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr))">' + ''.join(f'<a class="it" href="/stati/{a["slug"]}/"><b style="margin:0 0 8px;font-size:18px">{E(a["title"])}</b><span>{E(a["desc"])}</span></a>' for a in ART) + '</div>',
      {'@context':'https://schema.org','@graph':[{'@type':'CollectionPage','name':'Статьи','url':BASE + '/stati/'}, bld]}))
urls.append((BASE + '/stati/', '0.6')); print('stati', len(ART))
# конструктор розеток и выключателей: tools/konstruktor.py; файл лежит на диске, его выкладывает yc_deploy.py вместе с главной
def tool_page(rel, name, title, desc, lead, body, hide=False, faq=None, og=None):
    bc, bld = crumbs([('Главная','/'), (name, f'/{rel}/')]); u = f'{BASE}/{rel}/'
    h = page(title, desc, u, f'{bc}<h1>{E(name)}</h1><p style="max-width:72ch">{E(lead)}</p>' + body,
        {'@context':'https://schema.org','@graph':[{'@type':'WebApplication','name':name,'url':u,'applicationCategory':'UtilitiesApplication','operatingSystem':'Любая','offers':{'@type':'Offer','price':'0','priceCurrency':'RUB'}}, bld] + ([{'@type':'FAQPage','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q, a in faq]}] if faq else [])}, og, thin=hide)
    f = os.path.join(ROOT, rel, 'index.html'); os.makedirs(os.path.dirname(f), exist_ok=True)
    if not os.path.exists(f) or open(f, encoding='utf-8').read() != h: CHG.add(u); open(f, 'w', encoding='utf-8').write(h)
    if not hide: urls.append((u, '0.9'))
if KON: tool_page('konstruktor-rozetok', 'Конструктор розеток и выключателей', 'Конструктор розеток и выключателей: расчёт набора | ALIPO',
    'Выберите серию и цвет, укажите число розеток, выключателей, терморегуляторов и рамок. Конструктор подберёт товары, посчитает цену и проверит наличие.',
    'Укажите, сколько розеток, выключателей и терморегуляторов нужно в дом. Конструктор подберёт механизмы и рамки одной серии, проверит, что всё сходится, и посчитает сумму.', KON[0])
if ELP: tool_page('elektroproekt', 'Соберите электропроект сами', 'Соберите электропроект дома сами: расчёт щита и кабеля | ALIPO',
    'Добавьте комнаты и технику: сайт разложит розетки и свет по линиям, подберёт кабель, автоматы и щит и посчитает стоимость материалов.',
    'Добавьте комнаты и технику. Сайт разложит всё по линиям, подберёт кабель, дифавтоматы и щит и посчитает стоимость материалов.', ELP[0], True)  # без чертежа: сюда попадают только с доски («Изменить количество вручную»), в меню и поиске её нет
PFAQ = json.load(open(os.path.join(ROOT, 'tools', 'plan_faq.json'), encoding='utf-8'))
if ELP: tool_page('plan', 'Соберите электропроект сами', 'Электропроект дома и квартиры онлайн: план, схема щита, материалы | ALIPO',
    'Нарисуйте план и получите схему щита, планы света, розеток, тёплого пола и умного дома KNX и список материалов с ценами.',
    'Нарисуйте квартиру, дом, офис или магазин. Сайт по рисунку сделает схему щита, планы света, розеток, тёплого пола и умного дома и посчитает материалы.', elektroproekt.plan(ROOT, ELP[1], KON and KON[1]).replace('<!--FAQ-->', ''.join(f'<h3>{E(q)}</h3><p>{E(a)}</p>' for q, a in PFAQ)), False, PFAQ, BASE + '/og-plan.png')
import calc5  # лента, трек, освещение, мебель, обогрев труб
for u_, (h_, t_, d_, i_, b_) in calc5.build(P, ROOT).items(): tool_page(u_, h_, t_, d_, i_, b_)
tool_page('konstruktory', 'Конструкторы и расчёты', 'Конструкторы: электропроект, свет, мебель, обогрев труб | ALIPO', 'Бесплатные конструкторы ALIPO: электропроект, умный дом, розетки, освещение, трековый свет, светодиодная лента, мебель и обогрев труб.', 'Посчитайте проект сами: бесплатно и без регистрации. Каждый конструктор делает чертёж и список с ценами.', open(os.path.join(ROOT, 'tools', 'konstruktory.html'), encoding='utf-8').read())
if ELP and ELP[1].get('_wt'):
    SFAQ = json.load(open(os.path.join(ROOT, 'tools', 'santeh_faq.json'), encoding='utf-8'))
    tool_page('santehproekt', 'Соберите сантехнический проект сами', 'Проект водоснабжения и канализации онлайн: схемы, трубы, цены | ALIPO',
        'Нарисуйте план и получите схемы водопровода и канализации, таблицу выводов и список труб, фитингов и кранов с ценами.',
        'Нарисуйте квартиру или дом, расставьте раковины, ванну и технику. Сайт сделает планы воды и канализации, схему и список материалов с ценами.', elektroproekt.plan(ROOT, ELP[1], KON and KON[1], 'w').replace('<!--FAQ-->', ''.join(f'<h3>{E(q)}</h3><p>{E(a)}</p>' for q, a in SFAQ)), False, SFAQ)

# переадресация со старых мелких подразделов (GitHub Pages не умеет 301)
nr = 0
for (c, s), olds in OLD.items():
    to = f"{BASE}/c/{sslug[(c, s)]}/"
    for o in olds:
        rel = f'c/{cslug[c]}/{slug(o)}'
        if rel in MADE: continue
        write(rel, f'<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>{E(s)} | ALIPO</title><link rel="canonical" href="{to}"><meta http-equiv="refresh" content="0; url={to}"></head><body><p>Подраздел переехал: <a href="{to}">{E(s)}</a></p></body></html>'); nr += 1
for p in DUP:
    q = next(x for x in P if x['sku'] == p['sku']); to = f"{BASE}/p/{q['slug']}/"
    if f"p/{q['slug']}-2" in MADE: continue
    write(f"p/{q['slug']}-2", f'<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>{E(q["name"])} | ALIPO</title><link rel="canonical" href="{to}"><meta http-equiv="refresh" content="0; url={to}"></head><body><a href="{to}">{E(q["name"])}</a></body></html>')
print('redirects', nr)
if OUT: OUT.finish()

# облегчённый каталог для главной: один файл без ссылок на документы (они на /p/)
DROP = {'dk', 'rs', 'ref', 'off', 'pb', 'd0', 'u0', 'tn', 'sp', 'bc', 'br', 'man', 'm3d', 'det', 'src', 'art', 'url'}
slim = []
for p in P:
    d = {k: v for k, v in p.items() if k not in DROP and k != 'slug' and v not in (None, '')}
    d.pop('desc', None)
    if p.get('d0'): d['desc'] = p['d0']
    if p.get('ph'): d.pop('img', None)
    if BRAND(p): d['br'] = BRAND(p)
    if p.get('q') is not None: d['q'] = 0 if p['q'] <= 0 else 1 if p['q'] <= 3 else 9  # 0 — под заказ, 1 — мало, 9 — есть; точное число на сайте не показываем
    if MART(p) != p['sku']: d['a'] = MART(p)
    d['u'] = p['slug']; slim.append(d)
import build_search; build_search.build(ROOT, slim, P)
open(os.path.join(ROOT, 'stock.json'), 'w', encoding='utf-8').write(json.dumps({p['sku']: p['q'] for p in P if p.get('q') is not None}, ensure_ascii=False, separators=(',', ':')))
ip = os.path.join(ROOT, 'index.html'); ih = open(ip, encoding='utf-8').read()
ih = re.sub(r'const CATV="[^"]*"', 'const CATV="' + datetime.datetime.now().strftime('%y%m%d%H%M') + '"', ih)
ih = re.sub(r'https?://alipo\.ru(?=/)', BASE, ih)  # canonical, og и JSON-LD главной — на текущий BASE
ih = re.sub(r'const GROUPS=.*', lambda m: 'const GROUPS=' + json.dumps([{k: v for k, v in g.items() if k not in ('d', 'q', 'u')} for g in GR], ensure_ascii=False, separators=(',', ':')) + ';', ih)
def packed(f, parts):  # большие файлы сразу сжатыми: у функции Яндекса на диске только 512 МБ, хранилище отдаёт их с Content-Encoding: gzip
    import gzip
    with open(os.path.join(ROOT, f), 'wb') as r, gzip.GzipFile('', 'wb', 6, r, mtime=0) as z:
        for i in range(0, len(parts), 5000): z.write(''.join(parts[i:i + 5000]).encode())
packed('cat.json', ['['] + [(',' if i else '') + json.dumps(d, ensure_ascii=False, separators=(',', ':')) for i, d in enumerate(slim)] + [']'])
for f in ('dostavka.html', 'offer.html', 'privacy.html', 'about.html'): urls.append((BASE + '/' + f, '0.3'))
# в одной карте не больше 50 000 адресов: sitemap.xml — список карт sitemap-1.xml, sitemap-2.xml…
SM = lambda f, body: open(os.path.join(ROOT, f), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n' + body)
urls.sort(key=lambda x: x[0].startswith(BASE + '/p/')); SMN = 0
for i in range(0, len(urls), 40000):
    SMN += 1; SM(f'sitemap-{SMN}.xml', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join(f"<url><loc>{E(u)}</loc><lastmod>{TODAY if u in CHG or u == BASE + '/' else LM.get(E(u), TODAY)}</lastmod><priority>{pr}</priority></url>\n" for u, pr in urls[i:i + 40000]) + '</urlset>\n')
SM('sitemap.xml', '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<sitemap><loc>{BASE}/sitemap-{i}.xml</loc><lastmod>{TODAY}</lastmod></sitemap>\n' for i in range(1, SMN + 1)) + '</sitemapindex>\n')
open(os.path.join(ROOT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nDisallow: /tools/\n\nSitemap: {BASE}/sitemap.xml\n')

# каталог-ссылки для главной (видимы поисковикам без JS)
nav = '<nav id="seo-cats"><h2>Каталог</h2>' + ''.join(f'<p><a href="/c/{cslug[c]}/"><b>{E(c)}</b></a>: ' + ', '.join(f'<a href="/c/{sslug[(c,s)]}/">{E(s)}</a>' for s in (sorted(subs) if any(p.get('br') != 'HLT' for p in next(iter(subs.values()))) else sorted(sorted(subs, key=lambda x: -len(subs[x]))[:15])) if sslug[(c,s)] != cslug[c]) + '</p>' for c, subs in cats.items()) + '</nav>'
nav = re.sub(r'^.*?</h2>', '', nav, flags=re.S); lines = {c: l for c, l in zip(cats, re.findall(r'<p>.*?</p>', nav, re.S))}
nav = '<nav id="seo-cats"><h2>Каталог</h2>' + ''.join(f'<h3><a href="/c/{g["u"]}/">{E(g["n"])}</a></h3>' + ''.join(lines[c] for c in g['c'] if c in lines) for g in GR) + ('<h3><a href="/konstruktor-rozetok/">Конструктор розеток и выключателей</a></h3>' if KON else '') + ('<h3><a href="/plan/">Соберите электропроект сами</a></h3>' if ELP else '') + '<h3><a href="/podborki/">Подборки</a></h3><p>' + pb_links([(s, t) for s, t, v in PB]) + '</p><h3><a href="/stati/">Статьи</a></h3><p>' + ' · '.join(f'<a href="/stati/{a["slug"]}/">{E(a["title"])}</a>' for a in ART[:12]) + '</p></nav>'
ih = re.sub(r'<nav id="seo-cats">.*?</nav>', lambda m: nav, ih, flags=re.S); open(ip, 'w', encoding='utf-8').write(ih)
p4 = os.path.join(ROOT, '404.html'); h4 = open(p4, encoding='utf-8').read()
open(p4, 'w', encoding='utf-8').write(re.sub(r'<nav id="seo-cats">.*?</nav>', lambda m: nav.replace('<h2>Каталог</h2>', '<h2>Разделы каталога</h2>'), h4, flags=re.S))

# фиды
cid = {c: i+1 for i, c in enumerate(cats)}
sid = {}; n = len(cats)
for c, subs in cats.items():
    for s in subs:
        if sslug[(c, s)] != cslug[c]: n += 1; sid[(c, s)] = n
yml = [f'<?xml version="1.0" encoding="UTF-8"?>\n<yml_catalog date="{datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")}"><shop><name>ALIPO</name><company>ALIPO</company><url>{BASE}/</url>',
       '<currencies><currency id="RUR" rate="1"/></currencies><categories>']
yml += [f'<category id="{cid[c]}">{E(c)}</category>' for c in cats]
yml += [f'<category id="{i}" parentId="{cid[c]}">{E(s)}</category>' for (c, s), i in sid.items()]
yml.append('</categories><offers>')
g = ['<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel><title>ALIPO</title>', f'<link>{BASE}/</link><description>Каталог ALIPO</description>']
for p in P:
    c, s = p['cat'], p.get('sub') or p['cat']
    av = p.get('q') is None or p['q'] > 0
    im = img(p, True); b = BRAND(p)
    yml.append(f'<offer id="{E(p["sku"])}" available="{"true" if av else "false"}"><url>{p["url"]}</url><price>{p["price"]}</price>' + (f'<oldprice>{p["old"]}</oldprice>' if p.get('old') else '') +
               f'<currencyId>RUR</currencyId><categoryId>{sid.get((c, s), cid[c])}</categoryId>' + (f'<picture>{E(im)}</picture>' if im else '') +
               f'<name>{E(p["name"])}</name>' + (f'<vendor>{E(b)}</vendor>' if b else '') + f'<vendorCode>{E(MART(p))}</vendorCode>' + (f'<barcode>{p["bc"]}</barcode>' if p.get('bc') else '') +
               (f'<description>{E(p["desc"])}</description>' if p.get('desc') else '') + '</offer>')
    if im:
        g.append(f'<item><g:id>{E(p["sku"])}</g:id><g:title>{E(p["name"][:150])}</g:title><g:description>{E(p.get("desc") or p["name"])}</g:description><g:link>{p["url"]}</g:link><g:image_link>{E(im)}</g:image_link>' +
                 f'<g:availability>{"in_stock" if av else "backorder"}</g:availability><g:price>{p["price"]} RUB</g:price><g:condition>new</g:condition>' +
                 (f'<g:brand>{E(b)}</g:brand>' if b else '<g:identifier_exists>no</g:identifier_exists>') + f'<g:mpn>{E(MART(p))}</g:mpn><g:product_type>{E(c)} &gt; {E(s)}</g:product_type></item>')
yml.append('</offers></shop></yml_catalog>\n'); g.append('</channel></rss>\n')
packed('yml.xml', yml)
packed('google.xml', g)
print('products', len(P), 'categories', len(cats), 'subpages', len(sid), 'urls', len(urls), 'google items', len(g) - 3)

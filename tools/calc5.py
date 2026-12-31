# Конструкторы: светодиодная лента, трековый свет, освещение комнаты, расстановка мебели, обогрев труб.
# Товары, цены и наличие берутся из каталога на каждой сборке. Правила расчёта лежат в tools/calc_*.html, общая часть в tools/calc_core.html.
import json, os, re
from konstruktor import lvl
F = lambda v: float(re.sub(r'[^\d.,]', '', str(v).split('...')[0].split('–')[0]).replace(',', '.').strip('.') or 0)
def rec(p, **k):
    r = {'s': p['sku'], 'n': re.sub(r'\s+', ' ', p['name']), 'p': p['price'], 'q': None if p.get('q') is None else lvl(p['q']), 'u': p['slug'], 'a': p.get('art') or '', **({'i': 1} if p.get('ph') else {})}
    r.update({a: b for a, b in k.items() if b not in (None, '', 0)}); return r
def sp(p): return {a.strip(): str(b) for a, b in p.get('sp') or []}
def spread(L, n):  # n товаров равномерно по цене, сначала те, что в наличии
    a = sorted([p for p in L if p.get('q')], key=lambda p: p['price']); b = sorted([p for p in L if not p.get('q')], key=lambda p: p['price'])
    t = lambda x, m: x if len(x) <= m else [x[int(i * (len(x) - 1) / max(1, m - 1))] for i in range(m)]
    a = t(a, n); return a + (t(b, n - len(a)) if len(a) < n else [])
def lenta(P, A):
    S = []; B = []
    for p in P:
        n = p['name']
        if not p.get('q') or not p['sku'].startswith('RS-'): continue
        if re.match(r'Лента светодиодная', n) and p.get('unit', '').startswith('упак. 5'):
            s = sp(p); v = 24 if re.search(r'24\s*[VВ]', n) else 12 if re.search(r'12\s*[VВB]', n) else 0; w = F(s.get('Потребляемая мощность 1 метра', 0)); ip = re.search(r'IP(\d\d)', n)
            c = 'r' if 'RGB' in n else ''
            if not c:
                m = re.search(r'(\d{4})(?:-\d{4})?\s*К', n) or re.search(r'(\d{4})', s.get('Цветовая температура', '')); t = int(m[1]) if m else 0
                if re.search('красн|зел|син|фиолет', n) or not t or re.search(r'\d{4}-\d{4}\s*К', n) or re.search(r'35\d\d[GRBY]\d', n): continue
                c = '3' if t < 3600 else '4' if t < 5000 else '6'
            if v and w and ip: S.append(rec(p, v=v, w=w, c=c, ip=int(ip[1]), wd=F(s.get('Ширина', 0)), lm=(lambda x: x / 5 if x > 150 * w else x)(F(s.get('Световой поток 1 метра', 0)))))
        elif re.match(r'(Блок питания для светодиод|Драйвер для светодиодной ленты|Блок питания LP-LED)', n):
            s = sp(p); m = re.search(r'(\d+)Вт', n) or re.search(r'LED (\d+)W', n) or re.search(r'-P(\d+)-', n); v = 24 if re.search(r'24\s*[VВ]', n) else 12; ip = re.search(r'IP(\d\d)', n)
            if m and ip: B.append(rec(p, v=v, w=int(m[1]), ip=int(ip[1])))
        elif re.match(r'Блок питания (24|12)В DR-\d+W', n):  # на DIN-рейку
            s = sp(p); i = F(s.get('Номинальный выходной ток 1', 0)); v = int(n[13:15])
            if i: B.append(rec(p, v=v, w=round(i * v), ip=20, din=1))
    K = {'pn': '1009609', 'df': '1023117', 'pc': '1009708', 'cl': '1023094', 'pv': 'ALM006S-2M', 'pvc': 'ALM006EC', 'rc': '1007957'}
    W = [x for x in ({**rec(p), 'mm': m} for m, a in ((.75, '1945414'), (1.5, '1945480'), (2.5, '1945482')) for p in A.get(a, [])[:1])]
    return {'S': S, 'B': B, 'K': {k: rec(A[a][0]) for k, a in K.items() if a in A}, 'W': W}
def bulbs(P):
    O = {}
    for p in P:
        if p.get('cat') != 'Лампы' or (p.get('q') or 0) < 20 or not re.search('светодиод', p['name'], re.I): continue
        s = sp(p); so = s.get('Цоколь', '').replace('Е', 'E'); t = F(re.sub(r'\D.*', '', s.get('Цветовая температура', '') or '0')); lm = F(re.sub(r'\s*лм.*', '', s.get('Световой поток') or s.get('Номинальный световой поток') or '0')); w = re.search(r'([\d.]+)\s*Вт', p['name'])
        if so not in ('E27', 'E14', 'GU10', 'GX53', 'GU5.3', 'G9') or not w or not 2600 < t < 6600 or not 40 < lm / float(w[1]) < 140 or re.search('филамент|свеча на ветру|фито|низковольт|12В|T8|зерк', p['name'], re.I): continue
        O.setdefault(so + ('3' if t < 3600 else '4' if t < 5000 else '6'), []).append(rec(p, lm=lm, w=float(w[1])))
    for k, L in O.items():  # по одной самой дешёвой лампе на каждую ступень яркости
        b = {}
        for r in sorted(L, key=lambda r: r['p']): b.setdefault(round(r['lm'] / 150), r)
        O[k] = sorted(b.values(), key=lambda r: r['lm'])
    return O
def trek(P, A):
    g = lambda *a: next((rec(p) for x in a for p in A.get(x, []) if 'PTR/R' not in p['name']), None)
    K = {'b': {'t2': g('5010710'), 't1': g('5026322'), 'i': g('5010758', '5010741'), 'l': g('5010833')}, 'w': {'t2': g('5010727'), 't1': g('5026346'), 'i': g('5010765'), 'l': g('5010840')}, 'h': g('5014756')}
    H = []
    for p in P:
        n = p['name']
        if not p['sku'].startswith('RS-') or not p.get('q') or not re.search(r'трековый', n) or re.search('подвес|3ф|трехфаз|магнит', n, re.I) or not re.search(r'JazzWay|Эра|IN HOME', n): continue
        s = sp(p); so = re.search(r'GU10|GX53|GU5\.3', n); lm = 0 if so else F(re.sub(r'\s*лм.*', '', s.get('Световой поток', '0'))); w = re.search(r'(\d+)Вт', n); t = re.search(r'(\d{4})\s*К', n); an = F(re.sub(r'\D.*', '', s.get('Угол распределения светового потока', '') or '0')) or (24 if '24град' in n else 60 if '60град' in n else 0)
        if not so and not lm: continue
        H.append(rec(p, c='w' if re.search(r'бел\.|WH', n) else 'b', so=so[0] if so else '', lm=lm, w=int(w[1]) if w else 0, k=('3' if int(t[1]) < 3600 else '4' if int(t[1]) < 5000 else '6') if t and not so else '', an=an))
    return {'K': K, 'H': H, 'L': bulbs(P)}
def svet(P):
    G = {'l': [], 'n': [], 's': [], 'p': []}
    for p in P:
        c = p.get('cat'); u = p.get('sub', ''); n = p['name']
        if not p.get('ph') or not p.get('price'): continue
        if c == 'Люстры' and u in ('Люстры подвесные', 'Люстры потолочные'): k = 'l'
        elif c == 'Потолочные светильники и споты':
            if re.search(r'595[хx]595|600х600|PPL 595', n, re.I) and re.search('светодиод', n, re.I): k = 'p'
            elif u == 'Потолочные светильники': k = 'n'
            elif u == 'Встраиваемые светильники' or re.search(r'встраив.*(кругл|квадрат|круг|DL|спот)|даунлайт', n, re.I): k = 's'
            else: continue
        else: continue
        if re.search(r'аварийн|взрывозащ|пром|ЖКХ|трек|уличн|без драйвера|профил', n, re.I): continue
        s = sp(p); so = (s.get('Цоколь') or s.get('Цоколь (патрон) лампы') or '').replace('Е', 'E').strip(); led = so == 'LED' or 'встроенный' in s.get('Лампы в комплекте', '') or (p['sku'].startswith('RS-') and 'светодиодн' in n)
        lm = F(re.sub(r'\s*лм.*', '', s.get('Световой поток, лм') or s.get('Световой поток') or s.get('Номинальный световой поток') or '0')); t = F(re.sub(r'\D.*', '', s.get('Цветовая температура, К') or s.get('Цветовая температура') or '0')); cnt = int(F(s.get('Количество ламп', 0)) or 1); w = F(s.get('Суммарная мощность, Вт', 0) or s.get('Максимальная мощность', 0)); mw = F(s.get('Мощность лампы, Вт', 0))
        d = F(s.get('Диаметр, см') or s.get('Ширина, см') or 0) or F(s.get('Диаметр') or s.get('Ширина') or 0) / 10; h = F(s.get('Высота, см') or 0) or F(s.get('Высота/глубина') or 0) / 10; ip = re.search(r'(\d\d)', s.get('Защита') or s.get('Степень защиты IP') or '')
        if led:
            if not 200 <= lm <= 30000 or (w and not 35 <= lm / w <= 190): continue
            e = {'lm': lm, 'w': w, 'k': ('3' if t < 3600 else '4' if t < 5000 else '6') if t else ''}
        else:
            if so not in ('E27', 'E14', 'GU10', 'GX53', 'GU5.3', 'G9') or cnt > 24: continue
            e = {'so': so, 'c': cnt, 'mw': mw}
        G[k].append((p, {**e, 'd': round(d) if d < 250 else 0, 'h': round(h) if h < 300 else 0, 'ip': int(ip[1]) if ip else 20}))
    X = {k: {id(p): e for p, e in L} for k, L in G.items()}
    return {'F': {k: [rec(p, **X[k][id(p)]) for p in spread([p for p, _ in L], {'l': 220, 'n': 160, 's': 160, 'p': 60}[k])] for k, L in G.items()}, 'L': bulbs(P)}
MT = {'sofa': ('Диваны', r''), 'bed2': ('Кровати', r'двуспальн'), 'bed15': ('Кровати', r'полутор'), 'bed1': ('Кровати', r'односпальн'), 'arm': ('Кресла и пуфы', r'^Кресла( с пуфом)?$'), 'oarm': ('Кресла и пуфы', r'компьют|офис|геймер|игров|руковод|персонал'),
 'din': ('Столы', r'обеденн'), 'cof': ('Столы', r'журнальн'), 'desk': ('Столы', r'письменн|компьютерн|учебн'), 'chair': ('Стулья и табуреты', r'^Стулья$'), 'ward': ('Шкафы и стеллажи', r'^Шкаф(?!.*навес)'), 'rack': ('Шкафы и стеллажи', r'^Стеллаж'), 'chest': ('Тумбы и комоды', r'^Комод'), 'nst': ('Тумбы и комоды', r'^Тумбочки'), 'tv': ('Тумбы и комоды', r'под ТВ')}
DP = {'ward': 58, 'rack': 35, 'chest': 45, 'nst': 40, 'tv': 45}  # обычная глубина, если поставщик её не указал
def mebel(P):
    G = {k: [] for k in MT}; X = {}
    for p in P:
        for k, (c, r) in MT.items():
            if p.get('cat') == c and re.search(r, p.get('sub', '')) and p.get('ph') and p.get('price'):
                s = sp(p); g = lambda *a: next((F(s[x]) for x in a if s.get(x) and F(s[x])), 0); h = g('Высота, см'); a = g('Ширина, см'); b = g('Глубина, см', 'Длина, см'); r_ = g('Диаметр, см')
                if r_ and not (a and b): a = b = r_
                e = 0
                if k in DP and a and not g('Глубина, см'): b = DP[k]; e = 1
                if not (a and b and h) or k == 'sofa' and a < 110: break
                if k in ('bed2', 'bed15', 'bed1'): a, b = sorted((a, b))           # ширина у изголовья, потом длина
                elif k not in ('arm', 'oarm', 'chair') and not e: b, a = sorted((a, b))      # вдоль стены длинная сторона
                if not (25 <= a <= 420 and 18 <= b <= 330 and 20 <= h <= 290): break
                G[k].append(p); X[p['sku']] = {'w': round(a), 'd': round(b), 'h': round(h), **({'e': 1} if e else {}), **({'r': 1} if r_ and a == b and k in ('din', 'cof') else {})}; break
    return {k: [rec(p, **X[p['sku']]) for p in spread(L, 90)] for k, L in G.items()}
def obogrev(P, A):
    K = []
    for p in P:
        n = p['name']; m = re.match(r'Греющий кабель (внутрь трубы|на трубу).*?(\d+) Вт/м, (\d+) м', n)
        if m and p.get('cat') == 'Обогрев труб': K.append(rec(p, in_=1 if m[1][0] == 'в' else 0, w=int(m[2]), l=int(m[3]), b=re.sub(r'^(Ice Free) Ice Free', r'\1', re.sub(r'^.*?(?:трубы|\(снаружи\)) ', '', n).split(',')[0]), ne=1 if 'без экрана' in n else 0)); continue
        m = re.match(r'Кабель греющий саморег\..*?\(комплект (для труб|в трубу)\).*?\((\d+)м/(\d+)Вт\)', n)
        if m and p.get('q'): K.append(rec(p, in_=1 if m[1][0] == 'в' else 0, w=round(int(m[3]) / int(m[2])), l=int(m[2]), b='Rexant ECO Line' if m[1][0] == 'в' else 'Rexant Extra Line'))
    E = {'av': 'MAD22-5-016-C-30', 'tr': '51-0821', 'fo': '09-4352'}
    return {'K': K, 'E': {k: rec(A[a][0]) for k, a in E.items() if a in A}}
PAGES = {  # адрес: (файл, заголовок, title, description, вступление)
 'konstruktor-lenty': ('lenta', 'Конструктор светодиодной ленты', 'Расчёт светодиодной ленты: блок питания, профиль, провод | ALIPO', 'Укажите размеры и яркость. Сайт рассчитает метраж ленты, мощность блока питания, профиль и провод, начертит схему и посчитает сумму.', 'Укажите, где пойдёт лента. Сайт посчитает метраж, блок питания, профиль и провод, нарисует схему и соберёт список с ценами.'),
 'konstruktor-treka': ('trek', 'Конструктор трекового света', 'Конструктор трековых светильников: расчёт трека и светильников | ALIPO', 'Выберите форму и длину трека. Сайт подберёт шинопровод, соединители, светильники и лампы, проверит яркость и посчитает сумму.', 'Выберите форму трека и размеры комнаты. Сайт соберёт трек из деталей, посчитает, сколько нужно светильников, и покажет сумму.'),
 'raschet-osveshcheniya': ('svet', 'Расчёт освещения комнаты', 'Расчёт освещения комнаты по площади: люмены и светильники | ALIPO', 'Укажите размеры и назначение комнаты. Сайт посчитает люмены по норме, подберёт люстру или точечные светильники и покажет, где их поставить.', 'Укажите комнату. Сайт посчитает, сколько света нужно по норме, подберёт светильники и лампы и нарисует, где их поставить.'),
 'rasstanovka-mebeli': ('mebel', 'Расстановка мебели в комнате', 'Расстановка мебели в комнате онлайн: планировщик с размерами | ALIPO', 'Нарисуйте комнату и расставьте мебель в настоящих размерах. Сайт проверит проходы, двери и окна и посчитает сумму.', 'Задайте комнату и двигайте мебель в настоящих размерах. Сайт проверит, хватает ли проходов, и подберёт модели из каталога.'),
 'konstruktor-obogreva': ('obogrev', 'Конструктор обогрева труб', 'Расчёт греющего кабеля для трубы: мощность и длина | ALIPO', 'Укажите трубу, утеплитель и мороз. Сайт посчитает потери тепла, подберёт греющий кабель, автомат и утеплитель и покажет расход электричества.', 'Укажите трубу, утеплитель и мороз. Сайт посчитает потери тепла и подберёт греющий кабель нужной мощности и длины.')}
def build(P, root):
    A = {}
    for p in sorted(P, key=lambda p: -(p.get('q') or 0)): A.setdefault(p.get('art') or p['sku'], []).append(p)
    D = {'lenta': lenta(P, A), 'trek': trek(P, A), 'svet': svet(P), 'mebel': mebel(P), 'obogrev': obogrev(P, A)}
    rd = lambda f: open(os.path.join(root, 'tools', f), encoding='utf-8').read(); core = rd('calc_core.html'); O = {}
    for u, (k, h, t, d, i) in PAGES.items(): O[u] = (h, t, d, i, core.replace('/*DATA*/', json.dumps(D[k], ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')).replace('<!--PAGE-->', rd(f'calc_{k}.html')))
    print('конструкторы:', {k: len(json.dumps(v, ensure_ascii=False)) // 1024 for k, v in D.items()}, 'КБ'); return O

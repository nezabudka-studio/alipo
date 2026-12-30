# Конструктор розеток и выключателей /konstruktor-rozetok/: серии, цвета, механизмы и рамки из каталога Русского Света.
# Вызывается из build_pages.py на каждой сборке, поэтому цены и наличие свежие. Страница: tools/konstruktor.html, вместо /*DATA*/ подставляются данные.
import collections, json, os, re
# серия в каталоге: (адрес, название, производитель, где в артикуле код цвета)
SER = {'AtlasDesign': ('atlas', 'AtlasDesign', 'Systeme Electric', r'^ATN(00[01]\d)'), 'GLOSSA': ('glossa', 'Glossa', 'Systeme Electric', r'^GSL(00[01]\d)'),
       'ArtGallery': ('artgallery', 'ArtGallery', 'Systeme Electric', r'^GAL(00[01]\d)'), 'BRITE': ('brite', 'Brite', 'IEK', r'-(K\d\d)$'),
       'Pixel': ('pixel', 'Pixel', 'Tokov Electric', r'-(C\d\d)$'), 'ЭПИКА': ('epika', 'Эпика', 'EKF', r'^UP1-(?:F[A-Z]|SW|SO|T[A-Z]|[A-Z]{2,3}?)([A-Z])-'),
       'OSEN|/ОСЕНЬ': ('osen', 'Osen', 'Lezard', r'^743-(\d\d)'), 'SKANDY/Сканди': ('skandy', 'Skandy', 'IEK', r'-(K\d\d)$'), 'Avanti': ('avanti', 'Avanti', 'DKC', r'^(44\d\d)')}
COL = [('арктич', 'Белый', '#FAFAF7'), ('белое облако', 'Белое облако', '#F7F7F4'), ('черный матов', 'Чёрный матовый', '#232323'), ('черн. бархат', 'Чёрный бархат', '#262626'), ('сер. матов', 'Серый матовый', '#8D8F91'),
       ('темн. бронза', 'Тёмная бронза', '#5A4634'), ('дерево дуб', 'Дуб', '#B98F5E'), ('аквамарин', 'Аквамарин', '#8FB5B2'), ('базальт', 'Базальт', '#5B5E60'), ('лотос', 'Лотос', '#E9DDD5'), ('песочн', 'Песочный', '#CDBFA6'),
       ('изумруд', 'Изумруд', '#1F4D43'), ('грифель', 'Грифель', '#4A4D52'), ('жемчуж', 'Жемчуг', '#E4E0D8'), ('шампань', 'Шампань', '#D8C7A5'), ('мокко', 'Мокко', '#6B5344'), ('карбон', 'Карбон', '#2D2F31'),
       ('маренго', 'Маренго', '#4C5866'), ('графит', 'Графит', '#4B4C4F'), ('антрацит', 'Антрацит', '#3B3D40'), ('титан', 'Титан', '#A9A39A'), ('платина', 'Платина', '#C9C7C1'), ('перламутр', 'Перламутр', '#ECE6DC'),
       ('сталь', 'Сталь', '#9FA3A6'), ('алюм', 'Алюминий', '#BFC2C4'), ('айс', 'Айс', '#EEF3F5'), ('сл. кость', 'Слоновая кость', '#F0E7CF'), ('крем', 'Кремовый', '#F1E8D3'), ('беж', 'Бежевый', '#E6D8BD'), ('черн', 'Чёрный', '#1F1F1F'), ('бел', 'Белый', '#FFFFFF')]
# что в наборе: код, правило по названию (строчными), что исключить
BAD = r'в сборе|модульная|\bоп\b|ip44|ip54|ip55|aqua|profi|самовозврат|жалюзи|карточ|кнопк|2-п\.|32а|вертикал|стекло|металл|блок '
FN = [('sock', r'^розетка(?!.*usb).*(с заземл|заземл\. |2p\+e)', r'крышк|без заземл|\b[2-6]-м\b|hdmi|usb'), ('sockc', r'^розетка(?!.*usb).*(с заземл|заземл\. |2p\+e).*крышк|^розетка.*крышк.*(заземл|2p\+e)', r'без заземл|\b[2-6]-м\b'),
      ('socku', r'^розетка.*16а.*usb', r'без заземл'), ('usb', r'usb', r'16а|накладк|заглушк|адаптер'), ('tv', r'^розетка.*(\btv\b|телевиз|антенн)', r'\bsat\b|\br\b|fm|проходн|rj|оконечн.*\+|\bhdmi'),
      ('lan', r'^розетка.*(rj-?45|компьют|информац)', r'\b2-м\b|2хrj|2xrj|\+|rj-?1[12]|двойн|телеф|2 ?порт'),
      ('sw1', r'^выключатель 1-кл', r'подсвет|индик|проходн'), ('sw1l', r'^выключатель 1-кл.*(подсвет|индик)', r'проходн'), ('sw2', r'^выключатель 2-кл', r'подсвет|индик|проходн'), ('sw2l', r'^выключатель 2-кл.*(подсвет|индик)', r'проходн'),
      ('sw3', r'^выключатель 3-кл', r'подсвет|индик'), ('ps1', r'^(переключатель( проходной)?|выключатель проходной) 1-кл', r'подсвет|индик'), ('ps2', r'^(переключатель( проходной)?|выключатель проходной) 2-кл', r'подсвет|индик'),
      ('sw3l', r'^выключатель 3-кл.*(подсвет|индик)', r'проходн'), ('ps1l', r'^(переключатель( проходной)?|выключатель проходной) 1-кл.*(подсвет|индик)', r'^$'), ('ps2l', r'^(переключатель( проходной)?|выключатель проходной) 2-кл.*(подсвет|индик)', r'^$'),
      ('px1', r'^(пере|вы)ключатель перекрест(?!.*2-кл)', r'подсвет|индик'), ('px2', r'^(пере|вы)ключатель перекрест.*2-кл', r'подсвет|индик'),
      ('dim', r'диммер|светорег', r'накладк'), ('term', r'термостат|терморегулятор', r'din|накладк|обогрев')]
lvl = lambda q: max(x for x in (0, 1, 3, 5, 10, 20, 50, 100, 300) if x <= max(0, q or 0))  # точное число на складе не показываем
def rec(p, **k): return {'s': p['sku'], 'n': re.sub(r'\s+', ' ', p['name']), 'p': p['price'], 'q': lvl(p.get('q')), 'u': p['slug'], 'a': p.get('art') or '', **({'i': 1} if p.get('ph') else {}), **k}
def best(L): return min(L, key=lambda p: ((p.get('q') or 0) < 10, (p.get('q') or 0) < 1, p['price']))
def data(P):
    G = collections.defaultdict(lambda: collections.defaultdict(list)); box = {}; solo = []
    for p in P:
        if not p.get('rs') and not p['sku'].startswith('RS-'): continue
        n = p['name'].lower().replace('ё', 'е')
        if re.search(r'^коробка установочная.*68.*x?х?4[25]', n) and not re.search(r'настен|уп\.|бетон', n): box.setdefault('gk' if re.search('полых|г/к|гипсок', n) else 'st', []).append(p)
        if re.match(r'термостат механический.*r70xt', n): solo.append(p)
        s = SER.get(p.get('col'))
        if not s: continue
        m = re.search(s[3], p.get('art', ''))
        if not m: continue
        g = G[s[0], m[1]]
        if n.startswith('рамка'):
            k = re.search(r'\b(\d)-м', n)
            if k and '1' <= k[1] <= '5' and not re.search(r'вертикал|ip44|стекло|металл|дерев(?!о дуб)|кругл|встраив|наклад|in-liner|подсвет', n): g['f' + k[1]].append(p)
            continue
        own = bool(re.search(r'моноблочн|16а.*в сборе', n)) and 'термостат' in n  # цельный термостат: рамка не нужна
        for f, yes, no in FN:
            if re.search(yes, n) and not re.search(no, n) and (own or f == 'term' or not re.search(BAD, n)): g['termo' if own and f == 'term' else f].append(p); break
    S = {}
    for (sid, c), g in G.items():
        F = {k: best(v) for k, v in g.items()}; live = lambda k: k in F and (F[k].get('q') or 0) > 0
        if not (all(live(k) for k in ('sock', 'sw1', 'sw2')) or (live('sock') and (live('sw1l') or live('sw1')) and (live('sw2l') or live('sw2')))) or sum(live(f'f{i}') for i in range(1, 6)) < 3 or not live('f1'): continue
        it = {k: rec(p) for k, p in F.items() if live(k)}
        if 'term' not in it and 'termo' in it: it['term'] = {**it['termo'], 'o': 1}
        it.pop('termo', None)
        w = next((F[k]['name'].lower().replace('ё', 'е') for k in ('sw1', 'sw1l', 'sock')if k in F), ''); cn = next(((t, h) for a, t, h in COL if a in w), None)
        if not cn: print('конструктор: цвет не распознан', sid, c, w); continue
        v = next(v for v in SER.values() if v[0] == sid); S.setdefault(sid, {'id': sid, 'n': v[1], 'b': v[2], 'c': []})['c'].append({'id': c.lower(), 'n': cn[0], 'h': cn[1], 't': it})
    order = [v[0] for v in SER.values()]; L = sorted(S.values(), key=lambda s: order.index(s['id']))
    for s in L: s['c'].sort(key=lambda c: (c['n'] not in ('Белый', 'Белое облако'), c['id']))
    ok = lambda X: best([p for p in X if (p.get('q') or 0) >= 100] or X)
    return {'s': L, 'box': {k: rec(ok(v)) for k, v in box.items()}, 'solo': rec(best(solo), o=1) if solo else None}
def build(P, root):
    D = data(P); n = sum(len(s['c']) for s in D['s'])
    if len(D['s']) < 3 or not D['box']: print('конструктор: мало данных, страница не собрана', len(D['s'])); return None
    print('конструктор: серий', len(D['s']), 'цветов', n)
    t = open(os.path.join(root, 'tools', 'konstruktor.html'), encoding='utf-8').read()
    return t.replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')), D

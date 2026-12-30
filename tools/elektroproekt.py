# Раздел «Соберите электропроект сами» /elektroproekt/: комнаты и техника -> линии, кабель, автоматы, щит, список с ценами.
# Цены и наличие берутся из каталога на каждой сборке. Правила подбора — в tools/elektroproekt.html (переменная RULES в комментарии).
import json, os, re
ART = {  # что нужно: артикулы производителя по порядку предпочтения
 'k15': ['УТ000028397', '1503040101', 'УТ000028390'], 'k25': ['УТ000028398', '1503050101', 'УТ000028391'], 'k6': ['УТ000028400', '1503070101', 'УТ000028393'], 'k525': ['УТ000028408', '1505050101'],
 'uz': ['MOP20-1-C-G', 'MOP20-1-C'], 'ub1': ['MOP20-1-B'], 'ub4': ['MOP20-4-B'], 'rn': ['MRV-63A', 'MRVA-63A'], 'dp1': ['KA-DP10-1-063', 'afdd-2-63-pro'], 'dp3': ['afdd-4-63-pro'], 'sm': ['Rbz-054962', 'Rbz-054973'],  # защита, tools/plan_prot.js
 'a10': ['MVA20-1-010-C', 'mcb4729-1-10C'], 'd10': ['MAD22-5-010-C-30'], 'd16': ['MAD22-5-016-C-30'], 'd25': ['MAD22-5-025-C-30'], 'd32': ['MAD22-5-032-C-30'], 'd416': ['MAD22-6-016-C-30'],
 **{f'v1{a}': [f'MVA20-2-0{a}-C'] for a in (25, 32, 40, 50, 63)}, **{f'v3{a}': [f'MVA20-3-0{a}-C'] for a in (16, 20, 25, 32, 40, 50, 63)},
 **{f'n{m}': [f'MKP12-N-{m}-41-G', f'MKP12-N-{m}-40-10', f'MKP12-N-{m}-40-05', f'TF5-KP12-N-{m}-41-K01-K03'] for m in (12, 18, 24, 36, 54)}, **{f'w{m}': [f'MKP12-V-{m}-41-G', f'MKP12-V-{m}-40-10', f'MKP12-V-{m}-40-05', f'TF5-KP12-V-{m}-41-K01-K03'] for m in (12, 18, 24, 36, 54)}}
RX = {'k15': r'^кабель.*ввгнг\(а\)-ls 3х1\.5', 'k25': r'^кабель.*ввгнг\(а\)-ls 3х2\.5', 'k6': r'^кабель.*ввг-?п?нг\(а\)-ls 3х6 ', 'k525': r'^кабель.*ввгнг\(а\)-ls 5х2\.5'}
CHECK = {'uz': r'опс1-c 1[pр]', 'ub1': r'опс1-b 1p', 'ub4': r'опс1-b 4p', 'rn': r'реле напряжения.*63а', 'dp1': r'уздп.*1p\+n 63а', 'dp3': r'уздп.*3p\+n 63а', 'sm': r'автономный', 'a10': r'1п c 10а', 'd10': r'c 10а 30ма', 'd16': r'c 16а 30ма тип a', 'd25': r'c 25а 30ма тип a', 'd32': r'c 32а 30ма тип a', 'd416': r'4п.*c 16а 30ма', **RX}  # защита от чужого артикула
from konstruktor import lvl
KNX = ['10002', '10005', '11001', '11002', '11003', '11004', '12001', '12002', '18002', '18003', '18005', '19001', '30002', '30006', '30013', '40001', '40002', '40006']  # приборы для tools/plan_knx.js
def mats(P):  # нагревательные маты 150 Вт/м² по возрастанию площади (TOKOV ELECTRIC, без терморегулятора)
    L = []
    for p in P:
        m = re.search(r'^Комплект "Теплый пол" \(мат\) 150Вт/кв\.м ([\d.]+)кв\.м TOKOV', p['name'])
        if m: L.append({'s': p['sku'], 'n': re.sub(r'\s+', ' ', p['name']), 'p': p['price'], 'q': lvl(p.get('q')), 'u': p['slug'], 'a': p.get('art') or '', 'm': float(m[1])})
    return sorted(L, key=lambda x: x['m'])
def build(P, root):
    A = {}
    for p in P:
        if p['sku'].startswith('RS-'): A.setdefault(p.get('art', ''), p)
    D = {}; bad = []
    for k, arts in ART.items():
        need = 100 if k[0] == 'k' else 3; ok = lambda p: k not in CHECK or re.search(CHECK[k], p['name'].lower().replace('ё', 'е'))
        L = [A[a] for a in arts if a in A and ok(A[a])]
        if k in RX: L += sorted((p for p in P if p.get('unit') == 'м' and re.search(RX[k], p['name'].lower())), key=lambda p: p['price'])
        p = next((p for p in L if (p.get('q') or 0) >= need), None) or (L[0] if L else None)
        if not p: bad.append(k); continue
        D[k] = {'s': p['sku'], 'n': re.sub(r'\s+', ' ', p['name']), 'p': p['price'], 'q': lvl(p.get('q')), 'u': p['slug'], 'a': p.get('art') or ''}
    print('электропроект: позиций', len(D), 'нет:', bad)
    if any(k in bad for k in ('k15', 'k25', 'k6', 'k525', 'a10', 'd16', 'd32', 'd416')): return None  # без основы список был бы неполным
    t = open(os.path.join(root, 'tools', 'elektroproekt.html'), encoding='utf-8').read(); css = re.search(r'<style>.*?</style>', open(os.path.join(root, 'tools', 'konstruktor.html'), encoding='utf-8').read(), re.S)[0]
    D2 = {**D, '_mat': mats(P), '_knx': {p['sku'][3:]: {'s': p['sku'], 'n': re.sub(r'\s+', ' ', p['name']), 'p': p['price'], 'q': None if p.get('q') is None else lvl(p['q']), 'u': p['slug'], 'a': p.get('art') or ''} for p in P if p['sku'].startswith('ME-') and p['sku'][3:] in KNX}}
    return css + t.replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')), D2

def plan(root, D, K=None):  # доска для плана: комнаты и техника те же, что в электропроекте
    e = open(os.path.join(root, 'tools', 'elektroproekt.html'), encoding='utf-8').read(); t = open(os.path.join(root, 'tools', 'plan.html'), encoding='utf-8').read()
    qt = '\n'.join(re.search(r'^const %s=.*?\};$' % k if k == 'Q' else r'^const %s=.*?\};' % k, e, re.M)[0] for k in 'QT')
    calc = re.search(r'/\* РАСЧЁТ.*?\*/\n(.*?)/\* КОНЕЦ РАСЧЁТА \*/', e, re.S)[1]; D = dict(D); M = D.pop('_mat', []); X = D.pop('_knx', {})
    s = next((c['t'] for x in (K or {}).get('s', []) if x['id'] == 'atlas' for c in x['c'] if c['n'] == 'Белый'), {})  # розетки для спецификации: белый AtlasDesign
    D.update({k: s[k] for k in ('sock', 'sw1', 'sw2', 'sw3', 'f1', 'f2', 'f3', 'f4', 'f5') if k in s})
    if (K or {}).get('box', {}).get('st'): D['box'] = K['box']['st']
    if (K or {}).get('box', {}).get('gk'): D['boxg'] = K['box']['gk']
    if (K or {}).get('solo'): D['term'] = K['solo']
    D = {k: {x: v.get(x, '') for x in 'snpqua'} for k, v in D.items()}; D['mat'] = M
    if len(X) == len(KNX): D['knx'] = X
    js = open(os.path.join(root, 'tools', 'plan_sheets.js'), encoding='utf-8').read() + ''.join(open(os.path.join(root, 'tools', f), encoding='utf-8').read() for f in ('plan_prot.js', 'plan_knx.js'))
    return t.replace('/*QT*/', qt).replace('/*SHEETS*/', js.replace('/*CALC*/', calc).replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))

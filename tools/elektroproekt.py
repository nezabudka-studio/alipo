# Раздел «Соберите электропроект сами» /elektroproekt/: комнаты и техника -> линии, кабель, автоматы, щит, список с ценами.
# Цены и наличие берутся из каталога на каждой сборке. Правила подбора — в tools/elektroproekt.html (переменная RULES в комментарии).
import santeh, json, os, re
ART = {  # что нужно: артикулы производителя по порядку предпочтения
 'k15': ['УТ000028397', '1503040101', 'УТ000028390'], 'k25': ['УТ000028398', '1503050101', 'УТ000028391'], 'k6': ['УТ000028400', '1503070101', 'УТ000028393'], 'k525': ['УТ000028408', '1505050101'],
 # сборка щита, tools/plan_prot.js
 'n72': ['TKE-PZ-MRB-72-IP31', 'mb21-72'], 'w72': ['TKE-PZ-WMRB-72-IP31', 'mb11-72'],
 'x27': ['sn0-2x7', 'TKE-DBTB-100-2-7/L+PEN', '32015DEK', 'YND10-2-07-100'], 'x47': ['TKE-DBTB-100-4-7/3L+PEN', '32017DEK', 'YND10-4-07-100'], 'x411': ['cm411-rus', '32018DEK', 'YND10-4-11-125'], 'x415': ['TKE-DBTB-125-4-15/3L+PEN', 'cm415-rus', '32019DEK'], 'x211': ['sn0-2x11', 'cm211-rus', 'YND10-2-11-050'], 'e6': ['UGN11-012-006-100-G', '71099', '108913'], 'e10': ['TKE-NSVI-10-12-C13/50', 'nhvi-10.0-12'], 'e16': ['71093', 'nhvi-16.0-12'], 'stp': ['350579', '350578', 'YXD12'], 'zag': ['YZM10-12-K01', 'YZM10-12'], 'tie': ['278219', '57-0101', '84811'], 'p6K': ['000011523', '0501070401'], 'p6C': ['000011521', '0501070501'], 'p6G': ['000011522', '0501070301'], 'p6B': ['000011524', '0501070101'], 'p6W': ['000011520', '0501070201'], 'p10K': ['00-00029629', '0501080401'], 'p10C': ['00-00029627', '0501080501'], 'p10G': ['00-00029628', '0501080301'], 'p10B': ['00-00029630', '0501080101'], 'p10W': ['00-00028117', '0501080201'], 'p16K': ['00-00029633', '0501090401'], 'p16C': ['00-00029631', '0501090501'], 'p16G': ['00-00029632', '0501090301'], 'p16B': ['00-00029634', '0501090101'], 'p16W': ['00-00028118', '0501090201'],
 # разводка по комнатам и щит KNX
 'h16a': ['TKE-TG/P-16-C06/10', 'CTG20-16-K41-010I'], 'h16b': ['11601(20)'], 'h16c': ['11601(50)', 'TKE-TG/P-16-C06/50'], 'h16d': ['11601(100)', 'ГФ-0101716-100', 'TKE-TG/P-16-C06/100'], 'h20a': ['TKE-TG/P-20-C06/10', 'CTG20-20-K41-010I'], 'h20b': ['12001(20)'], 'h20c': ['12001(50)', 'TKE-TG/P-20-C06/50'], 'h20d': ['12001(100)', 'ГФ-0101720-100', 'TKE-TG/P-20-C06/100'], 'h25a': ['TKE-TG/P-25-C06/10'], 'h25b': ['12501(20)'], 'h25c': ['12501', 'TKE-TG/P-25-C06/50'], 'cl16': ['К01116', 'АТ-50116-100', '51016'], 'cl20': ['К01120', 'АТ-50120-100', '51020'], 'cl25': ['К01125', 'АТ-50125-100', '51025'], 'jb': ['10159', 'КР1105'], 'jbg': ['10161', 'IMT35161'], 'c3': ['5051003', 'plc-smk-2273-243'], 'c5': ['5051188'], 'p2K': ['000011512', '0501050401'], 'p2C': ['000011510', '0501050501'], 'p2G': ['000011511', '0501050301'], 'e2': ['TKE-NSVI-2.5-12-C08/100'],
 'uz': ['MOP20-1-C-G', 'MOP20-1-C'], 'ub1': ['MOP20-1-B'], 'ub4': ['MOP20-4-B'], 'rn': ['MRV-63A', 'MRVA-63A'], 'dp1': ['KA-DP10-1-063', 'afdd-2-63-pro'], 'dp3': ['afdd-4-63-pro'], 'sm': ['Rbz-054962', 'Rbz-054973'],  # защита, tools/plan_prot.js
 'a10': ['MVA20-1-010-C', 'mcb4729-1-10C'], 'd10': ['MAD22-5-010-C-30'], 'd16': ['MAD22-5-016-C-30'], 'd25': ['MAD22-5-025-C-30'], 'd32': ['MAD22-5-032-C-30'], 'd416': ['MAD22-6-016-C-30'],
 **{f'v1{a}': [f'MVA20-2-0{a}-C'] for a in (25, 32, 40, 50, 63)}, **{f'v3{a}': [f'MVA20-3-0{a}-C'] for a in (16, 20, 25, 32, 40, 50, 63)},
 **{f'n{m}': [f'MKP12-N-{m}-41-G', f'MKP12-N-{m}-40-10', f'MKP12-N-{m}-40-05', f'TF5-KP12-N-{m}-41-K01-K03'] for m in (12, 18, 24, 36, 54)}, **{f'w{m}': [f'MKP12-V-{m}-41-G', f'MKP12-V-{m}-40-10', f'MKP12-V-{m}-40-05', f'TF5-KP12-V-{m}-41-K01-K03'] for m in (12, 18, 24, 36, 54)}}
RX = {'k15': r'^кабель.*ввгнг\(а\)-ls 3х1\.5', 'k25': r'^кабель.*ввгнг\(а\)-ls 3х2\.5', 'k6': r'^кабель.*ввг-?п?нг\(а\)-ls 3х6 ', 'k525': r'^кабель.*ввгнг\(а\)-ls 5х2\.5'}
CHECK = {'h16a': r'труба гофр.*пвх.*d16мм.*уп\.10м', 'h16b': r'труба гофр.*пвх.*d16мм.*уп\.20м', 'h16c': r'труба гофр.*пвх.*d16мм.*уп\.50м', 'h16d': r'труба гофр.*пвх.*d16мм.*уп\.100м', 'cl16': r'держатель для труб.*d16мм', 'h20a': r'труба гофр.*пвх.*d20мм.*уп\.10м', 'h20b': r'труба гофр.*пвх.*d20мм.*уп\.20м', 'h20c': r'труба гофр.*пвх.*d20мм.*уп\.50м', 'h20d': r'труба гофр.*пвх.*d20мм.*уп\.100м', 'cl20': r'держатель для труб.*d20мм', 'h25a': r'труба гофр.*пвх.*d25мм.*уп\.10м', 'h25b': r'труба гофр.*пвх.*d25мм.*уп\.20м', 'h25c': r'труба гофр.*пвх.*d25мм.*уп\.50м', 'cl25': r'держатель для труб.*d25мм', 'jb': r'коробка.*100х40', 'jbg': r'коробка.*(гск|гипсокарт)', 'c3': r'2273-2[04]3.*уп\.100шт', 'c5': r'2273-245.*уп\.50шт', 'e2': r'2\.5-12.*уп\.100шт', 'p2K': r'пугвнг.*1х2\.5 (.*\s)?к\s', 'p2C': r'пугвнг.*1х2\.5 (.*\s)?с\s', 'p2G': r'пугвнг.*1х2\.5 (.*\s)?ж/з\s',
 'x27': r'2х7', 'x47': r'(4х7|4 группы по 7)', 'x411': r'4х11', 'x415': r'(4х15|4 группы по 15)', 'x211': r'2х11', 'e6': r'(6\.0|6)[-–]12.*уп\.100шт', 'e10': r'10(\.0)?-12.*уп\.50шт', 'e16': r'16(\.0)?-12.*уп\.50шт', 'stp': r'ограничитель.*din', 'zag': r'заглушка 12 мод', 'tie': r'х100 .*уп\.100шт', 'p6K': r'пугвнг.*1х6 (.*\s)?к\s', 'p6C': r'пугвнг.*1х6 (.*\s)?с\s', 'p6G': r'пугвнг.*1х6 (.*\s)?ж/з\s', 'p6B': r'пугвнг.*1х6 (.*\s)?ч\s', 'p6W': r'пугвнг.*1х6 (.*\s)?б\s', 'p10K': r'пугвнг.*1х10 (.*\s)?к\s', 'p10C': r'пугвнг.*1х10 (.*\s)?с\s', 'p10G': r'пугвнг.*1х10 (.*\s)?ж/з\s', 'p10B': r'пугвнг.*1х10 (.*\s)?ч\s', 'p10W': r'пугвнг.*1х10 (.*\s)?б\s', 'p16K': r'пугвнг.*1х16 (.*\s)?к\s', 'p16C': r'пугвнг.*1х16 (.*\s)?с\s', 'p16G': r'пугвнг.*1х16 (.*\s)?ж/з\s', 'p16B': r'пугвнг.*1х16 (.*\s)?ч\s', 'p16W': r'пугвнг.*1х16 (.*\s)?б\s',
 'uz': r'опс1-c 1[pр]', 'ub1': r'опс1-b 1p', 'ub4': r'опс1-b 4p', 'rn': r'реле напряжения.*63а', 'dp1': r'уздп.*1p\+n 63а', 'dp3': r'уздп.*3p\+n 63а', 'sm': r'автономный', 'a10': r'1п c 10а', 'd10': r'c 10а 30ма', 'd16': r'c 16а 30ма тип a', 'd25': r'c 25а 30ма тип a', 'd32': r'c 32а 30ма тип a', 'd416': r'4п.*c 16а 30ма', **RX}  # защита от чужого артикула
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
    D2 = {**D, '_mat': mats(P), '_wt': santeh.items(P, lvl), '_knx': {p['sku'][3:]: {'s': p['sku'], 'n': re.sub(r'\s+', ' ', p['name']), 'p': p['price'], 'q': None if p.get('q') is None else lvl(p['q']), 'u': p['slug'], 'a': p.get('art') or ''} for p in P if p['sku'].startswith('ME-') and p['sku'][3:] in KNX}}
    return css + t.replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')), D2

def plan(root, D, K=None, mode="e"):  # доска для плана: комнаты и техника те же, что в электропроекте
    e = open(os.path.join(root, 'tools', 'elektroproekt.html'), encoding='utf-8').read(); t = open(os.path.join(root, 'tools', 'plan.html'), encoding='utf-8').read()
    qt = '\n'.join(re.search(r'^const %s=.*?\};$' % k if k == 'Q' else r'^const %s=.*?\};' % k, e, re.M)[0] for k in 'QT')
    calc = re.search(r'/\* РАСЧЁТ.*?\*/\n(.*?)/\* КОНЕЦ РАСЧЁТА \*/', e, re.S)[1]; D = dict(D); M = D.pop('_mat', []); X = D.pop('_knx', {}); W = D.pop('_wt', {})
    s = next((c['t'] for x in (K or {}).get('s', []) if x['id'] == 'atlas' for c in x['c'] if c['n'] == 'Белый'), {})  # розетки для спецификации: белый AtlasDesign
    D.update({k: s[k] for k in ('sock', 'sw1', 'sw2', 'sw3', 'f1', 'f2', 'f3', 'f4', 'f5') if k in s})
    if (K or {}).get('box', {}).get('st'): D['box'] = K['box']['st']
    if (K or {}).get('box', {}).get('gk'): D['boxg'] = K['box']['gk']
    if (K or {}).get('solo'): D['term'] = K['solo']
    D = {k: {x: v.get(x, '') for x in 'snpqua'} for k, v in D.items()}; D['mat'] = M
    if W: D['wt'] = W
    if mode == 'w': t = t[:t.index('<div class="pf">')] + open(os.path.join(root, 'tools', 'santeh_text.html'), encoding='utf-8').read()
    if len(X) == len(KNX): D['knx'] = X
    js = open(os.path.join(root, 'tools', 'plan_sheets.js'), encoding='utf-8').read() + ''.join(open(os.path.join(root, 'tools', f), encoding='utf-8').read() for f in ('plan_prot.js', 'plan_knx.js', 'plan_water.js'))
    return t.replace('/*MODE*/', mode).replace('/*QT*/', qt).replace('/*SHEETS*/', js.replace('/*CALC*/', calc).replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))

# Статьи /stati/<slug>/: тексты в tools/articles/*.md (заголовок с полями, затем markdown). Цены и количества подставляются из каталога:
# {{heat:подраздел:Вт}} цена комплекта 10 м, {{rng:подраздел}} и {{med:подраздел}} цены смесителей, {{mat:материал}}, {{nolamp}}, {{item:артикул:текст}}, {{price:артикул}}.
# {{rngs:Раздел|Подраздел}} и {{meds:Раздел|Подраздел}} — цены любого раздела (подраздел можно не писать). Поле cards: «cat Раздел|Подраздел; Раздел» или «sku АРТ1; АРТ2».
# Проверка черновика: python tools/articles.py check файл.md
# Строка таблицы с товаром или ценой, которых больше нет в каталоге, выбрасывается.
import re, os, glob, html
E = lambda s: html.escape(str(s or ''), quote=True)

def load(root):
    L = []
    for f in sorted(glob.glob(os.path.join(root, 'tools', 'articles', '*.md'))):
        h, b = open(f, encoding='utf-8').read().replace('\r\n', '\n').split('\n\n', 1)
        d = dict(l.split(': ', 1) for l in h.split('\n')); d['slug'] = os.path.basename(f)[:-3]; d['cats'] = d['cats'].split('; '); d['body'] = b
        L.append(d)
    return L

def fill(text, P, rub, plural_pos):
    by = {p['sku']: p for p in P}
    def sub(c): return sorted(p['price'] for p in P if p['cat'] == 'Смесители' and p.get('sub') == c)
    def t(m):
        k, *a = m.group(1).split(':')
        if k == 'heat':
            r = [p['price'] for p in P if p.get('sub') == a[0] and f' {a[1]} Вт/м, 10 м' in p['name']]
            return f'{rub(r[0])} ₽' if r else '\0'
        if k == 'rng': v = sub(a[0]); return f'{rub(v[0])} – {rub(v[-1])} ₽' if v else '\0'
        if k == 'med': v = sub(a[0]); return f'{rub(round(v[len(v)//2], -2))} ₽' if v else '\0'
        if k in ('rngs', 'meds'):
            c, _, s_ = a[0].partition('|'); v = sorted(p['price'] for p in P if p['cat'] == c and (not s_ or p.get('sub') == s_))
            return '\0' if not v else f'{rub(v[0])} – {rub(v[-1])} ₽' if k == 'rngs' else f'{rub(round(v[len(v)//2], -2))} ₽'
        if k == 'mat': return plural_pos(sum(p['cat'] == 'Смесители' and p.get('mat') == a[0] for p in P))
        if k == 'nolamp':
            L = [p for p in P if p['cat'] == 'Люстры']; return f"{sum(dict(p.get('sp', [])).get('Лампы в комплекте') == 'без ламп' for p in L)} из {len(L)}"
        p = by.get(a[0])
        if not p: return '\0'
        return f"[{a[1]}](/p/{p['slug']}/)" if k == 'item' else f"{rub(p['price'])} ₽"
    out = re.sub(r'\{\{(.+?)\}\}', t, text)
    out = '\n'.join(l for l in out.split('\n') if '\0' not in l)
    assert '{{' not in out
    return out

def inline(s):
    s = E(s)
    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{m.group(2)}"' + (' target="_blank" rel="noopener nofollow"' if m.group(2).startswith('http') else '') + f'>{m.group(1)}</a>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<=\d) (?=\d{3}(?!\d))|(?<=\d) (?=(?:₽|м|мм|см|м²|Вт|лм|лк|К|°C|кВт)(?![а-яё]))', '\u00a0', s)  # число не отрывается от единицы
    return re.sub(r'^\*(.+)\*$', r'<small>\1</small>', s)

def render(text):
    out, faq, infaq = [], [], False
    for b in re.split(r'\n\s*\n', text.strip()):
        L = b.split('\n')
        if b.startswith('## '):
            infaq = b[3:] == 'Частые вопросы'; out.append(f'<h2>{inline(b[3:])}</h2>')
        elif L[0].startswith('|'):
            R = [[inline(c.strip()) for c in l.strip().strip('|').split('|')] if not l.startswith('|  |') else [''] + [inline(c.strip()) for c in l.strip().strip('|').split('|')][1:] for l in L if not re.match(r'^\|[\s\-|]+$', l)]
            out.append('<div class="tw"><table><thead><tr>' + ''.join(f'<th>{c}</th>' for c in R[0]) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in R[1:]) + '</tbody></table></div>')
        elif L[0].startswith('- '): out.append('<ul>' + ''.join(f'<li>{inline(l[2:])}</li>' for l in L) + '</ul>')
        elif re.match(r'\d+\. ', L[0]): out.append('<ol>' + ''.join(f"<li>{inline(re.sub(r'^[0-9]+[.] ', '', l))}</li>" for l in L) + '</ol>')
        elif infaq and b.startswith('**'):
            q, a = re.match(r'\*\*(.+?)\*\*\s*(.+)', b, re.S).groups(); faq.append((q, a)); out.append(f'<h3>{E(q)}</h3><p>{inline(a)}</p>')
        else: out.append(f'<p>{inline(b)}</p>')
    return ''.join(out), faq

CSS = '''<style>.art{background:#fff;border:1px solid #e3e6eb;border-radius:10px;padding:8px 24px 20px;max-width:800px;box-sizing:border-box}.art h1{margin-top:16px}.art h2{font-size:21px;margin:28px 0 8px}.art h3{font-size:16px;margin:16px 0 4px}.art h3+p{margin-top:0}.art li{margin:4px 0}.tw{overflow-x:auto}.art table{min-width:420px;font-size:15px}.art th{text-align:left;padding:8px 10px 8px 4px;border-bottom:2px solid #007F7A;vertical-align:bottom}.art td{padding:8px 10px 8px 4px;vertical-align:top}.art td:first-child{width:auto;color:inherit}.art .dt,.art small{color:#5d6675;font-size:14px}@media(max-width:700px){.art{padding:4px 14px 14px}.art table{min-width:0;font-size:13px;line-height:1.35}.art td,.art th{padding:7px 6px 7px 0}.art ul,.art ol{padding-left:22px}}</style>'''

def parse(f):
    h, b = open(f, encoding='utf-8').read().replace('\r\n', '\n').split('\n\n', 1)
    d = dict(l.split(': ', 1) for l in h.split('\n')); d['cats'] = d['cats'].split('; '); d['body'] = b
    return d

def check(f, root):
    """Ошибки черновика списком: поля, длины, ссылки, разделы, подстановки цен."""
    import json
    P = json.load(open(os.path.join(root, 'cat.json'), encoding='utf-8')); err = []
    for p in P: p['slug'] = p['u']
    d = parse(f); slug = os.path.basename(f)[:-3]
    if not re.fullmatch(r'[a-z0-9-]{5,70}', slug): err.append('имя файла: только латиница, цифры и дефис')
    for k in ('title', 'short', 'desc', 'cats', 'date', 'cards'):
        if not d.get(k): err.append('нет поля ' + k)
    if len(d.get('short', '')) > 65: err.append(f"short длиннее 65: {len(d['short'])}")
    if not 80 <= len(d.get('desc', '')) <= 170: err.append(f"desc должен быть 80–170 знаков: {len(d.get('desc', ''))}")
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', d.get('date', '')): err.append('date: ГГГГ-ММ-ДД')
    C = {p['cat'] for p in P}; S = {p['cat'] + '|' + (p.get('sub') or '') for p in P}; K = {p['sku'] for p in P}
    err += ['нет раздела: ' + c for c in d['cats'] if c not in C]
    m, _, v = d.get('cards', '').partition(' ')
    if m == 'cat': err += ['cards: нет ' + x for x in v.split('; ') if x not in C and x not in S]
    elif m == 'sku': err += ['cards: нет артикула ' + x for x in v.split('; ') if x not in K]
    elif m not in ('lamps', 'heat', 'mixers'): err.append('cards: «cat …» или «sku …»')
    for u in re.findall(r'\]\((/[^)\s]*)\)', d['body']):
        if not os.path.exists(os.path.join(root, u.strip('/').split('#')[0], 'index.html')): err.append('нет страницы ' + u)
    for t in re.findall(r'\{\{.+?\}\}', d['body']):
        try:
            if not fill(t, P, lambda x: str(x), lambda n: str(n)).strip(): err.append('нет данных для ' + t)
        except Exception as e: err.append(f'ошибка в {t}: {e}')
    render(re.sub(r'\{\{.+?\}\}', '1', d['body']))
    n = len(re.findall(r'\w+', d['body']))
    if n < 350: err.append(f'слишком короткая: {n} слов')
    return err, n

if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    e, n = check(sys.argv[2], os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    print('\n'.join('ОШИБКА: ' + x for x in e) if e else f'ОК, слов {n}'); sys.exit(bool(e))

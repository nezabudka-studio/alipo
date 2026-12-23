# Статьи /stati/<slug>/: тексты в tools/articles/*.md (заголовок с полями, затем markdown). Цены и количества подставляются из каталога:
# {{heat:подраздел:Вт}} цена комплекта 10 м, {{rng:подраздел}} и {{med:подраздел}} цены смесителей, {{mat:материал}}, {{nolamp}}, {{item:артикул:текст}}, {{price:артикул}}.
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

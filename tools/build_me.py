# KNX-оборудование Module Electronic (module-electronic.ru): PDF-прайсы -> me.json
# python tools/build_me.py me.json knx.pdf knx_metal.pdf   (нужен pdftotext). Цена = РРЦ из прайса.
import json, re, subprocess, sys, collections
out, files = sys.argv[1], sys.argv[2:]
P = []
def fix(s):
    w = [x.lower() if re.fullmatch(r'[А-ЯЁ/]+', x) else x for x in s.split()]
    t = ' '.join(w); return t[:1].upper() + t[1:]
def price(s):
    m = re.search(r'(\d[\d ]*\d)\s*руб', s)
    return int(m.group(1).replace(' ', '')) if m else None
def txt(f):
    return subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout.splitlines()
HDR = re.compile(r'^\s*(Модель|Артикул)\s+Наименование|РРЦ\s*$|Изображение\s*$|^\s*Фото\s*$|^Прайс|^действует|module-electronic')
for f in files:
    L = txt(f)
    metal = 'металл' in f or any('Без рамки' in x for x in L)
    sec = ''
    if not metal:
        # блоки: строка модели, затем «Артикул: NNNNN»
        idx = [i for i, l in enumerate(L) if re.search(r'Артикул:\s*\d+', l)]
        for n, i in enumerate(idx):
            # заголовок раздела выше
            for j in range(i - 1, (idx[n-1] if n else -1), -1):
                s = L[j].strip()
                if s and re.match(r'[А-ЯЁ]{4,}', s) and s.split()[0] == s.split()[0].upper() and not HDR.search(L[j]): sec = s; break
            ml = L[i-1] if i else ''
            k = i - 1
            while k > 0 and not ml.strip(): k -= 1; ml = L[k]
            parts = re.split(r'\s{2,}', ml.strip())
            model = parts[0]; nm = parts[1] if len(parts) > 1 else ''
            art = re.search(r'Артикул:\s*(\d+)', L[i]).group(1)
            end = idx[n+1] - 2 if n + 1 < len(idx) else len(L)
            blk = L[i:end]
            pr = next((price(x) for x in blk if price(x)), None)
            first = re.split(r'\s{2,}', L[i].strip())
            desc = [first[1]] if len(first) > 1 else []
            note = ''
            for x in blk[1:]:
                s = x.strip()
                if not s or HDR.search(x): continue
                if re.match(r'[А-ЯЁ]{4,}\b', s) and s.split()[0] == s.split()[0].upper(): break
                s = re.sub(r'\s*\d[\d ]*\d\s*руб\.?', '', s)
                s = re.sub(r'^\s*[АБВГ]\s*$', '', s).strip()
                s = re.sub(r'\s{2,}[АБВГABC]$', '', s).strip()
                if s in ('A','B','C','А','Б','В','Г'): s = ''
                if 'В продаже с' in s: note = s; continue
                if s: desc.append(s)
            if 'В продаже с' in ml: note = re.search(r'В продаже с \S+', ml).group(0); nm = re.sub(r'\s*В продаже с.*', '', nm)
            if not pr: continue
            P.append({'sku': 'ME-' + art, 'name': f'{nm} {model}'.strip(), 'sub': fix(sec) if sec else 'KNX', 'price': pr,
                      'desc': '; '.join(desc) + (f'. {note}' if note else ''), 'art': art})
    else:
        title = None; cur = []; pr = None
        def flush():
            for code, mod, col in cur:
                if pr: P.append({'sku': 'ME-' + code, 'name': f'{title} {mod} ({col})', 'sub': sec, 'price': pr, 'color': col,
                                 'desc': ('Без рамки, заказывается только с рамкой. ' if 'Рамка' not in title else '') + f'Цвет: {col}. Фото — пример исполнения, цвет может отличаться.', 'art': code})
        for l in L:
            s = l.strip()
            if not s or HDR.search(l): continue
            m = re.match(r'Артикул:\s+(.+?):?$', s)
            if m:
                flush(); title = m.group(1).rstrip(':'); cur = []; pr = None; continue
            if title is None or (not l.startswith(' ') and not re.match(r'\d{6}', s)):
                if not re.match(r'\d{6}', s) and 'руб' not in s and 'Без рамки' not in s and 'Вариант' not in s:
                    flush(); title = None; cur = []; pr = None; sec = s
                continue
            if price(s): pr = price(s); continue
            m = re.match(r'(\d{6})(?:\s+(\S+)\s+\((.+?)\))?', s)
            if m:
                cur.append([m.group(1), m.group(2), m.group(3)]); continue
            m = re.match(r'(\S+)\s+\((.+?)\)', s)
            if m and cur and cur[-1][1] is None: cur[-1][1], cur[-1][2] = m.group(1), m.group(2)
        flush()
for p in P: p.update(cat='KNX и умный дом', unit='шт')
seen = set(); P = [p for p in P if not (p['sku'] in seen or seen.add(p['sku']))]
json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(P), collections.Counter(p['sub'] for p in P).most_common())

# --- фото из PDF (PyMuPDF): картинки правой колонки привязываются к блоку «Артикул» по вертикали
if '--img' in sys.argv or True:
    try:
        import pymupdf, os, io
        from PIL import Image
    except ImportError:
        pymupdf = None
    if pymupdf:
        ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sku_ok = {p['art'] for p in P}; ph = collections.Counter()
        for f in files:
            d = pymupdf.open(f)
            for pg in d:
                W = pg.get_text('words')  # x0,y0,x1,y1,word
                codes = [(w[1], w[4]) for w in W if re.fullmatch(r'\d{5,6}', w[4]) and w[0] < 160 and w[4] in sku_ok]
                for info in pg.get_image_info(xrefs=True):
                    x0, y0, x1, y1 = info['bbox']
                    if x0 < 350 or x1 - x0 > 250 or not info['xref']: continue
                    best = [c for y, c in codes if y0 - 15 <= y <= y1 + 15]
                    if not best and codes:
                        cy = (y0 + y1) / 2; y, c = min(codes, key=lambda t: abs(t[0] - cy))
                        if abs(y - cy) < 60: best = [c]
                    if not best: continue
                    try:
                        pix = pymupdf.Pixmap(d, info['xref'])
                        if pix.n - pix.alpha > 3: pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                        sm = d.xref_get_key(info['xref'], 'SMask')
                        if sm[0] == 'xref' and not pix.alpha:
                            pix = pymupdf.Pixmap(pix, pymupdf.Pixmap(d, int(sm[1].split()[0])))
                        im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGBA')
                        bg = Image.new('RGB', im.size, 'white'); bg.paste(im, mask=im.split()[-1]); im = bg
                    except Exception as e:
                        print('img err', best, e); continue
                    for c in best:
                        if c not in sku_ok: continue
                        s = 'ME-' + c; dd = os.path.join(ROOT, 'img', s); os.makedirs(dd, exist_ok=True)
                        ph[s] += 1; n = ph[s]
                        a = im.copy(); a.thumbnail((900, 900)); a.save(os.path.join(dd, f'{n}.jpg'), quality=85)
                        if n == 1: b = im.copy(); b.thumbnail((360, 360)); b.save(os.path.join(dd, 't.jpg'), quality=85)
        for p in P:
            if ph.get(p['sku']): p['ph'] = ph[p['sku']]
        json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('photos', sum(1 for p in P if p.get('ph')), 'of', len(P))

# фото с сайта поставщика (tools/me_media.py) имеют приоритет над фото из PDF
import os
mf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'me_media.json')
if os.path.exists(mf):
    M = json.load(open(mf, encoding='utf-8'))
    for p in P:
        if p['sku'] in M: p['ph'] = M[p['sku']]['ph']; p['src'] = M[p['sku']]['url']
    json.dump(P, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('site photos', sum(1 for p in P if p['sku'] in M))

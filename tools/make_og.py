# og.png (1200x630) для соцсетей и мессенджеров: логотип ALIPO на фирменной бирюзе. Запуск: python tools/make_og.py
import os
from PIL import Image, ImageDraw, ImageFont
S = 3; W, H = 1200, 630; K = 2.3
TEAL, INK, WHITE, SPARK = '#007F7A', '#0E2230', '#FFFFFF', '#FFB800'
im = Image.new('RGB', (W * S, H * S), TEAL); d = ImageDraw.Draw(im)
OX, OY = (W - 330 * K) / 2, 120
def X(x, dx=0): return (OX + (x + dx) * K) * S
def Y(y, dy=0): return (OY + (y + dy) * K) * S
def circ(cx, cy, r, dx=0, dy=0, **kw): d.ellipse([X(cx - r, dx), Y(cy - r, dy), X(cx + r, dx), Y(cy + r, dy)], **kw)
# знак: белый квадрат, бирюзовая капля, белая молния
d.rounded_rectangle([X(0), Y(0, 4), X(96), Y(96, 4)], radius=24 * K * S, fill=WHITE)
circ(48, 61, 26, dy=4, fill=TEAL)
d.polygon([(X(48), Y(14, 4)), (X(24.5), Y(50, 4)), (X(71.5), Y(50, 4))], fill=TEAL)
d.polygon([(X(x), Y(y, 4)) for x, y in ((53, 38), (37, 63), (48, 63), (44, 82), (61, 55), (50, 55))], fill=WHITE)
# вордмарк alipo
sw = 12 * K * S
def ring(cx): 
    circ(cx, 56, 24, dx=118, fill=WHITE); circ(cx, 56, 12, dx=118, fill=TEAL)
def bar(x, y1, y2):
    d.line([X(x, 118), Y(y1), X(x, 118), Y(y2)], fill=WHITE, width=round(sw))
    for y in (y1, y2): circ(x, y, 6, dx=118, fill=WHITE)
for cx in (30, 130, 178): ring(cx)
bar(48, 38, 80); bar(70, 14, 80); bar(90, 40, 80); bar(112, 40, 98)
circ(90, 20, 8, dx=118, fill=SPARK)
def font(size):
    for f in ('segoeuib.ttf', 'arialbd.ttf', 'DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(f, size * S)
        except OSError: pass
    return ImageFont.load_default()
def text(t, y, size, fill):
    f = font(size); w = d.textlength(t, font=f); d.text(((W * S - w) / 2, y * S), t, font=f, fill=fill)
text('Сантехника и инженерное оборудование', 430, 46, WHITE)
text('alipo.ru', 505, 38, SPARK)
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'og.png')
im.resize((W, H), Image.LANCZOS).save(out, optimize=True); print('og.png', os.path.getsize(out))
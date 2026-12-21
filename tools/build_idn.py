# Дорожное оборудование ПК «Технология» (idn500.ru): прайс idn500_price*.xlsx -> idn.json
# Цена сайта = «Цена, руб. с НДС» (розница поставщика); оптовые колонки не используются.
import openpyxl,json,re,sys,hashlib,warnings; warnings.filterwarnings('ignore')
src,out=sys.argv[1:3]; K=float(sys.argv[3]) if len(sys.argv)>3 else 1.0
SKIP={'Оглавление','Знаки светодиодные','Знаки дорожные','Шлагбаумы','Услуги'}
wb=openpyxl.load_workbook(src,data_only=True)
P=[];seen=set()
def num(x):
  try: return float(str(x).replace(' ','').replace('\xa0','').replace(',','.'))
  except: return None
for ws in wb.worksheets:
  if ws.title in SKIP: continue
  rows=list(ws.iter_rows(values_only=True)); hi=None
  for i,r in enumerate(rows[:8]):
    if any(x and re.match(r'(Наименование|Описание)',str(x)) for x in r): hi=i;break
  if hi is None: print('NO HEADER',ws.title); continue
  H=[str(x or '') for x in rows[hi]]
  ni=next(j for j,h in enumerate(H) if h.startswith('Наименование')) if any(h.startswith('Наименование') for h in H) else next(j for j,h in enumerate(H) if h.startswith('Описание'))
  pi=next((j for j,h in enumerate(H) if h.startswith('Цена')),None)
  si=next((j for j,h in enumerate(H) if h.startswith('Размер') or h.startswith('Габарит')),None)
  wi=next((j for j,h in enumerate(H) if h.startswith('Вес') or h.startswith('Масса')),None)
  if pi is None: print('NO PRICE',ws.title); continue
  sub=''
  cat=ws.title.replace('Плитка тротуарная полимерпесчан','Плитка тротуарная полимерпесчаная').replace('Резиновые противоскользящие пок','Резиновые противоскользящие покрытия').replace('Дорожная система световой индик','Дорожная система световой индикации')
  for r in rows[hi+1:]:
    name=r[ni] if ni<len(r) else None; price=num(r[pi]) if pi<len(r) else None
    vals=[x for x in r if x not in (None,'')]
    if not name and len(vals)==1 and isinstance(vals[0],str) and not vals[0].startswith('http') and len(vals[0])<60: sub=vals[0].strip(); continue
    if not name or not price: continue
    name=re.sub(r'\s+',' ',str(name)).strip()
    link=next((str(x) for x in r if isinstance(x,str) and x.startswith('https://idn500.ru')),None)
    sz=str(r[si]).strip() if si is not None and si<len(r) and r[si] not in (None,'') else None
    full=name+(f' {sz} мм' if sz and sz not in name and re.match(r'^[\d,.хx/ ]+$',sz) else '')
    sku='TX-'+hashlib.md5((cat+'|'+full).encode()).hexdigest()[:6].upper()
    if sku in seen: continue
    seen.add(sku)
    d={'sku':sku,'name':full,'cat':'Дорожное оборудование','sub':cat,'price':int(round(price*K)),'unit':'шт'}
    spec=[]
    if sz: spec.append('Размер: '+sz+(' мм' if re.match(r'^[\d,.хx/ ]+$',sz) else ''))
    if wi is not None and wi<len(r) and r[wi] not in (None,''): spec.append(f'Вес: {r[wi]} кг')
    if sub and sub.lower()!=cat.lower(): spec.append('Серия: '+sub)
    if spec: d['desc']='; '.join(spec)
    if link: d['src']=link
    P.append(d)
import os
mf=os.path.join(os.path.dirname(os.path.abspath(__file__)),'idn_media.json')
if os.path.exists(mf):
  M=json.load(open(mf,encoding='utf-8'))
  for p in P:
    if M.get(p['sku']): p['ph']=M[p['sku']]
P=[p for p in P if p.get('ph')]  # только позиции с фото со страницы idn500.ru
json.dump(P,open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
import collections;c=collections.Counter(p['sub'] for p in P);print(len(P),len(c));print(c.most_common())

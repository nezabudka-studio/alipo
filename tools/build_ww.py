import openpyxl,json,re,sys
src,price,out=sys.argv[1:4]
stock_f=sys.argv[4] if len(sys.argv)>4 else None
import csv
ST={}
if stock_f:
  for r in list(csv.reader(open(stock_f,encoding='utf-8-sig'),delimiter=';'))[1:]:
    try: ST[r[1].strip()]=int(float(r[3] or 0))
    except: pass
G={'Смесители':['Смесител','Изливы'],'Душевые системы':['Душев','душ','Лейки','Шланг','Верхний','Кронштейн','Встраиваемые душевые','Встраиваемые модули'],
 'Полотенцесушители':['Полотенцесушител'],'Аксессуары для ванной':['Полотенцедерж','Крючки','Держатели','Полки','Мыльниц','ершик','Дозатор','Стакан','Кольца','Стойки для полотенец','Наборы аксесс','Водосгон'],
 'Унитазы, инсталляции, трапы':['Унитаз','Инсталляц','Кнопки','Биде','Крышки','Трап','трап','лотки','Системы слива'],
 'Раковины и слив':['Раковин','Сифон','Выпуск']}
def grp(s):
  if s=='Смесители для биде': return 'Смесители'
  for g,ks in G.items():
    if any(k in s for k in ks): return g
  return 'Сантехника: прочее'
num=lambda v:int(re.sub(r'\D','',str(v))) if re.search(r'\d',str(v or '')) else None
v=lambda x:None if x in (None,'Отсутствует','') else str(x).strip()
pw=openpyxl.load_workbook(price,read_only=True).active
pr={str(r[0]).strip():r for r in pw.iter_rows(values_only=True) if r[0] and r[14]}
ws=openpyxl.load_workbook(src,read_only=True).active
P=[]
for r in ws.iter_rows(min_row=3,values_only=True):
  sku=v(r[4]); rrp=num(r[7])
  if not sku or not rrp: continue
  sub=v(r[38]) or 'Прочее'
  tag=v(r[2]); d={'sku':sku,'name':v(r[0]),'sub':sub,'cat':grp(sub),'col':v(r[26]),'img':v(r[6]),'price':rrp}
  if tag=='Акция -30%':
    p=pr.get(sku); d['old']=rrp; d['price']=num(p[15]) if p and num(p[15]) else round(rrp*0.7); d['b']='sale'
  elif tag=='Новинка': d['b']='new'
  for k,i in (('mat',46),('color',47),('surf',48),('mount',49),('war',42),('country',40),('desc',37),('kit',54),('man',111),('m3d',110),('det',113)):
    x=v(r[i])
    if x: d[k]=x[:600]
  if d.get('desc')==d['name'] or (d.get('desc') or '').strip()==(d['name'] or '').split(' (')[0].strip(): d.pop('desc',None)
  if stock_f: d['q']=ST.get(sku,0)
  P.append(d)
json.dump(P,open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
import collections;print('in stock',sum(1 for p in P if p.get('q',0)>0));print(len(P),collections.Counter(p['cat'] for p in P),collections.Counter(p.get('b') for p in P))

# --- медиа из базы материалов (tools/ww_index.json, tools/ww_media.json) ---
import os,urllib.parse
T=os.path.dirname(os.path.abspath(__file__))
B='https://designdocs.wonzonwoghand.ru/api/download?path='
ow=os.path.join(T,'ww_own.json'); OWN=json.load(open(ow)) if os.path.exists(ow) else {}  # фото, перенесённые tools/ww_fix.py
ix=os.path.join(T,'ww_index.json'); md=os.path.join(T,'ww_media.json')
if os.path.exists(ix):
  I=json.load(open(ix,encoding='utf-8'))
  man=[(re.findall(r'WW-[A-Z0-9]+(?:-[A-Z0-9]+)*',p.rsplit('/',1)[1].upper()),p) for p in I if '/Инструкции/' in p and p.lower().endswith('.pdf')]
  for d in P:
    s=d['sku'].upper()
    for codes,p in man:
      if any(s==c or s.startswith(c+'-') for c in codes):
        d['man']=B+urllib.parse.quote(p); break
  docs={'catalogs':[[p.rsplit('/',1)[1][:-4].replace('_',' ').strip(),B+urllib.parse.quote(p)] for p in I if p.startswith('/1.')],
        'certs':[[p.rsplit('/',1)[1][:-4].replace('_',' ').strip(),B+urllib.parse.quote(p)] for p in I if '/Сертификаты' in p and p.lower().endswith('.pdf')]}
  json.dump(docs,open(os.path.join(os.path.dirname(out),'ww_docs.json'),'w',encoding='utf-8'),ensure_ascii=False)
  print('manuals',sum(1 for d in P if 'man' in d))
if os.path.exists(md):
  M=json.load(open(md))
  for d in P:
    if d['sku'] in M: d['ph']=len(M[d['sku']])
    elif d['sku'] in OWN: d['ph']=OWN[d['sku']]
    else: d.pop('img',None)  # внешние ссылки на фото не используем: поставщик удаляет файлы
  print('with gallery',sum(1 for d in P if 'ph' in d))
json.dump(P,open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

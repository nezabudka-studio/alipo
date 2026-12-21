# Греющий кабель для труб (поставщик ООО «Спектр Технологий»): Nunucho, Ice Free, Эталон -> heat.json
import openpyxl,json,re,sys
out=sys.argv[1]; files=sys.argv[2:]
P=[]
BR={'nunucho':'Nunucho','icefree':'Ice Free','etalon':'Эталон'}
for f in files:
  key=next(k for k in BR if k in f.lower()); brand=BR[key]
  ws=openpyxl.load_workbook(f,data_only=True).worksheets[0]
  sec=''
  for r in ws.iter_rows(values_only=True):
    if r[0] and str(r[0]).startswith('Защита'): sec=str(r[0]).strip(); continue
    name=r[3] if len(r)>3 else None
    if not name or not re.search(r'\d+\s*м\s*$',str(name)) or r[5] is None: continue
    name=str(name).strip(); m=re.search(r'(\d+)\s*м\s*$',name); L=int(m.group(1))
    w=re.search(r'\((\d+)\s*Вт/м\)',sec); W=w.group(1) if w else ''
    inside='внутри' in sec
    kind='внутрь трубы' if inside else 'на трубу (снаружи)'
    model=re.sub(r'[\s-]*\d+\s*м\s*$','',name).strip()
    extra=''
    if 'с сальником' in sec or (inside and len(r)>7 and r[7] is not None): extra=', с сальником'
    if 'без экрана' in sec: extra=', без экрана'
    sku=(key[:2].upper()+'-'+re.sub(r'[^A-Z0-9]','',model.upper())+'-'+W+'-'+str(L))
    P.append({'sku':sku,'name':f'Греющий кабель {kind} {brand} {model}, {W} Вт/м, {L} м{extra}','cat':'Обогрев труб','sub':f'{brand} — {"внутрь трубы" if inside else "на трубу"}',
      'price':int(round(float(r[5]))),'unit':'шт','desc':sec,'country':None})
for p in P: p.pop('country')
# фото серий из прайсов (tools/heat_img/<префикс>.jpg -> img/<SKU>/)
import os
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HI=os.path.join(ROOT,'tools','heat_img')
if os.path.isdir(HI):
    keys=sorted([f[:-4] for f in os.listdir(HI) if f.endswith('.jpg')],key=len,reverse=True)
    for p in P:
        k=next((k for k in keys if p['sku'].startswith(k)),None)
        if not k: continue
        d=os.path.join(ROOT,'img',p['sku']); os.makedirs(d,exist_ok=True); im=Image.open(os.path.join(HI,k+'.jpg'))
        a=im.copy(); a.thumbnail((900,900)); a.save(os.path.join(d,'1.jpg'),quality=85)
        b=im.copy(); b.thumbnail((360,360)); b.save(os.path.join(d,'t.jpg'),quality=85); p['ph']=1
json.dump(P,open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
import collections;print(len(P),collections.Counter(p['sub'] for p in P));print(P[0],P[-1],sep='\n')

# Измерительный инструмент (прайс «на 15 декабря 2026»): цена сайта = «3. СПЕЦ. ЦЕНА до 250 000» × 1,30; остаток — «Основной склад»
import openpyxl,json,re,sys
src,out=sys.argv[1:3]; K=1.30
ws=openpyxl.load_workbook(src,data_only=True).active
SUB={'Штангенциркуль':'Штангенциркули','Кронциркуль':'Кронциркули','Микрометр':'Микрометры','Угольник':'Угольники','Индикатор':'Индикаторы',
 'Нутромер':'Нутромеры','Набор':'Наборы','Штангенглубиномер':'Штангенглубиномеры','Рулетка':'Рулетки','Линейка':'Линейки','Шаблон':'Шаблоны',
 'Штангенрейсмас':'Штангенрейсмасы','Уровень':'Уровни','Угломер':'Угломеры'}
P=[];seen=set()
SKIP={'Клеймо цифра сталь № 8'}  # ошибка в прайсе 15.12.2026: артикул не совпадает с названием — убрано по решению владельца
for r in ws.iter_rows(min_row=7,values_only=True):
  sku,name,price,q=r[0],r[5],r[13],r[15]
  if not sku or not name or not isinstance(price,(int,float)): continue
  sku=str(sku).strip()
  if sku in SKIP: continue
  name=re.sub(r',\s*шт\.?\s*$','',str(name).strip()); name=re.sub(r'\s{2,}',' ',name)
  if sku in seen: sku=sku+'-2'
  seen.add(sku)
  w=name.split()[0]
  P.append({'sku':sku,'name':name,'cat':'Измерительный инструмент','sub':SUB.get(w,'Прочий инструмент'),'price':int(round(price*K)),'unit':'шт','q':int(q or 0)})
json.dump(P,open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(len(P),P[0])

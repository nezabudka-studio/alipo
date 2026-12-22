"""Новые фото для товаров W&W, у которых старая ссылка умерла: со страницы товара с точным артикулом."""
import json,os,re,sys,html
from ww_fix import get,save,T
J=os.path.join(T,'me','ww_fix.json');D=json.load(open(J,encoding='utf-8'));bad=[k for k,v in D['photo'].items() if v!='ok']
U=re.findall(r'<loc>(.*?)</loc>',get('https://wonzonwoghand.ru/sitemap-iblock-11.xml')[2].decode()+get('https://wonzonwoghand.ru/sitemap-iblock-13.xml')[2].decode())
EX={'WW-9128-BG':'https://wonzonwoghand.ru/product/dva-stakana-dlya-zubnykh-shchetok-s-derzhatelem-wonzon-woghand-eclipse-brashirovannoe-zoloto-ww-9128/'}
for k in bad:
    u=EX.get(k) or next((u for u in U if u.rstrip('/').endswith(k.lower())),None)
    if not u: print(k,'НЕТ СТРАНИЦЫ');continue
    t=get(u)[2].decode('utf8','replace');ttl=html.unescape(re.search(r'<title>(.*?)</title>',t,re.S)[1]).strip()[:110]
    og=re.findall(r'property="og:image" content="([^"]+)"',t)
    g=re.findall(r'<a[^>]+href="(/upload/[^"]+\.(?:jpe?g|png|webp))"[^>]*(?:fancy|popup|gallery)',t,re.I)
    itm=re.findall(r'itemprop="image"[^>]*(?:href|src|content)="([^"]+)"|(?:href|src|content)="([^"]+)"[^>]*itemprop="image"',t)
    print(k,'|',ttl,'|',k in t,'| og',og[:1],'| g',list(dict.fromkeys(g))[:4],'| itm',itm[:2])
    if k==bad[0]: print(sorted(set(re.findall(r'/upload/iblock/[^"\' )]+\.(?:jpe?g|png|webp)',t)))[:15])
    L=list(dict.fromkeys(g))[:4] or [x for x in og if '/upload/' in x][:1]
    n=0
    for x in L:
        try: save(k,n+1,get(x if x.startswith('http') else 'https://wonzonwoghand.ru'+x)[2]);n+=1
        except Exception as e: print('  err',x,e)
    if n: D['photo'][k]='ok';D.setdefault('n',{})[k]=n
json.dump(D,open(J,'w',encoding='utf-8'),ensure_ascii=False,indent=0)
from PIL import Image,ImageDraw
W=Image.new('RGB',(5*230,4*250),'white');d=ImageDraw.Draw(W)
for i,k in enumerate(bad):
    f=os.path.join(os.path.dirname(T),'img',k,'t.jpg');x,y=i%5*230,i//5*250;d.text((x+5,y+232),k,fill='black')
    if os.path.exists(f): m=Image.open(f);m.thumbnail((225,225));W.paste(m,(x,y))
W.save(os.path.join(T,'me','ww_sheet.jpg'))
s=[k for k,v in D['photo'].items() if v=='ok' and k not in bad]
W=Image.new('RGB',(18*90,10*90),'white')
for i,k in enumerate(s[:180]): m=Image.open(os.path.join(os.path.dirname(T),'img',k,'t.jpg'));m.thumbnail((88,88));W.paste(m,(i%18*90,i//18*90))
W.save(os.path.join(T,'me','ww_sheet2.jpg'))

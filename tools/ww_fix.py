"""Фото W&W, которые были внешними ссылками, переносим к себе; проверяем ссылки на инструкции. Запуск на ПК."""
import json,io,os,sys,re,urllib.request,urllib.parse,concurrent.futures as cf
from PIL import Image
T=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(T)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140'}
def get(u,n=None):
    with urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60) as r: return r.status,r.headers.get('Content-Type',''),r.read(n) if n else r.read()
def save(sku,i,b):
    im=Image.open(io.BytesIO(b));im=im.convert('RGBA');bg=Image.new('RGB',im.size,'white');bg.paste(im,mask=im.split()[3]);im=bg
    d=os.path.join(R,'img',sku);os.makedirs(d,exist_ok=True);im.thumbnail((900,900));im.save(os.path.join(d,f'{i}.jpg'),'JPEG',quality=78,optimize=True,progressive=True)
    if i==1: im.thumbnail((360,360));im.save(os.path.join(d,'t.jpg'),'JPEG',quality=75,optimize=True)
A=json.load(open(os.path.join(R,'ww.json'),encoding='utf-8'))
def one(p):
    try: save(p['sku'],1,get(p['img'])[2]);return p['sku'],'ok'
    except Exception as e: return p['sku'],str(e)[:60]
def man(u):
    try:
        s,c,b=get(u,5);return u,'ok' if b.startswith(b'%PDF') else f'{s} {c}'
    except Exception as e: return u,str(e)[:60]
if __name__=='__main__':
    with cf.ThreadPoolExecutor(6) as ex:
        ph=dict(ex.map(one,[p for p in A if not p.get('ph') and p.get('img')]))
        mu=dict(ex.map(man,sorted({p['man'] for p in A if p.get('man')})))
    json.dump({'photo':ph,'man':mu},open(os.path.join(T,'me','ww_fix.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=0)
    bad=[k for k,v in ph.items() if v!='ok'];mb=[k for k,v in mu.items() if v!='ok']
    print('PHOTO ok',len(ph)-len(bad),'bad',len(bad),bad[:70]);print('MAN all',len(mu),'bad',len(mb),[(m,mu[m]) for m in mb[:6]])
    for u in ('https://wonzonwoghand.ru/sitemap.xml','https://wonzonwoghand.ru/search/?q=WW-9113-BG','https://wonzonwoghand.ru/catalog/?q=WW-9113-BG'):
        try:
            s,c,b=get(u);t=b.decode('utf8','replace');print(u,s,len(t),re.findall(r'<loc>(.*?)</loc>',t)[:12],[m for m in re.findall(r'href="([^"]*)"',t) if '9113' in m][:6])
        except Exception as e: print(u,e)

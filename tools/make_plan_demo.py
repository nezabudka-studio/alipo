# картинки для рекламы электропроекта: /plan-demo.jpg (главная) и /og-plan.png (ссылки в соцсетях). Листы снимаются с самой доски.
from playwright.sync_api import sync_playwright as S
from PIL import Image
import base64
with S() as s:
    b=s.chromium.launch(); p=b.new_page(viewport={'width':1280,'height':1000},device_scale_factor=2); p.route('**/*',lambda r:r.continue_() if '127.0.0.1' in r.request.url else r.abort()); p.goto('http://127.0.0.1:8210/plan/'); p.wait_for_timeout(300)
    p.click('[data-v=one]'); p.check('[data-pr=r]'); p.check('[data-pr=u]'); G={}
    for v in ('one','light','sock'): p.click(f'[data-v={v}]'); G[v]=p.locator('#pJ svg >> nth=0').evaluate('e=>e.outerHTML')
    logo=open('/tmp/st/logo-white.svg').read()
    fr=lambda v,st:f'<div style="position:absolute;background:#fff;border-radius:10px;box-shadow:0 14px 40px rgba(0,20,30,.28);overflow:hidden;{st}">{G[v].replace("width=\"1400\" height=\"990\"","style=\"width:100%;height:auto;display:block\"")}</div>'
    q=b.new_page(viewport={'width':960,'height':640},device_scale_factor=1.5); q.set_content(f'<body style="margin:0;width:960px;height:640px;position:relative;background:#E5F3F2;overflow:hidden">{fr("one","width:640px;left:300px;top:28px")}{fr("sock","width:640px;left:24px;top:168px")}</body>'); q.screenshot(path='/tmp/pd1.png')
    Image.open('/tmp/pd1.png').convert('RGB').save('/tmp/st/plan-demo.jpg',quality=80,optimize=True,progressive=True)
    q=b.new_page(viewport={'width':1200,'height':630}); q.set_content(f'<body style="margin:0;width:1200px;height:630px;position:relative;background:#007F7A;overflow:hidden;font-family:Manrope,Inter,Arial,sans-serif;color:#fff"><div style="position:absolute;left:56px;top:52px;width:200px">{logo}</div><div style="position:absolute;left:56px;top:170px;width:430px"><div style="font-size:52px;line-height:1.12;font-weight:800">Соберите электропроект сами</div><div style="font-size:25px;line-height:1.4;margin-top:24px">Нарисуйте план. Сайт сделает схему щита, планы и список материалов с ценами.</div></div>{fr("one","width:620px;left:640px;top:36px")}{fr("sock","width:620px;left:530px;top:200px")}</body>'); q.wait_for_timeout(200); q.screenshot(path='/tmp/st/og-plan.png')

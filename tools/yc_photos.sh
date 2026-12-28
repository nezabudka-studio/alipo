#!/bin/bash
# Фото из архива в хранилище. Архив владелец кладёт через консоль в закрытый бакет alipo-robot. Запускать в Cloud Shell: bash yc_photos.sh dekomo_foto.tar
set -e
mkdir -p /tmp/ph && cd /tmp/ph && rm -rf x && mkdir x
[ -f "$1" ] || yc storage s3 cp "s3://alipo-robot/$1" "/tmp/ph/$1" >/dev/null
md5sum "$1"; tar xf "$1" -C x --exclude='*.tmp'; cd x
YC_TOKEN=$(yc iam create-token) python3 - <<'P'
import concurrent.futures as cf, hashlib, os, time, urllib.parse, urllib.request, urllib.error, xml.etree.ElementTree as ET
T = os.environ['YC_TOKEN']; B = 'https://storage.yandexcloud.net/img.alipo.ru/'
def req(m, u, d=None, h={}):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=d, method=m, headers={'Authorization': 'Bearer ' + T, **h}), timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == 5: raise
        except OSError:
            if i == 5: raise
        time.sleep(2 ** i / 2)
F = [os.path.relpath(os.path.join(a, f), '.') for a, _, fs in os.walk('.') for f in fs if f.endswith('.jpg')]; H = {}; tok = ''
while True:
    x = ET.fromstring(req('GET', B + '?list-type=2&max-keys=1000' + ('&continuation-token=' + urllib.parse.quote(tok, safe='') if tok else ''))); n = x.tag.split('}')[0] + '}'
    for c in x.iter(n + 'Contents'): H[c.find(n + 'Key').text] = c.find(n + 'ETag').text.strip('"')
    tok = x.findtext(n + 'NextContinuationToken') or ''
    if not tok: break
def put(f):
    d = open(f, 'rb').read()
    if H.get(f) == hashlib.md5(d).hexdigest(): return 0
    req('PUT', B + urllib.parse.quote(f), d, {'Content-Type': 'image/jpeg', 'Cache-Control': 'public, max-age=2592000'}); return 1
print('в архиве', len(F), 'в хранилище', len(H), flush=True); n = 0
with cf.ThreadPoolExecutor(32) as ex:
    for i, r in enumerate(ex.map(put, F), 1):
        n += r
        if i % 5000 == 0: print(i, flush=True)
print('ФОТО ГОТОВО, отправлено', n)
P

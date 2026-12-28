# Свежие cat.json и stock.json с работающего сайта: собирает их робот в Яндексе, в GitHub лежат старые копии.
import gzip, json, os, urllib.error, urllib.parse, urllib.request
ME = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'me')
def load(name):
    r = urllib.request.urlopen(urllib.request.Request('https://alipo.ru/' + name, headers={'User-Agent': 'alipo-tools', 'Cache-Control': 'no-cache'}), timeout=120); d = r.read()
    if d[:2] == b'\x1f\x8b': d = gzip.decompress(d)
    return json.loads(d)
def exists(path):
    """Есть ли страница на сайте: /c/…/, /podborki/…/, /p/…/."""
    try: return urllib.request.urlopen(urllib.request.Request('https://alipo.ru' + urllib.parse.quote(path.split('#')[0]), method='HEAD', headers={'User-Agent': 'alipo-tools'}), timeout=30).status == 200
    except urllib.error.HTTPError: return False

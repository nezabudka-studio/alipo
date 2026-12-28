# Яндекс Вебмастер → Переобход страниц: какие товары отправлять сегодня (лимит 470 адресов в день).
#   python tools/recrawl.py next [N]  — список на сегодня в tools/me/recrawl_batch.txt, число и контрольная сумма на экран
#   python tools/recrawl.py done      — после успешной отправки: записать список в журнал tools/me/recrawl_sent.txt
# Берём товары в наличии, которых ещё нет в журнале: сначала с фото и заметные группы, затем остальные.
import datetime, hashlib, json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); ME = os.path.join(R, 'tools', 'me')
SENT, BATCH = os.path.join(ME, 'recrawl_sent.txt'), os.path.join(ME, 'recrawl_batch.txt'); DAY = datetime.date.today().isoformat()
sys.stdout.reconfigure(encoding='utf-8')
rows = [l.split('\t') for l in open(SENT, encoding='utf-8').read().splitlines() if l] if os.path.exists(SENT) else []
sent = {u for _, u in rows}; today = sum(d == DAY for d, _ in rows)
ORDER = ['Люстры', 'Смесители', 'Подвесные светильники', 'Душевые системы', 'Бра и подсветка', 'Потолочные светильники и споты', 'Торшеры и настольные лампы',
         'Полотенцесушители', 'Раковины и слив', 'Унитазы, инсталляции, трапы', 'Аксессуары для ванной']
def left():
    P = json.load(open(os.path.join(R, 'cat.json'), encoding='utf-8')); S = json.load(open(os.path.join(R, 'stock.json'), encoding='utf-8'))
    I = [p for p in P if (p.get('q') or 0) > 0 and p.get('u') and 'https://alipo.ru/p/%s/' % p['u'] not in sent]
    I.sort(key=lambda p: (not p.get('ph'), ORDER.index(p['cat']) if p['cat'] in ORDER else len(ORDER), -(S.get(p['sku']) or 0), p['u']))
    return ['https://alipo.ru/p/%s/' % p['u'] for p in I]
cmd = sys.argv[1] if len(sys.argv) > 1 else ''
if cmd == 'next':
    n = min(int(sys.argv[2]) if len(sys.argv) > 2 else 470, 470 - today); L = left(); B = sorted(L[:max(n, 0)])
    open(BATCH, 'w', encoding='utf-8', newline='\n').write('\n'.join(B))
    print(f'СЕГОДНЯ {len(B)} | сумма {hashlib.sha256(chr(10).join(B).encode()).hexdigest()[:12]} | уже отправлено сегодня {today}, всего {len(sent)} | останется {len(L) - len(B)}')
    if B:  # сжатый вид для вставки в форму: «сколько знаков взять из предыдущего адреса»:«остаток»; раскрывает функция из задания
        out, prev = [], ''
        for u in B:
            w = u[len('https://alipo.ru/p/'):-1]; k = 0
            while k < min(len(w), len(prev)) and w[k] == prev[k]: k += 1
            out.append(f'{k}:{w[k:]}'); prev = w
        for i in range(0, len(out), 120): print(' '.join(out[i:i + 120]))
    elif today: print('СЕГОДНЯ УЖЕ ОТПРАВЛЕНО')
    else: print('ВСЁ ОТПРАВЛЕНО')
elif cmd == 'done':
    B = [u for u in open(BATCH, encoding='utf-8').read().split('\n') if u and u not in sent]
    open(SENT, 'a', encoding='utf-8', newline='\n').write(''.join(f'{DAY}\t{u}\n' for u in B)); open(BATCH, 'w').close()
    print(f'Записано {len(B)}, всего {len(sent) + len(B)}, осталось {len(left()) - len(B)}')
else: print(__doc__ or 'next | done')

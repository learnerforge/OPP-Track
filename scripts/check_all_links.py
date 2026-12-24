import json
import sys
from pathlib import Path
import urllib.request
import urllib.error
import concurrent.futures
from datetime import date, datetime
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from scripts.published_snapshot import resolve_published_snapshot

published_path = resolve_published_snapshot(PROJECT_ROOT)
data = json.loads(published_path.read_text(encoding='utf-8'))
today = date.today()
print('=== LIVE LINK CHECK:', published_path.name, '|', len(data), 'ITEMS ===')

def check(url):
    req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) OppTrackValidator/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read(4096)
            return (url, r.status, None)
    except urllib.error.HTTPError as e:
        return (url, e.code, None)
    except Exception as e:
        return (url, None, type(e).__name__)

results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(check, it['link']): it for it in data}
    for fu in concurrent.futures.as_completed(futs):
        it = futs[fu]
        try:
            results.append((fu.result(), it))
        except Exception as e:
            results.append((('ERR', None, 'submit'), it))

bad = [(r, it) for r, it in results if not (r[1] and r[1] < 400)]
print('total checked :', len(results))
print('live (2xx/3xx):', len(results) - len(bad))
print('bad           :', len(bad))
print()
print('--- bad by domain ---')
dom = Counter()
for (u, s, e), it in bad:
    dom[u.split('/')[2] if '://' in u else u] += 1
for d, c in dom.most_common(20):
    print(f'  {c:>4}  {d}')
print()
print('--- bad sample (first 40) ---')
for (u, s, e), it in bad[:40]:
    print(f'  [{s or e}] {u[:95]}  <- {it["source"]}')
done = len(results)
print()
print('done', done)
"""Read-only smoke/load test; use staging only."""
import argparse, concurrent.futures, time, urllib.request, statistics
p=argparse.ArgumentParser();p.add_argument('url');p.add_argument('--requests',type=int,default=50);p.add_argument('--workers',type=int,default=5);p.add_argument('--confirm-staging',action='store_true');a=p.parse_args()
if not a.confirm_staging or not 1<=a.requests<=1000 or not 1<=a.workers<=20: p.error('Confirm staging; bounded load only')
def hit(_):
 t=time.monotonic()
 try:
  with urllib.request.urlopen(a.url,timeout=10) as r: ok=r.status==200; r.read(1024)
 except Exception: ok=False
 return ok,(time.monotonic()-t)*1000
with concurrent.futures.ThreadPoolExecutor(a.workers) as e: results=list(e.map(hit,range(a.requests)))
lat=sorted(x[1] for x in results); errors=sum(not x[0] for x in results); print({'requests':len(lat),'errors':errors,'p50_ms':statistics.median(lat),'p95_ms':lat[int(.95*(len(lat)-1))]});raise SystemExit(bool(errors))

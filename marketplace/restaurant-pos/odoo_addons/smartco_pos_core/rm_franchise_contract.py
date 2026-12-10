"""Pure RM10 contracts. No financial posting or automatic purchasing."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
import re

SCHEMA='smartco.restaurant.network.snapshot.v1'

def decimal(value):
    if isinstance(value,bool):raise ValueError('Invalid number')
    try: d=Decimal(str(value))
    except (InvalidOperation,ValueError,TypeError):raise ValueError('Invalid number')
    if not d.is_finite() or abs(d)>Decimal('1e12'):raise ValueError('Invalid number')
    return d

def ids(value,limit=10):
    if not isinstance(value,str) or not re.fullmatch(r'[1-9][0-9]*(?:,[1-9][0-9]*)*',value) or len(value)>200:raise ValueError('Invalid IDs')
    out=[int(x) for x in value.split(',')]
    if len(out)>limit or len(set(out))!=len(out) or any(x>2147483647 for x in out):raise ValueError('Invalid IDs')
    return out

def active_scope(enabled, permitted, active):
    return set(enabled or [active]) & set(permitted)

def authorized(selected,allowed):
    if not selected or not set(selected)<=set(allowed):raise ValueError('Outside authorized scope')
    return selected

def benchmark(sites,orders):
    groups={}
    for site in sites:
        k=(site['company_id'],site['site_id'],site['currency'])
        if k in groups:raise ValueError('Duplicate site')
        groups[k]={**site,'total_ht':Decimal(0),'total_ttc':Decimal(0),'count':0}
    seen=set()
    for o in orders:
        k=(o['company_id'],o['site_id'],o['currency']); ref=(o['company_id'],o['order_id'])
        if k not in groups or ref in seen:raise ValueError('Unexpected or duplicate order')
        seen.add(ref);g=groups[k];g['total_ht']+=decimal(o['ht']);g['total_ttc']+=decimal(o['ttc']);g['count']+=1
    return [{**g,'total_ht':str(g['total_ht']),'total_ttc':str(g['total_ttc'])} for k,g in sorted(groups.items())]

def royalty(base,rate,fixed):
    base,rate,fixed=map(decimal,(base,rate,fixed))
    if not 0<=rate<=100 or fixed<0:raise ValueError('Invalid scenario')
    # Explicit assumption: no variable royalty on negative net sales, fixed fee still due.
    return {'base_ht':str(base),'rate_pct':str(rate),'fixed':str(fixed),'estimate_unrounded':str(max(base,Decimal(0))*rate/100+fixed),'simulation_only':True}

def valid_offer(start,stop,today):
    if not isinstance(today,date):raise ValueError('Invalid date')
    return (not start or start<=today) and (not stop or today<=stop)

def scope_export(report):
    return {'schema':SCHEMA,'status':'draft_human_review','basis':report['basis'],'start':report['start'],'stop':report['stop'],'groups':report['groups'],'execution_enabled':False}

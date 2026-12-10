"""Pure validation for supervised intake. Never produces a payable order."""
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

CHANNELS = {'web', 'qr', 'ivr', 'whatsapp', 'aggregator', 'counter'}
MODES = {'dine_in', 'pickup', 'delivery'}

def integer(v, low, high):
    if type(v) is not int or not low <= v <= high:
        raise ValueError('Integer outside contract')
    return v

def utc(s):
    if not isinstance(s, str) or len(s)>40:
        raise ValueError('UTC timestamp required')
    dt=datetime.fromisoformat(s.replace('Z','+00:00'))
    if dt.tzinfo is None or dt.utcoffset().total_seconds()!=0:
        raise ValueError('UTC timestamp required')
    return dt.astimezone(timezone.utc)

def normalize(payload):
    if not isinstance(payload,dict) or payload.get('confirmed') is not True:
        raise ValueError('Explicit confirmation required')
    kind=payload.get('kind'); channel=payload.get('channel'); ref=payload.get('reference')
    if channel not in CHANNELS or not isinstance(ref,str) or not re.fullmatch(r'[A-Za-z0-9._:-]{8,100}',ref):
        raise ValueError('Channel or reference invalid')
    out={'kind':kind,'channel':channel,'reference':ref,'confirmed':True}
    common=set(out)
    if kind=='order_request':
        if set(payload)-common-{'mode','table_id','lines'}: raise ValueError('Unexpected fields')
        mode=payload.get('mode'); table=payload.get('table_id'); lines=payload.get('lines')
        if mode not in MODES or not isinstance(lines,list) or not 1<=len(lines)<=50: raise ValueError('Invalid order request')
        if mode=='dine_in': integer(table,1,2147483647)
        elif table is not None: raise ValueError('Table not allowed')
        quantities={}
        for line in lines:
            if not isinstance(line,dict) or set(line)!={'product_id','qty'}: raise ValueError('Invalid line')
            p=integer(line['product_id'],1,2147483647); q=integer(line['qty'],1,99)
            quantities[p]=integer(quantities.get(p,0)+q,1,99)
        out.update(mode=mode,table_id=table,lines=[{'product_id':p,'qty':q} for p,q in sorted(quantities.items())])
    elif kind=='reservation_request':
        if set(payload)-common-{'table_id','covers','start','stop'}: raise ValueError('Unexpected fields')
        start,stop=utc(payload.get('start')),utc(payload.get('stop'))
        if not 0<(stop-start).total_seconds()<=21600: raise ValueError('Invalid interval')
        out.update(table_id=integer(payload.get('table_id'),1,2147483647),covers=integer(payload.get('covers'),1,100),start=start.isoformat(),stop=stop.isoformat())
    else: raise ValueError('Unknown request')
    return out

def existing_result(rows, normalized):
    """Detect duplicates and conflicting replay; caller holds scope lock."""
    if not rows:return None
    if len(rows)!=1 or rows[0]['payload']!=normalized:raise ValueError('Idempotency conflict')
    return rows[0]['id']

def metrics(rows, truncated=False):
    if truncated:return None
    groups={}
    for r in rows:
        if r['state'] not in {'paid','done','invoiced'}:continue
        cur=r['currency_id']; key=str(cur[0]) if isinstance(cur,(list,tuple)) and cur else None
        if not key:raise ValueError('Currency absent')
        g=groups.setdefault(key,{'currency':cur[1],'count':0,'total':Decimal(0)})
        val=Decimal(str(r['amount_total']))
        if not val.is_finite():raise ValueError('Invalid amount')
        g['count']+=1;g['total']+=val
    return [{'currency':g['currency'],'count':g['count'],'total':str(g['total']),'average':str((g['total']/g['count']).quantize(Decimal('0.01')))} for g in groups.values()]

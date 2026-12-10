"""Normalized, explicitly unverified partner imports and deterministic analytics."""
import re
from decimal import Decimal
from datetime import datetime, timezone

PROVIDERS={'deliveroo','ubereats','other'}
REF=re.compile(r'[A-Za-z0-9._:-]{1,70}')
MONEY=re.compile(r'-?\d{1,10}(?:\.\d{1,3})?')

def ref(v):
    if not isinstance(v,str) or not REF.fullmatch(v):raise ValueError('Invalid reference')
    return v

def amount(v):
    if not isinstance(v,str) or not MONEY.fullmatch(v):raise ValueError('Decimal string required')
    return Decimal(v)

def timestamp(v):
    if not isinstance(v,str) or len(v)>35:raise ValueError('UTC timestamp required')
    d=datetime.fromisoformat(v.replace('Z','+00:00'))
    if d.tzinfo is None or d.utcoffset().total_seconds()!=0:raise ValueError('UTC required')
    return d.astimezone(timezone.utc).isoformat()

def normalize(row):
    if not isinstance(row,dict):raise ValueError('Invalid row')
    kind=row.get('kind'); provider=row.get('platform'); order=ref(row.get('order_ref'))
    if provider not in PROVIDERS:raise ValueError('Unknown platform')
    result=dict(kind=kind,platform=provider,order_ref=order)
    if kind=='delivery':
        if set(row)!=set(result)|{'event_ref','occurred_at','status'}:raise ValueError('Unexpected fields')
        status=row['status']
        if status not in {'received','accepted','preparing','ready','dispatched','delivered','cancelled'}:raise ValueError('Status invalid')
        result.update(event_ref=ref(row['event_ref']),occurred_at=timestamp(row['occurred_at']),status=status)
    elif kind=='settlement':
        fields={'statement_ref','currency','gross','refund','commission','other_adjustment','payout'}
        if set(row)!=set(result)|fields:raise ValueError('Unexpected fields')
        cur=row['currency']
        if not isinstance(cur,str) or not re.fullmatch('[A-Z]{3}',cur):raise ValueError('Currency invalid')
        result.update(statement_ref=ref(row['statement_ref']),currency=cur)
        for k in ('gross','refund','commission','other_adjustment','payout'):
            val=amount(row[k]);result[k]=format(val.normalize(),'f') if val else '0'
            if k in ('gross','refund','commission') and val<0:raise ValueError('Negative gross/refund/commission')
        if amount(result['refund'])>amount(result['gross']):raise ValueError('Refund exceeds gross')
    else:raise ValueError('Unknown kind')
    return result

def key(row):
    # One settlement per external order: corrections and split statements require human review.
    return ('rm-inbox:'+row['kind']+':'+row['platform'],row['event_ref'] if row['kind']=='delivery' else row['order_ref'])

def settlement(row):
    gross,refund,fee,adj,paid=(amount(row[x]) for x in ('gross','refund','commission','other_adjustment','payout'))
    expected=gross-refund-fee+adj
    return {'expected':str(expected),'difference':str(paid-expected),'status':'balanced' if paid==expected else 'difference'}

def latest_delivery(rows):
    # No last-writer-wins: same timestamp contradictory events flagged as ambiguous.
    out={}
    for r in rows:
        k=(r['platform'],r['order_ref']); old=out.get(k)
        if old is None or datetime.fromisoformat(r['occurred_at'])>datetime.fromisoformat(old['occurred_at']):out[k]={**r,'ambiguous':False}
        elif datetime.fromisoformat(r['occurred_at'])==datetime.fromisoformat(old['occurred_at']) and r['status']!=old['status']:old['ambiguous']=True
    return sorted(out.values(),key=lambda x:(x['platform'],x['order_ref']))

def menu_engineering(rows):
    groups={};out=[]
    for r in rows:
        if r['pending'] or r['margin'] is None or r['qty']<=0:continue
        groups.setdefault(r['currency'],[]).append(r)
    for currency,rs in groups.items():
        qty=sum(Decimal(str(r['qty'])) for r in rs); margin=sum(Decimal(str(r['margin'])) for r in rs)
        for r in rs:
            q=Decimal(str(r['qty'])); unit=Decimal(str(r['margin']))/q
            popular=q>=Decimal('0.7')*qty/len(rs); profitable=unit>=margin/qty
            out.append(dict(product_id=r['product_id'],name=r['name'],currency=currency,unit_margin=float(unit),qty=r['qty'],segment=('Star' if profitable else 'Cheval de trait') if popular else ('Puzzle' if profitable else 'Poids mort')))
    return out

def forecast(daily):
    # Complete UTC days only, caller initializes missing dates to zero; not covers forecast.
    if len(daily)<7:raise ValueError('Seven complete days required')
    return str(sum((Decimal(str(x)) for x in daily),Decimal(0))/len(daily))


def variance(sold, per_unit, observed):
    vals=[Decimal(str(v)) for v in (sold,per_unit,observed)]
    if any(not v.is_finite() or v<0 for v in vals):raise ValueError('Invalid quantities')
    theoretical=vals[0]*vals[1]
    return {'theoretical':str(theoretical),'variance':str(vals[2]-theoretical)}


def verify_partner_signature(platform,body,signature,secret,sequence=None,legacy=False):
    """Offline verification helper only. No public receiver or acknowledgement.
    Modern Deliveroo Order Events uses GUID + space + raw bytes.
    Legacy separator must be explicitly configured, not auto-detected.
    """
    import hashlib,hmac
    if not isinstance(body,bytes) or not 0<len(body)<=262144 or not isinstance(secret,bytes) or not secret:return False
    if not isinstance(signature,str) or not re.fullmatch('[a-fA-F0-9]{64}',signature):return False
    if platform=='ubereats':
        if sequence is not None or legacy:return False
        signed=body
    elif platform=='deliveroo':
        if not isinstance(sequence,str) or not re.fullmatch('[A-Za-z0-9-]{1,128}',sequence):return False
        signed=sequence.encode('ascii')+(b' \n ' if legacy else b' ')+body
    else:return False
    return hmac.compare_digest(hmac.new(secret,signed,hashlib.sha256).hexdigest(),signature.lower())

"""Read-only bank comparison and creative handover; no accounting mutations."""
from datetime import date
from decimal import Decimal, InvalidOperation
import re

def money(v):
    if isinstance(v,bool) or not isinstance(v,(str,int,float,Decimal)):raise ValueError('amount')
    try:d=Decimal(str(v))
    except InvalidOperation:raise ValueError('amount')
    if not d.is_finite() or abs(d)>Decimal('1000000000') or d.as_tuple().exponent < -6:raise ValueError('amount')
    return d

def currency(v):
    if not isinstance(v,str) or not re.fullmatch('[A-Z]{3}',v):raise ValueError('currency')
    return v

def day(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise ValueError('date')
    return date.fromisoformat(v).isoformat()

def ref(v):
    if not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}',v):raise ValueError('reference')
    return v

def normalize_batch(data, expected_currency, start, stop):
    if not isinstance(data,dict) or set(data)!={'account_ref','transactions'}:raise ValueError('batch')
    account=ref(data['account_ref']); rows=data['transactions'];cur=currency(expected_currency)
    if not isinstance(rows,list) or not 1<=len(rows)<=500:raise ValueError('size')
    result=[];seen=set()
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'reference','date','amount','currency','status'}:raise ValueError('transaction')
        rid=ref(r['reference']); dt=day(r['date']); amount=money(r['amount'])
        if rid in seen or r['status']!='completed' or currency(r['currency'])!=cur or not start<=dt<=stop or not amount:raise ValueError('duplicate, pending, currency, date or zero')
        seen.add(rid);result.append({'reference':rid,'date':dt,'amount':str(amount),'currency':cur})
    return account,result

def compare(rows, bank):
    """Only exact date and signed amount candidates; never identify a match as reconciled."""
    keys={}; incoming={}
    for b in bank:
        k=(day(b['date']),money(b['amount'])); keys.setdefault(k,[]).append(b['id'])
    for r in rows:
        k=(r['date'],money(r['amount'])); incoming[k]=incoming.get(k,0)+1
    out=[]
    for r in rows:
        k=(r['date'],money(r['amount'])); matches=keys.get(k,[])
        status='missing' if not matches else 'candidate' if len(matches)==1 and incoming[k]==1 else 'ambiguous'
        out.append({**r,'status':status,'candidate_ids':matches})
    return out

def creative_brief(company_id, config_id, items, language, channel, objective):
    if language not in ('fr','en') or channel not in ('menu','social','print','web') or objective not in ('discovery','seasonal','promotion'):raise ValueError('brief options')
    if not 1<=len(items)<=30 or len({i['id'] for i in items})!=len(items):raise ValueError('items')
    return {'schema':'smartco.restaurant.creative.brief.v1','company_id':company_id,'config_id':config_id,'language':language,'channel':channel,'objective':objective,'products':[{'id':i['id'],'name':str(i['name'])[:200]} for i in items],'execution_enabled':False,'review_required':True,'constraints':['No invented prices, allergens, claims or promotions','Human approval before publication']}


def normalize_qonto_pages(pages, account, expected_currency, start, stop):
    """Offline conversion of complete API pages. EUR only until minor-unit rules qualified."""
    from datetime import datetime, timezone
    if expected_currency!='EUR' or not isinstance(pages,list) or not 1<=len(pages)<=10:raise ValueError('Qonto EUR only / pages')
    rows=[]; total=None
    for n,page in enumerate(pages,1):
        if not isinstance(page,dict):raise ValueError('page')
        meta=page['meta']; items=page['transactions']
        if total is None:total=meta['total_count']
        if meta['current_page']!=n or meta['total_pages']!=len(pages) or meta['total_count']!=total or meta['next_page']!=(n+1 if n<len(pages) else None) or not isinstance(items,list):raise ValueError('incomplete pagination')
        for r in items:
            if r['bank_account_id']!=account or r['currency']!='EUR' or r['status']!='completed' or r['side'] not in ('debit','credit') or r.get('is_external_transaction') is not False:raise ValueError('scope or status')
            cents=r['amount_cents']
            if type(cents) is not int or cents<=0:raise ValueError('minor units')
            timestamp=datetime.fromisoformat(r['settled_at'].replace('Z','+00:00'))
            if timestamp.tzinfo is None:raise ValueError('timezone')
            amount=Decimal(cents)/100
            if money(r['amount'])!=amount:raise ValueError('amount disagreement')
            rows.append({'reference':r['id'],'date':timestamp.astimezone(timezone.utc).date().isoformat(),'amount':str(-amount if r['side']=='debit' else amount),'currency':'EUR','status':'completed'})
    if len(rows)!=total:raise ValueError('incomplete pagination')
    normalize_batch({'account_ref':account,'transactions':rows},expected_currency,start,stop)
    return {'account_ref':account,'transactions':rows}

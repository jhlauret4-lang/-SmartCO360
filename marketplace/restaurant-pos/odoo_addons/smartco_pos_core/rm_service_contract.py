"""Pure helpers: no ORM writes, no inferred preparation stage."""
from datetime import timedelta
from .rm_contract import normalize, utc

def reservation(data, now):
    p=normalize(data)
    if p['kind']!='reservation_request': raise ValueError('Reservation required')
    a,b=utc(p['start']),utc(p['stop'])
    if a<=now or a>now+timedelta(days=90): raise ValueError('Booking horizon: 90 days')
    return p,a,b

def overlaps(a,b,c,d):
    return a<d and c<b

def table_projection(tables, orders):
    by={t['id']:[] for t in tables}
    for o in orders:
        t=o.get('table_id'); ident=t[0] if isinstance(t,(tuple,list)) and t else None
        if ident in by and o['state']=='draft':by[ident].append(o)
    return [{**t,'draft_orders':by[t['id']]} for t in tables]

def prep_delta(quantity,cancelled):
    if not 0<=cancelled<=quantity:raise ValueError('Invalid native delta')
    return quantity-cancelled


def layout_projection(row):
    """Display aliases for historical React screens; Odoo JSON stays authoritative."""
    import math
    data=row.get('floor_plan_layout') or {}
    def number(key,default):
        value=data.get(key,default) if isinstance(data,dict) else default
        return value if type(value) in (int,float) and math.isfinite(value) and 0<=value<=100000 else default
    return {**row,'name':row.get('display_name') or f"Table {row.get('table_number','?')}",
            'position_h':number('left',0),'position_v':number('top',0),
            'width':max(1,number('width',100)),'height':max(1,number('height',100)),
            'shape':'round' if isinstance(data,dict) and data.get('shape') in ('round','circle') else 'square'}

"""Pure analytical projections, no stock or accounting writes."""
from decimal import Decimal, InvalidOperation


def number(value):
    if isinstance(value, bool):
        raise ValueError('boolean is not a quantity')
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError('invalid numeric value') from exc
    if not d.is_finite():
        raise ValueError('nonfinite value')
    return d


def ingredient_cost(quantity, batch_yield, unit_cost):
    q, y, c = map(number, (quantity, batch_yield, unit_cost))
    if q < 0 or y <= 0 or c < 0:
        raise ValueError('invalid recipe input')
    return q / y * c


def aggregate_sales(lines):
    """Positive simple sales only; refunds, combos and pending costs counted separately.
    No currency conversion; monetary values are native POS order currency.
    """
    groups = {}; excluded = {'refund_or_nonpositive': 0, 'combo': 0}
    for row in lines:
        qty, revenue = number(row['qty']), number(row['revenue'])
        if row['refund'] or qty <= 0 or revenue < 0:
            excluded['refund_or_nonpositive'] += 1; continue
        if row['combo']:
            excluded['combo'] += 1; continue
        key = (row['product_id'], row['currency'])
        g = groups.setdefault(key, dict(product_id=key[0], currency=key[1], name=row['name'], qty=Decimal(0), revenue=Decimal(0), covered_revenue=Decimal(0), cost=Decimal(0), pending=0, covered=0))
        g['qty'] += qty; g['revenue'] += revenue
        if not row['computed']:
            g['pending'] += 1; continue
        cost = number(row['cost'])
        if cost < 0:
            g['pending'] += 1; continue
        g['covered'] += 1; g['covered_revenue'] += revenue; g['cost'] += cost
    results=[]
    for g in groups.values():
        margin = g['covered_revenue']-g['cost']
        ratio = g['cost']/g['covered_revenue']*100 if g['covered_revenue']>0 else None
        g.update(margin=margin if g['covered'] else None, cost=g['cost'] if g['covered'] else None, cost_ratio=ratio)
        results.append({k:float(v) if isinstance(v,Decimal) else v for k,v in g.items()})
    return {'rows':sorted(results,key=lambda r:(r['currency'], -r['revenue'],r['product_id'])),'excluded':excluded}

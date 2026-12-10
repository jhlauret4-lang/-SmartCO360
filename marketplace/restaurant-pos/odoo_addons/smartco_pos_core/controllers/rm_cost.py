"""RM05 read-only management adapter. Odoo owns recipes, inventory and procurement."""
from datetime import datetime, timedelta, timezone
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .rm import context, candidates
from .ux45 import response
from .rm_native import require_fields
from ..rm_cost_contract import ingredient_cost, aggregate_sales, number

LIMIT=2000

def cost_context(config_id):
    env,c=context(config_id)
    if not str(release.version).startswith('20.0') or not env.user.has_group('stock.group_stock_manager'):
        raise AccessError('V20 and stock manager required')
    return env,c


def bounded(model,domain,limit=LIMIT):
    records=model.search(domain,limit=limit+1,order='id')
    if len(records)>limit:raise ValidationError('Projection too large; narrow scope')
    return records


def recipe_data(env,c,p):
    model=env['mrp.bom']; require_fields(model,['uom_id','product_qty','bom_line_ids','operation_ids','byproduct_ids','type','company_id','write_date','picking_type_id'])
    require_fields(p,['uom_id','standard_price','cost_currency_id'])
    # Native selection; operation-type-specific BoMs need an explicit manufacturing configuration.
    bom=model._bom_find(p,company_id=env.company.id)[p]
    if not bom:return {'bom':None,'ingredients':[],'estimate':None,'reason':'Aucune nomenclature native accessible'}
    if len(bom.bom_line_ids)>200:raise ValidationError('Too many recipe lines')
    batch=bom.uom_id._compute_quantity(bom.product_qty,p.uom_id,round=False)
    if number(batch)<=0:raise ValidationError('Invalid yield')
    reason=[]; rows=[]; total=0
    if bom.operation_ids or bom.byproduct_ids or bom.picking_type_id:reason.append('Opérations, coproduits ou type de fabrication spécifique')
    if bom.company_id and bom.company_id!=env.company:raise AccessError('Wrong BoM company')
    for line in bom.bom_line_ids:
        require_fields(line,['uom_id','product_qty','product_id'])
        if line._skip_bom_line(p):continue
        ing=line.product_id
        require_fields(ing,['uom_id','standard_price','cost_currency_id','company_id'])
        if ing.company_id and ing.company_id!=env.company:raise AccessError('Wrong ingredient company')
        qty=line.uom_id._compute_quantity(line.product_qty,ing.uom_id,round=False)
        if number(qty)<0:raise ValidationError('Invalid ingredient quantity')
        nested=bool(model._bom_find(ing,company_id=env.company.id)[ing])
        if nested:reason.append('Sous-nomenclature non développée')
        unit_cost=None; cost=None
        if ing.cost_currency_id!=env.company.currency_id or number(ing.standard_price)<=0:
            reason.append('Coût ingrédient absent, nul ou devise différente')
        elif not nested:
            unit_cost=ing.standard_price; cost=float(ingredient_cost(qty,batch,unit_cost));total+=cost
        rows.append({'id':line.id,'product_id':ing.id,'name':ing.display_name,'uom':ing.uom_id.name,'qty_per_unit':float(number(qty)/number(batch)),'unit_cost':unit_cost,'cost_per_unit':cost})
    if not rows:reason.append('Nomenclature vide')
    return {'bom':{'id':bom.id,'type':bom.type,'yield':batch,'uom':p.uom_id.name,'updated':str(bom.write_date)},'ingredients':rows,'estimate':None if reason else float(total),'reason':' ; '.join(dict.fromkeys(reason)) or None}


def inventory_data(env,c,ids):
    require_fields(c,['picking_type_id'])
    loc=c.picking_type_id.default_location_src_id
    if not loc or loc.company_id!=env.company or loc.usage!='internal':raise ValidationError('POS internal source location required')
    quants=env['stock.quant'];require_fields(quants,['company_id','location_id','product_id','quantity','reserved_quantity','owner_id'])
    base=[('company_id','=',env.company.id),('location_id','child_of',loc.id),('location_id.usage','=','internal'),('product_id','in',ids)]
    rows=bounded(quants,base+[('owner_id','=',False)])
    totals={}
    for q in rows:
        v=totals.setdefault(q.product_id.id,{'on_hand':0.,'reserved':0.});v['on_hand']+=float(number(q.quantity));v['reserved']+=float(number(q.reserved_quantity))
    orderpoints=env['stock.warehouse.orderpoint'];require_fields(orderpoints,['company_id','location_id','product_id','product_min_qty','product_max_qty','qty_forecast','qty_to_order'])
    ops=bounded(orderpoints,base)
    products=env['product.product'].search([('id','in',ids),('company_id','in',[False,env.company.id])])
    if set(products.ids)!=set(ids):raise AccessError('Ingredient inaccessible')
    return {'location':loc.display_name,'scope':'Emplacement source POS et descendants internes, hors stock de tiers. Peut être partagé entre caisses.','stock':[{'product_id':p.id,'name':p.display_name,'uom':p.uom_id.name,'tracked':p.is_storable,'on_hand':totals.get(p.id,{}).get('on_hand',0),'reserved':totals.get(p.id,{}).get('reserved',0)} for p in products], 'reorder':[{'id':o.id,'product':o.product_id.display_name,'location':o.location_id.display_name,'min':o.product_min_qty,'max':o.product_max_qty,'forecast':o.qty_forecast,'to_order':o.qty_to_order} for o in ops]}


class RMCost(http.Controller):
    @http.route('/smartco/pos/rm/cost/recipe',type='http',auth='user',methods=['GET'])
    def recipe(self,config_id='',product_id=''):
        try:
            env,c=cost_context(config_id);m,d=candidates(env,c);p=m.search(d+[('id','=',int(product_id))],limit=1)
            if not p:raise AccessError('Product not in POS')
            data=recipe_data(env,c,p)
            data.update(product=p.display_name,currency=env.company.currency_id.name)
            # Keep recipe available if inventory rights/configuration fail, never substitute company-wide stock.
            try:data['inventory']=inventory_data(env,c,list({p.id,*[r['product_id'] for r in data['ingredients']]}))
            except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError):data['inventory']=None
            return response(data)
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError):return response({'error':'Recette inaccessible ou contrat natif incompatible'},409)

    @http.route('/smartco/pos/rm/cost/sales',type='http',auth='user',methods=['GET'])
    def sales(self,config_id='',days='7'):
        try:
            env,c=cost_context(config_id);days=int(days)
            if not 1<=days<=90:raise ValidationError('Period must be 1–90 days')
            now=datetime.now(timezone.utc).replace(tzinfo=None);start=now-timedelta(days=days)
            model=env['pos.order.line'];require_fields(model,['order_id','company_id','product_id','qty','price_subtotal','total_cost','is_total_cost_computed','currency_id','combo_parent_id','combo_line_ids','refunded_orderline_id'])
            records=bounded(model,[('company_id','=',env.company.id),('order_id.config_id','=',c.id),('order_id.state','in',['paid','done','invoiced']),('order_id.date_order','>=',start),('order_id.date_order','<',now)])
            raw=[dict(product_id=l.product_id.id,name=l.product_id.display_name,currency=l.currency_id.name,qty=l.qty,revenue=l.price_subtotal,cost=l.total_cost,computed=l.is_total_cost_computed,refund=bool(l.refunded_orderline_id or l.order_id.is_refund_or_negative()),combo=bool(l.combo_parent_id or l.combo_line_ids or l.product_id.type=='combo')) for l in records]
            result=aggregate_sales(raw);result.update(days=days,lines=len(records),start=start.isoformat()+'Z',stop=now.isoformat()+'Z',note='Ventes simples positives ; remboursements et combos exclus et comptés. Coût POS enregistré, pas coût comptable ni consommation matière constatée.')
            return response(result)
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError):return response({'error':'Ventes inaccessibles, période trop large ou contrat natif incompatible'},409)

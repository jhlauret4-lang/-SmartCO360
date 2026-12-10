"""RM10 read-only projections, scoped to explicitly enabled Odoo companies.
No external portal or financial writes. Odoo record rules always apply.
"""
from datetime import datetime, timezone, timedelta
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .ux45 import response
from .rm_cost import bounded, require_fields
from .. import rm_franchise_contract as contract

ERRORS=(AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError)

def group(env,name):
    if not env.user.has_group(name):raise AccessError('Additional role required')

def base():
    env=request.env
    if not str(release.version).startswith('20.0'):raise ValidationError('V20 required')
    group(env,'point_of_sale.group_pos_manager')
    return env

def allowed_companies(env):
    return contract.active_scope(env.context.get('allowed_company_ids'),env.user.company_ids.ids,env.company.id) & set(env.companies.ids)

def company_env(company_id):
    env=base();allowed=allowed_companies(env)
    contract.authorized([company_id],allowed)
    c=env['res.company'].search([('id','=',company_id)],limit=1)
    if not c:raise AccessError('Company not readable')
    return c.with_company(c).with_context(allowed_company_ids=[c.id]).env

def names(env):
    allowed=allowed_companies(env)
    return env['res.company'].search([('id','in',list(allowed))],order='id',limit=51)

class RMFranchise(http.Controller):
    @http.route('/smartco/pos/rm/network/scope',type='http',auth='user',methods=['GET'])
    def scope(self):
        try:
            env=base(); companies=names(env)
            if len(companies)>50:raise ValidationError('Too many companies')
            rows=[]
            for c in companies:
                ce=company_env(c.id)
                sites=bounded(ce['pos.config'],[('company_id','=',c.id),('active','=',True)],100)
                rows.append({'id':c.id,'name':c.name,'currency':c.currency_id.name,'sites':[{'id':s.id,'name':s.name} for s in sites]})
            return response({'companies':rows,'active_company':env.company.id,'scope':'Sociétés activées dans la session Odoo, pas un périmètre contractuel de franchise.'})
        except ERRORS:return response({'error':'Périmètre réseau inaccessible'},409)

    @http.route('/smartco/pos/rm/network/benchmark',type='http',auth='user',methods=['GET'])
    def benchmark(self,sites='',days='7',rate='0',fixed='0'):
        try:
            env=base();selected=contract.ids(sites);days=int(days)
            if days not in (7,14,30):raise ValueError('Invalid period')
            stop=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0,tzinfo=None);start=stop-timedelta(days=days)
            visible=env['pos.config'].search([('id','in',selected),('active','=',True),('company_id','in',list(allowed_companies(env)))])
            if set(visible.ids)!=set(selected):raise AccessError('Site outside scope')
            ss=[];orders=[]
            for cid in sorted(set(visible.mapped('company_id').ids)):
                ce=company_env(cid); model=ce['pos.order']; require_fields(model,['company_id','config_id','date_order','state','amount_total','amount_tax','currency_id'])
                configs=ce['pos.config'].search([('id','in',selected),('company_id','=',cid),('active','=',True)])
                for s in configs:
                    require_fields(s,['currency_id']);ss.append({'company_id':cid,'company':ce.company.name,'site_id':s.id,'site':s.name,'currency':s.currency_id.name})
                for o in bounded(model,[('company_id','=',cid),('config_id','in',configs.ids),('state','in',['paid','done','invoiced']),('date_order','>=',start),('date_order','<',stop)],2000-len(orders)):
                    # Reject currency drift instead of silently aggregating incompatible sales.
                    orders.append({'company_id':cid,'site_id':o.config_id.id,'currency':o.currency_id.name,'order_id':o.id,'ht':contract.decimal(o.amount_total)-contract.decimal(o.amount_tax),'ttc':o.amount_total})
            if {s['site_id'] for s in ss}!=set(selected):raise AccessError('Site scope changed')
            groups=contract.benchmark(ss,orders)
            report={'groups':groups,'start':start.isoformat()+'Z','stop':stop.isoformat()+'Z','basis':'Ventes POS signées, HT = TTC − TVA native, jours UTC complets. Ni CA comptable rapproché, ni assiette contractuelle. Devises séparées.'}
            if contract.decimal(fixed) and len({g['currency'] for g in groups})!=1:raise ValueError('Fixed fee requires common currency')
            royalties=[{'site_id':g['site_id'],'currency':g['currency'],**contract.royalty(g['total_ht'],rate,fixed)} for g in groups]
            return response({**report,'royalties':royalties,'handover':contract.scope_export(report)})
        except ERRORS:return response({'error':'Comparaison refusée, devise différente ou période trop volumineuse'},409)

    @http.route('/smartco/pos/rm/network/catalog',type='http',auth='user',methods=['GET'])
    def catalog(self,company_id=''):
        try:
            env=company_env(int(company_id));group(env,'purchase.group_purchase_manager');m=env['product.supplierinfo'];require_fields(m,['company_id','partner_id','product_tmpl_id','product_id','min_qty','price','currency_id','delay','date_start','date_end'])
            today=datetime.now(timezone.utc).date();scope=[('company_id','in',[False,env.company.id]),('product_tmpl_id.company_id','in',[False,env.company.id]),('product_tmpl_id.purchase_ok','=',True),('product_tmpl_id.active','=',True),('partner_id.company_id','in',[False,env.company.id])]
            rows=bounded(m,scope+[ '|',('date_start','=',False),('date_start','<=',today),'|',('date_end','=',False),('date_end','>=',today)],500)
            offers=[]
            for r in rows:
                if r.product_id and (r.product_id.company_id and r.product_id.company_id!=env.company or not r.product_id.active):continue
                if not contract.valid_offer(r.date_start,r.date_end,today):continue
                offers.append({'id':r.id,'supplier':r.partner_id.display_name,'product':r.product_id.display_name if r.product_id else r.product_tmpl_id.display_name,'category':r.product_tmpl_id.categ_id.display_name,'min_qty':str(contract.decimal(r.min_qty)),'price':str(contract.decimal(r.price)),'currency':r.currency_id.name,'delay':r.delay,'uom':next((r[f].name for f in ('product_uom_id','uom_id') if f in r._fields and r[f]),None),'shared':not bool(r.company_id)})
            replenishment=None
            if env.user.has_group('stock.group_stock_manager'):
                op=env['stock.warehouse.orderpoint'];require_fields(op,['company_id','product_id','location_id','qty_to_order'])
                needs=bounded(op,[('company_id','=',env.company.id),('location_id.usage','=','internal')],500)
                replenishment=[{'id':n.id,'product':n.product_id.display_name,'location':n.location_id.display_name,'qty':str(contract.decimal(n.qty_to_order)),'uom':n.product_id.uom_id.name} for n in needs if contract.decimal(n.qty_to_order)>0 and (not n.product_id.company_id or n.product_id.company_id==env.company)]
            return response({'offers':offers,'replenishment':replenishment,'agreements_available':'purchase.requisition' in env,'note':'Tarifs fournisseurs déclarés, sans comparaison automatique entre unités, remises, devises ou variantes. Aucun achat groupé ni commande créée.'})
        except ERRORS:return response({'error':'Catalogue fournisseur inaccessible ou contrat V20 incompatible'},409)

    @http.route('/smartco/pos/rm/network/partners',type='http',auth='user',methods=['GET'])
    def partners(self,company_id='',tag_id=''):
        try:
            env=company_env(int(company_id));group(env,'sales_team.group_sale_manager');p=env['res.partner'];require_fields(p,['company_id','category_id','is_company','active'])
            tags=bounded(env['res.partner.category'],[],200)
            rows=[]
            if tag_id:
                tag=contract.ids(tag_id,1)[0]
                if tag not in tags.ids:raise AccessError('Tag inaccessible')
                rows=[{'id':r.id,'name':r.name} for r in bounded(p,[('company_id','in',[False,env.company.id]),('active','=',True),('is_company','=',True),('category_id','in',[tag])],200)]
            return response({'tags':[{'id':t.id,'name':t.display_name} for t in tags],'partners':rows,'note':'Annuaire interne filtré par étiquette Odoo choisie ; aucune habilitation externe ni qualification automatique.'})
        except ERRORS:return response({'error':'Annuaire inaccessible'},409)

    @http.route('/smartco/pos/rm/network/kit',type='http',auth='user',methods=['GET'])
    def kit(self,company_id=''):
        try:
            env=company_env(int(company_id));group(env,'sales_team.group_sale_manager');m=env['product.template'];require_fields(m,['smartco_restaurant_equipment','sale_ok','company_id','active'])
            rows=bounded(m,[('company_id','in',[False,env.company.id]),('smartco_restaurant_equipment','=',True),('sale_ok','=',True),('active','=',True)],200)
            return response({'items':[{'id':r.id,'name':r.name} for r in rows],'active_company':request.env.company.id,'note':'PIM Business Kit natif. Création de devis via le configurateur existant, dans la société active uniquement.'})
        except ERRORS:return response({'error':'PIM inaccessible'},409)

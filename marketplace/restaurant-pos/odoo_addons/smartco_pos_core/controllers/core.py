import json
from pathlib import Path
from odoo import http, fields
from odoo.http import request
from odoo.exceptions import AccessError, ValidationError, UserError

# Explicit field allowlist; never expose arbitrary ORM calls or use sudo.
FIELDS = {
 'ir.attachment':['id'],
 'account.journal':['id'],
 'product.supplierinfo': ['id'], 'res.partner.category':['id'], 'purchase.requisition':['id'],
 'pos.order': ['name','state','amount_total','date_order','table_id','config_id','session_id','amount_paid'], 'pos.order.line':['product_id','qty','price_subtotal'],
 'pos.session':['name','state','config_id'], 'pos.config':['name','company_id'], 'pos.payment':['amount','payment_method_id'],
 'pos.payment.method':['name'], 'restaurant.floor':['name'], 'restaurant.table':['display_name','table_number','seats','floor_id','floor_plan_layout'],
 'product.product':['name','default_code','lst_price','pos_categ_ids'], 'product.template':['name','list_price'], 'pos.category':['name'],
 'account.tax':['name','amount'], 'product.pricelist':['name'], 'res.users':['name'], 'res.groups':['name'], 'res.company':['name'],
 'calendar.event':['name','start','stop','smartco_covers','smartco_table_id','smartco_pos_config_id'], 'res.partner':['name'], 'stock.quant':['product_id','location_id','quantity'],
 'stock.move':['product_id','state'], 'stock.warehouse':['name'], 'stock.warehouse.orderpoint':['product_id','location_id'], 'uom.uom':['name'], 'mrp.bom':['product_tmpl_id','product_qty'], 'mrp.bom.line':['product_id','product_qty'],
 'purchase.order':['name','state','amount_total'], 'purchase.order.line':['product_id','product_qty'], 'stock.picking':['name','state'],
 'account.move':['name','state','move_type','amount_total'], 'account.move.line':['name','debit','credit'], 'account.payment':['name','amount','state'],
 'account.bank.statement.line':['date','amount'], 'hr.employee':['name'], 'hr.attendance':['employee_id','check_in','check_out'],
 'crm.lead':['name','stage_id'], 'loyalty.program':['name'], 'loyalty.card':['program_id','points'], 'loyalty.rule':['program_id'], 'loyalty.reward':['program_id'],
 'sale.order':['name','state','amount_total','smartco_channel'], 'sale.order.line':['product_id','product_uom_qty'], 'payment.transaction':['reference','state','amount'],
 'pos.prep.order':['pos_order_id','create_date'], 'pos.prep.line':['prep_order_id','product_id','quantity','cancelled'], 'restaurant.order.course':['order_id','name','index','fired','fired_date'],
 'smartco.pos.preparation':['line_id','station','state'], 'smartco.pos.audit.event':['event_key','digest'], 'smartco.pos.edge.event':['event_key','state'],
 'smartco.pos.device':['name','kind'], 'smartco.pos.shift':['employee_id','start','stop'], 'smartco.pos.menu.item':['product_id','published'], 'smartco.pos.channel.event':['provider','external_ref']}
MAPPING=json.loads((Path(__file__).parent.parent/'mapping.json').read_text())

def model(name):
    if name not in FIELDS or name not in request.env: raise ValidationError('Modèle indisponible')
    return request.env[name].with_context(allowed_company_ids=[request.env.company.id])

def domain(m):
    scoped={'restaurant.floor':'pos_config_ids.company_id','restaurant.table':'floor_id.pos_config_ids.company_id','calendar.event':'smartco_pos_config_id.company_id','pos.prep.order':'pos_order_id.company_id','pos.prep.line':'prep_order_id.pos_order_id.company_id','restaurant.order.course':'order_id.company_id'}
    if m._name in scoped:return [(scoped[m._name],'=',request.env.company.id)]
    return [('company_id','=',request.env.company.id)] if 'company_id' in m._fields else []

def record(name, ident):
    m=model(name); r=m.search([('id','=',int(ident))]+domain(m),limit=1)
    if not r: raise AccessError('Objet inaccessible')
    return r

class Core(http.Controller):
    @http.route('/smartco/pos/projection',type='http',auth='user',methods=['GET'])
    def projection(self,screen='',**kw):
        row=next((x for x in MAPPING if x['screen']==screen),None)
        if screen in ('Franchise','SmartCo Accounting'):return request.make_json_response({'error':'Utiliser les projections dédiées et leurs habilitations'},status=403)
        if not row: return request.make_json_response({'error':'Écran inconnu'},status=404)
        result=[]
        for name in row['models']:
            if name=='ir.attachment':
                result.append({'model':name,'error':'Utiliser la recherche documentaire dédiée'});continue
            try:
                m=model(name); fs=[f for f in FIELDS[name] if f in m._fields]
                result.append({'model':name,'fields':fs,'missing_fields':list(set(FIELDS[name])-set(fs)), 'rows':m.search_read(domain(m),fs,limit=50)})
            except (AccessError,ValidationError): result.append({'model':name,'error':'Indisponible ou accès refusé'})
        return request.make_json_response({'company':request.env.company.id,'models':result,'limit':50},headers=[('Cache-Control','no-store')])

    @http.route('/smartco/pos/command',type='http',auth='user',methods=['POST'],csrf=True)
    def command(self,action='',record_id='',value='',**kw):
        # No payment confirmation, fiscal posting or stock quantity override.
        try:
            with request.env.cr.savepoint():
                if action in ('purchase.confirm','sale.confirm'):
                    from .transactions import execute
                    execute(action,record_id)
                elif action=='contact.create':
                    if not value.strip() or len(value)>200: raise ValidationError('Nom invalide')
                    model('res.partner').create({'name':value.strip(),'company_id':request.env.company.id})
                elif action=='preparation.advance':
                    raise ValidationError('Utiliser la transition KDS versionnée UX44')
                elif action=='menu.publish': record('smartco.pos.menu.item',record_id).write({'published':value=='true'})
                else: raise ValidationError('Commande non autorisée')
            return request.make_json_response({'ok':True})
        except (AccessError,ValidationError,UserError): return request.make_json_response({'error':'Commande refusée ou invalide'},status=400)

    @http.route('/smartco/pos/csrf',type='http',auth='user',methods=['GET'])
    def csrf(self):
        return request.make_json_response({'token':request.csrf_token()},headers=[('Cache-Control','no-store')])

"""RM W0-W7: manager-only staging intake and scoped read projections.
No external webhook, no fiscal calculation, no automatic order/booking.
"""
import json
from psycopg2 import IntegrityError
from datetime import datetime, timezone, timedelta
from odoo import http, fields, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .core import record
from .ux45 import response, read_rows
from ..rm_contract import normalize, existing_result, metrics, utc

LIMIT=500
CAPABILITIES={
 'pos.config':['company_id','floor_ids','iface_available_categ_ids'],
 'product.product':['available_in_pos','pos_categ_ids','company_id'],
 'product.combo':['combo_item_ids'], 'product.template.attribute.value':['price_extra'],
 'restaurant.table':['floor_id','seats','table_number','floor_plan_layout','parent_id','parent_side'], 'calendar.event':['start','stop','smartco_table_id','smartco_pos_config_id'],
 'pos.order':['session_id','state','amount_total','amount_paid','currency_id','date_order'],
 'pos.order.line':['order_id','product_id','qty','total_cost','is_total_cost_computed'], 'pos.payment':['pos_order_id','amount'],
 'pos.session':['config_id','state','move_ids'], 'stock.picking':['state'], 'mrp.bom':['bom_line_ids','uom_id','product_qty'], 'mrp.bom.line':['uom_id','product_qty','product_id'], 'stock.quant':['location_id','quantity','reserved_quantity'], 'stock.warehouse.orderpoint':['qty_to_order','qty_forecast'], 'uom.uom':['name'],
 'account.move':['state','line_ids'], 'smartco.pos.channel.event':['provider','external_ref','payload','config_id'],
 'smartco.pos.preparation':['config_id','station','state','write_date'],
 'restaurant.order.course':['order_id','name','index','fired','fired_date','line_ids'],
 'pos.prep.order':['pos_order_id','prep_line_ids'], 'pos.prep.line':['prep_order_id','pos_order_line_id','quantity','cancelled'],
}
MODULES=['point_of_sale','pos_restaurant','pos_self_order','pos_preparation_display','pos_hr','l10n_fr_pos_cert','mrp','stock','purchase','account','calendar','pos_stripe','pos_adyen','pos_iot']

def context(config_id):
    env=request.env
    if not str(release.version).startswith('20.0') or not env.user.has_group('point_of_sale.group_pos_manager'):raise AccessError('Manager only')
    if not str(config_id).isdigit() or not 0<int(config_id)<2147483648:raise ValidationError('Invalid configuration')
    c=record('pos.config',config_id)
    if c.company_id!=env.company or not c.active:raise AccessError('Wrong configuration')
    return c.env,c

def candidates(env,c):
    p=env['product.product']; required={'available_in_pos','company_id','pos_categ_ids','active','sale_ok'}
    if not required<=set(p._fields) or not {'iface_available_categ_ids','limit_categories'}<=set(c._fields):raise ValidationError('Catalog contract missing')
    d=[('active','=',True),('sale_ok','=',True),('available_in_pos','=',True),('company_id','in',[False,env.company.id])]
    # Follow the native V20 product-template loader restriction; no stock availability inference.
    if c.limit_categories:d.append(('pos_categ_ids','in',c.iface_available_categ_ids.ids))
    # Empty restricted category set deliberately returns no candidate product.
    return p,d

def tables(env,c):
    from ..rm_service_contract import layout_projection
    batch=read_rows(env,'restaurant.table',[('floor_id','in',c.floor_ids.ids)],['display_name','table_number','seats','floor_id','floor_plan_layout'],LIMIT)
    batch['rows']=[layout_projection(r) for r in batch['rows']]
    return batch

def requests_domain(env,c):return [('company_id','=',env.company.id),('config_id','=',c.id),('provider','in',['rm:'+x for x in ('web','qr','ivr','whatsapp','aggregator','counter')])]

class RM(http.Controller):
    @http.route('/smartco/pos/rm/capabilities',type='http',auth='user',methods=['GET'])
    def capabilities(self,config_id=''):
        try:
            env,c=context(config_id)
            try: installed={r['name']:r['state'] for r in env['ir.module.module'].search_read([('name','in',MODULES)],['name','state'])}
            except AccessError:installed={}
            return response({'version':release.version,'config_id':c.id,'modules':{m:installed.get(m,'non vérifié') for m in MODULES},'models':{n:{'present':n in env,'missing':[f for f in fs if n not in env or f not in env[n]._fields]} for n,fs in CAPABILITIES.items()},'native_methods':{m:callable(getattr(env['pos.order'],m,None)) for m in ('sync_from_ui','create_from_ui','action_pos_order_paid')},'intake_staging':request.db.startswith('smartco_test_') and str(release.version).startswith('20.0')})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):return response({'error':'Audit inaccessible'},403)
    @http.route('/smartco/pos/rm/catalog',type='http',auth='user',methods=['GET'])
    def catalog(self,config_id=''):
        try:
            env,c=context(config_id); p,d=candidates(env,c)
            fields_catalog=['name','pos_categ_ids','display_name','type','product_tmpl_id','to_weight','attribute_line_ids','combo_ids','pos_optional_product_ids','color','pos_sequence']
            products=read_rows(env,p._name,d,[f for f in fields_catalog if f in p._fields],LIMIT)
            cats=sorted({cid for row in products['rows'] for cid in row['pos_categ_ids']})
            return response({'products':products,'categories':read_rows(env,'pos.category',[('id','in',cats)],['name'],LIMIT),'tables':tables(env,c),'price_confirmed':False,'availability_confirmed':False})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):return response({'error':'Catalogue natif indisponible'},409)
    @http.route('/smartco/pos/rm/intake',type='http',auth='user',methods=['POST'],csrf=True)
    def intake(self,config_id='',payload='',**kw):
        try:
            env,c=context(config_id)
            if not request.db.startswith('smartco_test_') or not str(release.version).startswith('20.0'):raise AccessError('Staging V20 only')
            if len(payload)>16000:raise ValueError('Payload limit')
            data=normalize(json.loads(payload)); m=env['smartco.pos.channel.event']; provider='rm:'+data['channel']
            if data['reference'].startswith(('ivr-', 'whatsapp-', 'web-')):
                if data['reference'].startswith('web-') and data['kind']!='reservation_request':raise ValidationError('Public booking request only')
                if data['channel'] not in ('ivr','whatsapp','web') or not data['reference'].startswith(data['channel']+'-') or not m.search_count([('company_id','=',env.company.id),('config_id','=',c.id),('provider','=','rm-inbox:'+data['channel']),('external_ref','=',data['reference'])]):
                    raise ValidationError('Source message absent or inaccessible')
            with env.cr.savepoint():
                # Lock keyed to scope; serialize requests through this endpoint only.
                lock=f'smartco-rm:{env.company.id}:{c.id}:{provider}:{data["reference"]}'
                env.cr.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(lock,))
                criteria=requests_domain(env,c)+[('provider','=',provider),('external_ref','=',data['reference'])]
                old=existing_result(m.search_read(criteria,['payload'],limit=2),data)
                if old:
                    linked=m.browse(old).rm_pos_order_id
                    booking=m.browse(old).rm_booking_id
                    return response({'request_id':old,'replayed':True,'status':'pos_linked' if linked else 'booking_linked' if booking else 'pending_review','order_created':bool(linked),'booking_id':booking.id or None})
                if data.get('table_id'):
                    t=env['restaurant.table'].search([('id','=',data['table_id']),('floor_id','in',c.floor_ids.ids)],limit=1)
                    if not t or (data['kind']=='reservation_request' and data['covers']>t.seats):raise ValidationError('Invalid table or capacity')
                if data['kind']=='order_request':
                    p,d=candidates(env,c); ids=[x['product_id'] for x in data['lines']]
                    if set(p.search(d+[('id','in',ids)]).ids)!=set(ids):raise ValidationError('Invalid products')
                else:
                    if utc(data['start'])<=datetime.now(timezone.utc):raise ValidationError('Past reservation')
                rec=m.create({'config_id':c.id,'company_id':env.company.id,'provider':provider,'external_ref':data['reference'],'payload':data})
            return response({'request_id':rec.id,'replayed':False,'status':'pending_review','order_created':False})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,IntegrityError):return response({'error':'Demande refusée, conflit ou contrat incompatible; vérifier et rejouer la même référence'},409)
    @http.route('/smartco/pos/rm/cockpit',type='http',auth='user',methods=['GET'])
    def cockpit(self,config_id=''):
        try:
            env,c=context(config_id)
            incoming=read_rows(env,'smartco.pos.channel.event',requests_domain(env,c),['provider','external_ref','create_date','order_id','rm_pos_order_id','rm_booking_id'],LIMIT)
            kds=read_rows(env,'smartco.pos.preparation',[('company_id','=',env.company.id),('config_id','=',c.id),('state','in',['queued','cooking'])],['station','state','write_date','line_id'],LIMIT)
            cutoff=datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(minutes=15)
            late=[r for r in kds['rows'] if r['write_date'] and fields.Datetime.to_datetime(r['write_date'])<cutoff]
            return response({'requests':incoming,'preparation_attention':late,'preparation_truncated':kds['truncated'],'threshold_minutes':15,'note':'Ancienneté du modèle historique de préparation (non natif). Pour les deltas et suites natifs, voir RM03. Aucun diagnostic bancaire.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):return response({'error':'Cockpit indisponible'},409)
    @http.route('/smartco/pos/rm/report',type='http',auth='user',methods=['GET'])
    def report(self,config_id='',start='',stop=''):
        try:
            env,c=context(config_id); a,b=utc(start),utc(stop)
            if not 0<(b-a).total_seconds()<=31*86400:raise ValueError('Range max 31 days')
            d=[('company_id','=',env.company.id),('session_id.config_id','=',c.id),('date_order','>=',a.replace(tzinfo=None)),('date_order','<',b.replace(tzinfo=None))]
            batch=read_rows(env,'pos.order',d,['state','currency_id','amount_total','date_order'],LIMIT)
            return response({'groups':metrics(batch['rows'],batch['truncated']),'truncated':batch['truncated'],'rows':len(batch['rows']),'basis':'Commandes POS paid/done/invoiced, montants signés, non rapprochés comptablement; UTC; moyenne affichée à 2 décimales.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,ArithmeticError):return response({'error':'Rapport indisponible'},409)

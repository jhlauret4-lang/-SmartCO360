from odoo import http, fields
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .core import record

SPECS={'restaurant.table':['floor_id','table_number','floor_plan_layout','write_date'],'pos.config':['floor_ids','iface_available_categ_ids'],'pos.category':['sequence'],'product.combo':['combo_item_ids'],'product.combo.item':['product_id','extra_price'],'pos.order':['session_id','state','amount_total','amount_paid'],'pos.payment':['pos_order_id','payment_method_id','amount'],'smartco.pos.preparation':['config_id','line_id','state','write_date']}
class UX44(http.Controller):
    @http.route('/smartco/pos/ux44/audit',type='http',auth='user',methods=['GET'])
    def audit(self,config_id=''):
        record('pos.config',config_id)
        env=request.env
        if not env.user.has_group('point_of_sale.group_pos_manager'): raise AccessError('Manager requis')
        return request.make_json_response({'models':{n:{'present':n in env,'missing':[f for f in fs if n not in env or f not in env[n]._fields]} for n,fs in SPECS.items()},'payment_methods':{m:callable(getattr(env['pos.order'],m,None)) for m in ['action_pos_order_paid','sync_from_ui','create_from_ui']},'payment_enabled':False},headers=[('Cache-Control','no-store')])
    @http.route('/smartco/pos/ux44/kds',type='http',auth='user',methods=['POST'],csrf=True)
    def kds(self,config_id='',record_id='',expected='',version='',**kw):
        try:
            with request.env.cr.savepoint():
                c=record('pos.config',config_id); r=record('smartco.pos.preparation',record_id)
                if 'pos.prep.order' in r.env:raise ValidationError('Préparation native disponible : utiliser Odoo')
                if r.config_id!=c: raise AccessError('Configuration incompatible')
                r.env.cr.execute('SELECT id FROM smartco_pos_preparation WHERE id=%s FOR UPDATE',(r.id,))
                r.invalidate_recordset(['state','write_date'])
                target={'queued':'cooking','cooking':'ready','ready':'served'}.get(expected)
                if not target or r.state!=expected or fields.Datetime.to_string(r.write_date)!=version: raise ValidationError('Conflit')
                r.write({'state':target})
            return request.make_json_response({'ok':True,'state':target})
        except (AccessError,UserError,ValueError,TypeError): return request.make_json_response({'error':'Transition refusée ou conflit'},status=409)

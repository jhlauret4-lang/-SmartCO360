"""Read-only, configuration-scoped snapshot feed; no payment authorization."""
import hashlib
import json
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError, UserError
from .core import record


def response(data, status=200):
    return request.make_json_response(data, status=status, headers=[('Cache-Control', 'no-store')])


def scope():
    env = request.env
    if not env.user.has_group('point_of_sale.group_pos_manager'):
        raise AccessError('Pilot manager required')
    return env


def read_rows(env, name, domain, fields, limit=200):
    if name not in env:
        raise UserError('Missing model: '+name)
    model = env[name].with_context(allowed_company_ids=[env.company.id])
    missing = set(fields)-set(model._fields)
    if missing:
        raise UserError('Missing fields: '+name+' '+','.join(sorted(missing)))
    rows = model.search_read(domain, fields, limit=limit+1, order='id asc')
    return {'rows': rows[:limit], 'truncated': len(rows)>limit}


class UX45(http.Controller):
    @http.route('/smartco/pos/ux45/configs', type='http', auth='user', methods=['GET'])
    def configs(self):
        try:
            env=scope()
            return response(read_rows(env,'pos.config',[('company_id','=',env.company.id)],['name','company_id']))
        except (AccessError, UserError):
            return response({'error':'Accès pilote refusé ou registre incompatible'},403)

    @http.route('/smartco/pos/ux45/feed', type='http', auth='user', methods=['GET'])
    def feed(self, config_id='', cursor=''):
        try:
            env=scope(); config=record('pos.config',config_id)
            if config.company_id!=env.company: raise AccessError('Company mismatch')
            company=env.company.id
            if 'floor_ids' not in config._fields: raise UserError('floor_ids unavailable')
            sessions=read_rows(env,'pos.session',[('config_id','=',config.id),('state','in',['opening_control','opened','closing_control'])],['name','state','config_id'])
            if sessions['truncated']: raise UserError('Too many sessions')
            orders=read_rows(env,'pos.order',[('company_id','=',company),('session_id','in',[s['id'] for s in sessions['rows']])],['name','state','amount_total','amount_paid','table_id','session_id','write_date'],500)
            tables=read_rows(env,'restaurant.table',[('floor_id','in',config.floor_ids.ids)],['display_name','table_number','floor_id','seats','floor_plan_layout','write_date'])
            from ..rm_service_contract import layout_projection
            tables['rows']=[layout_projection(t) for t in tables['rows']]
            kds=read_rows(env,'smartco.pos.preparation',[('company_id','=',company),('config_id','=',config.id),('state','!=','served')],['line_id','station','state','create_date','write_date'])
            snapshot={'company_id':company,'config_id':config.id,'sessions':sessions,'orders':orders,'tables':tables,'kds':kds,'native_preparation': 'pos.prep.order' in env}
            version=hashlib.sha256(json.dumps(snapshot,sort_keys=True,default=str).encode()).hexdigest()
            return response({'cursor':version,'changed':cursor!=version,**(snapshot if cursor!=version else {})})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):
            return response({'error':'Projection indisponible : droits, établissement ou contrat V20'},409)

    @http.route('/smartco/pos/ux45/reconcile', type='http', auth='user', methods=['GET'])
    def reconcile(self,config_id='',order_id=''):
        try:
            env=scope(); config=record('pos.config',config_id); order=record('pos.order',order_id)
            if order.session_id.config_id!=config: raise AccessError('Wrong POS')
            fs=['state','amount_total','amount_paid','payment_ids','picking_ids','account_move','session_id']
            available=[f for f in fs if f in order._fields]
            data=order.read(available)[0]
            payments=read_rows(env,'pos.payment',[('pos_order_id','=',order.id)],['amount','payment_method_id','pos_order_id'])
            session=order.session_id
            sf=[f for f in ['name','state','move_id'] if f in session._fields]
            return response({'order':data,'payments':payments,'session':session.read(sf)[0], 'missing':sorted(set(fs)-set(available)), 'payment_execution_enabled':False})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):
            return response({'error':'Commande inaccessible ou contrat V20 incompatible'},409)

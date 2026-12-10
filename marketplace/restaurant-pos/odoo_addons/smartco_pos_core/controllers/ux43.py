"""Bounded pilot configuration writes; no payment authorization."""
from odoo import http, fields
from odoo.http import request
from odoo.exceptions import UserError, AccessError, ValidationError
from .core import record

class UX43(http.Controller):
    @http.route('/smartco/pos/ux43/state', type='http', auth='user', methods=['GET'])
    def state(self, config_id=''):
        try:
            config=record('pos.config',config_id)
            env=config.env
            result={}
            specs=[('tables','restaurant.table',['display_name','table_number','seats','floor_plan_layout','write_date']),('products','product.product',['name','lst_price','pos_categ_ids','write_date']),('categories','pos.category',['name','sequence','color','write_date']),('preparation','smartco.pos.preparation',['line_id','station','state','create_date','write_date'])]
            for key,name,fs in specs:
                m=env[name]; d=[]
                if key=='tables':
                    if 'floor_ids' not in config._fields: raise ValidationError('Contrat floor_ids absent')
                    d=[('floor_id','in',config.floor_ids.ids)]
                elif key=='products': d=[('available_in_pos','=',True),('company_id','in',[False,env.company.id])]
                elif key=='preparation': d=[('config_id','=',config.id),('company_id','=',env.company.id)]
                else:
                    if 'iface_available_categ_ids' not in config._fields: raise ValidationError('Contrat catégories absent')
                    d=[('id','in',config.iface_available_categ_ids.ids)]
                result[key]=m.search_read(d,[f for f in fs if f in m._fields],limit=200)
            from ..rm_service_contract import layout_projection
            result['tables']=[layout_projection(t) for t in result['tables']]
            result['native_preparation']='pos.prep.order' in env
            result['combos']={n:list(set(env[n]._fields)&{'name','combo_ids','combo_item_ids','product_id','extra_price'}) for n in ['product.combo','product.combo.item','product.template.attribute.value'] if n in env}
            return request.make_json_response(result,headers=[('Cache-Control','no-store')])
        except (UserError,AccessError,ValueError,KeyError): return request.make_json_response({'error':'Configuration inaccessible ou contrat incompatible'},status=400)

    @http.route('/smartco/pos/ux43/edit',type='http',auth='user',methods=['POST'],csrf=True)
    def edit(self,config_id='',kind='',record_id='',version='',x='',y='',sequence='',**kw):
        try:
            with request.env.cr.savepoint():
                config=record('pos.config',config_id); env=config.env
                if not env.user.has_group('point_of_sale.group_pos_manager'): raise AccessError('Manager requis')
                if kind=='table':
                    raise ValidationError('Utiliser l’éditeur natif Odoo V20 : save_floor_plan')
                elif kind=='category':
                    if not env.user.has_group('base.group_system'): raise AccessError('Catégorie potentiellement partagée : administrateur requis')
                    m=env['pos.category']; d=[('id','in',config.iface_available_categ_ids.ids)]; vals={'sequence':int(sequence)}
                else: raise ValidationError('Type inconnu')
                if not set(vals)<=set(m._fields) or any(v<0 or v>10000 for v in vals.values()): raise ValidationError('Champs incompatibles')
                r=m.search(d+[('id','=',int(record_id))],limit=1)
                if not r: raise AccessError('Objet inaccessible')
                # Lock before checking revision, using fixed ORM table names only.
                table={'table':'restaurant_table','category':'pos_category'}[kind]
                env.cr.execute('SELECT id FROM '+table+' WHERE id=%s FOR UPDATE',(r.id,)); r.invalidate_recordset(['write_date'])
                if fields.Datetime.to_string(r.write_date)!=version: raise ValidationError('Version obsolète')
                r.write(vals)
            return request.make_json_response({'ok':True})
        except (UserError,AccessError,ValueError,AttributeError): return request.make_json_response({'error':'Écriture refusée ou conflit de version'},status=409)

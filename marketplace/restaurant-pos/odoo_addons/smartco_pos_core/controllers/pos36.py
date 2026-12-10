"""Read-only evidence and bounded native operations. No payment fabrication."""
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .core import record, model, domain
from .transactions import execute, ACTIONS

EXTRA = {'session.close': ('pos.session','action_pos_session_closing_control'), 'pos.validate': ('pos.order','action_pos_order_paid'), 'payment.reconcile': ('account.move.line','reconcile')}
GROUPS = {'36.1': ['pos.config','pos.session'], '36.2':['pos.order','pos.order.line'], '36.3':['pos.payment','payment.transaction'], '36.4':['stock.picking','mrp.bom','purchase.order'], '36.5':['account.move','pos.session'], '36.6':['calendar.event','res.partner','sale.order'], '36.7':['smartco.pos.edge.event'], '36.8':['pos.order','account.move']}
class POS36(http.Controller):
    @http.route('/smartco/pos/v36/status',type='http',auth='user',methods=['GET'])
    def status(self):
        result={}
        for wave,names in GROUPS.items():
            result[wave]=[]
            for name in names:
                try:
                    m=model(name); count=m.search_count(domain(m)); result[wave].append({'model':name,'readable':True,'count':count})
                except (AccessError,UserError): result[wave].append({'model':name,'readable':False})
        return request.make_json_response({'company':request.env.company.id,'waves':result,'blocked':{k: {'method_present':n in request.env and callable(getattr(request.env[n],f,None)), 'enabled':False} for k,(n,f) in EXTRA.items()}},headers=[('Cache-Control','no-store')])

    @http.route('/smartco/pos/v36/candidates',type='http',auth='user',methods=['GET'])
    def candidates(self,action=''):
        if action not in ACTIONS: return request.make_json_response({'error':'Action inconnue'},status=400)
        name,method,states=ACTIONS[action]
        try:
            m=model(name); d=domain(m)+[('state','in',list(states))]
            if action=='invoice.post': d.append(('move_type','=','in_invoice'))
            if action=='receipt.validate': d.append(('picking_type_id.code','=','incoming'))
            return request.make_json_response({'company':request.env.company.id,'rows':m.search_read(d,['display_name','state'],limit=100)},headers=[('Cache-Control','no-store')])
        except (AccessError,UserError): return request.make_json_response({'error':'Accès refusé'},status=403)

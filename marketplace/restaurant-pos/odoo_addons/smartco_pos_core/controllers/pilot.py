import json
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .core import record

class Pilot(http.Controller):
    @http.route('/smartco/pos/draft', type='http', auth='user', methods=['POST'], csrf=True)
    def draft(self, session_id='', lines='[]', **kw):
        # GO03: direct ORM creation bypasses unverified native POS synchronization.
        return request.make_json_response({'error':'Brouillon direct désactivé : utiliser le POS natif jusqu’à qualification du contrat V20'},status=503)

    @http.route('/smartco/pos/reconcile',type='http',auth='user',methods=['GET'])
    def reconcile(self,order_id='',**kw):
        o=record('pos.order',order_id)
        fields=['state','amount_total','amount_paid','payment_ids','picking_ids','account_move']
        return request.make_json_response({'order':o.read([f for f in fields if f in o._fields])[0],'missing':[f for f in fields if f not in o._fields]},headers=[('Cache-Control','no-store')])

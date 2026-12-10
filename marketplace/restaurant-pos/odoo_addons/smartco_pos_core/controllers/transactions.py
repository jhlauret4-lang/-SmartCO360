import json
from odoo import http, fields
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .core import record

# Explicit operations only; no generic ORM write, no sudo.
ACTIONS = {
    'purchase.confirm': ('purchase.order','button_confirm',('draft','sent')),
    'sale.confirm': ('sale.order','action_confirm',('draft','sent')),
    'invoice.post': ('account.move','action_post',('draft',)),
    'receipt.validate': ('stock.picking','button_validate',('assigned',)),
}

def execute(action, ident):
    name, method, states = ACTIONS[action]
    rec = record(name, ident)
    if rec.state not in states:
        raise ValidationError('État incompatible')
    if action == 'invoice.post' and rec.move_type != 'in_invoice':
        raise ValidationError('Facture fournisseur uniquement')
    if action == 'receipt.validate' and rec.picking_type_id.code != 'incoming':
        raise ValidationError('Réception entrante uniquement')
    result = getattr(rec, method)()
    if isinstance(result, dict):
        raise ValidationError('Assistant natif requis : terminer dans Odoo')
    expected = {'purchase.confirm': ('purchase','done','to approve'), 'sale.confirm': ('sale','done'), 'invoice.post': ('posted',), 'receipt.validate': ('done',)}[action]
    if rec.state not in expected:
        raise ValidationError('Transition native non confirmée')
    return {'model':name,'id':rec.id,'state':rec.state}

class Transactions(http.Controller):
    @http.route('/smartco/pos/transactions/capabilities',type='http',auth='user',methods=['GET'])
    def capabilities(self):
        return request.make_json_response({'company':request.env.company.id,'actions':{key: name in request.env and callable(getattr(request.env[name],method,None)) for key,(name,method,_) in ACTIONS.items()},'pos_payment_enabled':False},headers=[('Cache-Control','no-store')])

    @http.route('/smartco/pos/transactions/execute',type='http',auth='user',methods=['POST'],csrf=True)
    def transaction(self, action='', record_id='', **kw):
        try:
            with request.env.cr.savepoint():
                if action not in ACTIONS: raise ValidationError('Action inconnue')
                result=execute(action,record_id)
            return request.make_json_response({'ok':True,**result})
        except (AccessError,UserError,ValidationError,ValueError,TypeError,AttributeError):
            return request.make_json_response({'error':'Action refusée, état incompatible ou assistant natif requis'},status=400)

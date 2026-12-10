from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError

MODELS = {'CRM': ('res.partner', ['name']), 'Fidélisation': ('loyalty.program', ['name']), 'Menu digital': ('product.template', ['name', 'list_price']), 'Click & Collect': ('sale.order', ['name', 'state', 'amount_total']), 'Livraison': ('stock.picking', ['name', 'state']), 'Paiement digital': ('pos.payment', ['amount']), 'Franchise': ('res.company', ['name']), 'Business Intelligence': ('pos.order', ['name', 'amount_total', 'state'])}
class Omni(http.Controller):
    @http.route('/smartco/pos/omni/<string:domain>', type='http', auth='user', methods=['GET'])
    def read(self, domain):
        if domain not in MODELS:
            return request.make_json_response({'error':'unknown domain'}, status=404)
        model, fields = MODELS[domain]
        if model not in request.env:
            return request.make_json_response({'error':'module unavailable'}, status=503)
        try:
            records = request.env[model].with_context(allowed_company_ids=[request.env.company.id])
            criteria = [('company_id','=',request.env.company.id)] if 'company_id' in records._fields else []
            if model == 'res.company':
                criteria = [('id','=',request.env.company.id)]
            return request.make_json_response({'records':records.search_read(criteria,fields,limit=100)},headers=[('Cache-Control','no-store')])
        except AccessError:
            return request.make_json_response({'error':'forbidden'},status=403)

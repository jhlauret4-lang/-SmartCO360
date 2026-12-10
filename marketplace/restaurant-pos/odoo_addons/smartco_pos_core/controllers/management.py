from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError

DOMAINS = {
    'Réservations': ('calendar.event', ['name', 'start', 'stop']),
    'Stocks': ('stock.quant', ['product_id', 'location_id', 'quantity']),
    'Recettes': ('mrp.bom', ['product_tmpl_id', 'product_qty']),
    'Achats': ('purchase.order', ['name', 'partner_id', 'state', 'amount_total']),
    'Factures': ('account.move', ['name', 'partner_id', 'state', 'amount_total']),
    'Finance': ('account.move', ['name', 'date', 'state', 'amount_total']),
    'Personnel': ('hr.employee', ['name', 'job_id']),
}
class Management(http.Controller):
    @http.route('/smartco/pos/management/<string:domain>', type='http', auth='user', methods=['GET'])
    def management(self, domain):
        if domain not in DOMAINS:
            return request.make_json_response({'error':'unknown domain'}, status=404)
        model, fields = DOMAINS[domain]
        try:
            records = request.env[model].with_context(allowed_company_ids=[request.env.company.id])
            criteria = [('company_id','=',request.env.company.id)] if 'company_id' in records._fields else []
            if domain == 'Factures':
                criteria.append(('move_type','in',['in_invoice','in_refund']))
            result = records.search_read(criteria, fields, limit=100)
        except AccessError:
            return request.make_json_response({'error':'forbidden'}, status=403)
        return request.make_json_response({'records':result}, headers=[('Cache-Control','no-store')])

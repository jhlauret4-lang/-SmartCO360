from odoo import http
from odoo.http import request
class Catalog(http.Controller):
    @http.route('/smartco/pos/catalog', type='http', auth='user', methods=['GET'])
    def catalog(self):
        if not request.env.user.has_group('point_of_sale.group_pos_user'):
            return request.make_json_response({'error':'forbidden'}, status=403)
        company=request.env.company
        products=request.env['product.product'].search([('available_in_pos','=',True),('company_id','in',[False,company.id])],limit=500)
        return request.make_json_response({'products':[{'id':str(p.id),'name':p.display_name,'category':p.categ_id.display_name,'price':p.lst_price,'tax':sum(p.taxes_id.filtered(lambda t:t.company_id==company and t.amount_type=='percent').mapped('amount'))} for p in products]},headers=[('Cache-Control','no-store')])

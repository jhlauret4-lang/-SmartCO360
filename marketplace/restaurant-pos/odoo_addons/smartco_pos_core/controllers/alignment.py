import json
from pathlib import Path
from odoo import http
from odoo.http import request

class Alignment(http.Controller):
    @http.route('/smartco/pos/alignment',type='http',auth='user',methods=['GET'])
    def alignment(self):
        mapping=json.loads((Path(__file__).parent.parent/'mapping.json').read_text())
        for row in mapping:
            row['availability']={m: m in request.env for m in row['models']}
        return request.make_json_response({'company_id':request.env.company.id,'screens':mapping},headers=[('Cache-Control','no-store')])

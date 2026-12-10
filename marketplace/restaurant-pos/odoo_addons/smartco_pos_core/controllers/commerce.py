import json, os, re
from urllib.request import urlopen, Request
from urllib.parse import urlencode
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError, UserError
from .core import record, model, domain

PLANS={'Essentiel':'ESSENTIEL','Pro':'PRO','Multi-sites':'MULTISITES'}
ITEMS={'Tablette tactile','Imprimante thermique','TPE','Écran cuisine','Routeur de secours','Installation & formation'}
def response(data,status=200):
    return request.make_json_response(data,status=status,headers=[('Cache-Control','no-store')])
def manager():
    if not request.env.user.has_group('point_of_sale.group_pos_manager'): raise AccessError('Manager requis')
def lookup(siret):
    if not re.fullmatch(r'[0-9]{14}',siret): raise ValueError('SIRET invalide')
    with urlopen('https://recherche-entreprises.api.gouv.fr/search?'+urlencode({'q':siret}),timeout=8) as r:
        data=json.load(r)
    for item in data.get('results',[]):
        for site in [item.get('siege') or {},*item.get('matching_etablissements',[])]:
            if site.get('siret')==siret and site.get('etat_administratif')=='A':
                return {'siret':siret,'name':item.get('nom_complet',''),'ape':site.get('activite_principale','')}
    raise ValueError('Établissement actif introuvable')
class Commerce(http.Controller):
    @http.route('/smartco/pos/commerce/lookup',type='http',auth='user',methods=['POST'],csrf=True)
    def search(self,siret='',**kw):
        try: return response(lookup(siret))
        except Exception: return response({'error':'SIRET non confirmé ou service indisponible'},400)
    @http.route('/smartco/pos/commerce/configs',type='http',auth='user',methods=['GET'])
    def configs(self):
        m=model('pos.config'); return response({'configs':m.search_read(domain(m),['name'],limit=100)})
    @http.route('/smartco/pos/commerce/associate',type='http',auth='user',methods=['POST'],csrf=True)
    def associate(self,siret='',config_id='',**kw):
        try:
            manager(); data=lookup(siret)
            with request.env.cr.savepoint():
                rec=record('pos.config',config_id)
                if rec.smartco_siret and rec.smartco_siret!=siret: raise ValueError('Association existante')
                rec.write({'smartco_siret':data['siret']})
            return response({'id':rec.id,'siret':siret,'ape':data['ape']})
        except Exception: return response({'error':'Association refusée ou SIRET non confirmé'},400)
    @http.route('/smartco/pos/commerce/quote',type='http',auth='user',methods=['POST'],csrf=True)
    def quote(self,items='[]',**kw):
        try:
            manager(); values=json.loads(items)
            if not isinstance(values,list) or not values or len(values)>6 or any(not isinstance(x,str) or x not in ITEMS for x in values): raise ValueError()
            with request.env.cr.savepoint():
                lead=model('crm.lead').create({'name':'Projet équipement restaurant','type':'opportunity','company_id':request.env.company.id,'partner_id':request.env.user.partner_id.id,'description':'Équipements : '+', '.join(sorted(set(values)))})
            return response({'id':lead.id})
        except (ValueError,AccessError,UserError): return response({'error':'Demande refusée'},400)
    @http.route('/smartco/pos/commerce/checkout',type='http',auth='user',methods=['POST'],csrf=True)
    def checkout(self,plan='',**kw):
        try:
            manager(); key=os.environ.get('SMARTCO_STRIPE_TEST_KEY',''); price=os.environ.get('SMARTCO_STRIPE_PRICE_'+PLANS[plan],''); origin=os.environ.get('SMARTCO_PUBLIC_ORIGIN','').rstrip('/')
            if not key.startswith('sk_test_') or not price.startswith('price_') or not origin.startswith('https://'): raise ValueError()
            payload={'mode':'subscription','line_items[0][price]':price,'line_items[0][quantity]':'1','success_url':origin+'/?checkout=returned','cancel_url':origin+'/?checkout=cancelled','client_reference_id':str(request.env.company.id),'metadata[company_id]':str(request.env.company.id),'subscription_data[metadata][company_id]':str(request.env.company.id)}
            req=Request('https://api.stripe.com/v1/checkout/sessions',data=urlencode(payload).encode(),headers={'Authorization':'Bearer '+key},method='POST')
            with urlopen(req,timeout=10) as r: data=json.load(r)
            return response({'url':data['url']})
        except Exception: return response({'error':'Checkout test indisponible ou non configuré'},400)

import json, os, hmac, hashlib, time
from urllib.request import Request, urlopen
from odoo import http
from odoo.http import request
from .commerce import response, lookup, manager, PLANS
from .core import record

PROFILES={'56.10A':['tables','reservations','kitchen'],'56.10B':['counter','kitchen'],'56.10C':['counter','pickup','delivery'],'56.21Z':['quotes','events'],'56.30Z':['bar','counter']}
class Commercial40(http.Controller):
    @http.route('/smartco/pos/commerce/profile',type='http',auth='user',methods=['GET'])
    def profile(self,ape='',**kw):
        return response({'ape':ape,'features':PROFILES.get(ape,[]),'review_required':ape not in PROFILES})
    @http.route('/smartco/pos/commerce/provision',type='http',auth='user',methods=['POST'],csrf=True)
    def provision(self,siret='',**kw):
        if not request.env.user.has_group('base.group_system') or os.getenv('SMARTCO_PROVISION_TEST')!='1': return response({'error':'Provisionnement test administrateur uniquement'},403)
        try:
            data=lookup(siret)
            with request.env.cr.savepoint():
                request.env.cr.execute('SELECT pg_advisory_xact_lock(%s)',(int(siret),))
                companies=request.env['res.company'].sudo()
                company=companies.search([('smartco_provision_siret','=',siret)],limit=1)
                if not company: company=companies.create({'name':data['name'],'smartco_provision_siret':siret})
            return response({'id':company.id,'state':'company_created','remaining':['fiscal','users','pos_config','warehouse_review']})
        except Exception: return response({'error':'Provisionnement refusé'},400)
    @http.route('/smartco/pos/commerce/pim',type='http',auth='user',methods=['GET'])
    def pim(self,**kw):
        m=request.env['product.template'].with_context(allowed_company_ids=[request.env.company.id]); return response({'items':m.search_read([('smartco_restaurant_equipment','=',True),('sale_ok','=',True),('company_id','in',[False,request.env.company.id])],['name','list_price','default_code'],limit=100)})
    @http.route('/smartco/pos/commerce/kit',type='http',auth='user',methods=['POST'],csrf=True)
    def kit(self,items='[]',**kw):
        try:
            manager(); ids=json.loads(items)
            if not isinstance(ids,list) or not ids or len(ids)>30 or any(type(i)!=int or i<=0 for i in ids): raise ValueError()
            with request.env.cr.savepoint():
                env=request.env; c=env.company; products=env['product.product'].with_context(allowed_company_ids=[c.id]).search([('product_tmpl_id','in',list(set(ids))),('product_tmpl_id.smartco_restaurant_equipment','=',True),('sale_ok','=',True),('company_id','in',[False,c.id])])
                if len(products)!=len(set(ids)) or len(products.product_tmpl_id)!=len(set(ids)): raise ValueError()
                order=env['sale.order'].with_context(allowed_company_ids=[c.id]).create({'company_id':c.id,'partner_id':env.user.partner_id.id,'order_line':[(0,0,{'product_id':x.id,'product_uom_qty':1}) for x in products]})
            return response({'id':order.id,'name':order.name,'state':order.state})
        except Exception: return response({'error':'Devis refusé ou produit à variantes multiples'},400)
    @http.route('/smartco/pos/stripe/webhook',type='http',auth='public',methods=['POST'],csrf=False)
    def stripe(self,**kw):
        secret=os.getenv('SMARTCO_STRIPE_WEBHOOK_SECRET',''); key=os.getenv('SMARTCO_STRIPE_TEST_KEY',''); raw=request.httprequest.get_data()
        if not secret or not key.startswith('sk_test_') or len(raw)>262144: return response({'error':'Unavailable'},503)
        try:
            parts=[x.split('=',1) for x in request.httprequest.headers.get('Stripe-Signature','').split(',')]; ts=next(v for k,v in parts if k=='t'); digest=hmac.new(secret.encode(),ts.encode()+b'.'+raw,hashlib.sha256).hexdigest()
            if abs(time.time()-int(ts))>300 or not any(k=='v1' and hmac.compare_digest(v,digest) for k,v in parts): raise ValueError()
            event=json.loads(raw); obj=event['data']['object']; typ=event['type']
            if event.get('livemode') is not False: raise ValueError()
            if typ not in ('checkout.session.completed','customer.subscription.updated','customer.subscription.deleted'): return response({'ignored':True})
            sid=obj.get('subscription') if typ.startswith('checkout.') else obj.get('id')
            if not isinstance(sid,str) or not sid.startswith('sub_') or not sid[4:].isalnum(): raise ValueError()
            with urlopen(Request('https://api.stripe.com/v1/subscriptions/'+sid,headers={'Authorization':'Bearer '+key}),timeout=10) as r: sub=json.load(r)
            if sub.get('livemode') is not False: raise ValueError()
            company_id=int(sub['metadata']['company_id']); prices=[i['price']['id'] for i in sub['items']['data']]; plan=next((n for n,k in PLANS.items() if prices==[os.getenv('SMARTCO_STRIPE_PRICE_'+k)]),None)
            if not plan: raise ValueError()
            with request.env.cr.savepoint():
                request.env.cr.execute('SELECT pg_advisory_xact_lock(%s)',(company_id,)); c=request.env['res.company'].sudo().browse(company_id).exists()
                if not c or (c.smartco_stripe_subscription and c.smartco_stripe_subscription!=sid): raise ValueError()
                c.write({'smartco_stripe_subscription':sid,'smartco_subscription_state':sub['status'],'smartco_subscription_plan':plan})
            return response({'received':True})
        except Exception: return response({'error':'Event not applied'},400)

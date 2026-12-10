"""Public customer pilot. Single explicitly selected site, disabled by default.
No native transaction writes; reservations are unconfirmed messages for manager review.
"""
import os, json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from psycopg2 import IntegrityError
from odoo import http, release, SUPERUSER_ID
from odoo.http import request
from odoo.exceptions import AccessError, UserError
from .rm import candidates
from .rm_channels import save_messages
from .ux45 import response
from ..rm_customer_contract import color,publication_ids,token,verify_token,valid_origin,reservation,public_native_link


def setting(key):return os.getenv('SMARTCO_CUSTOMER_'+key,'')


def scope():
    if setting('ENABLED')!='1' or not request.db or not request.db.startswith('smartco_test_') or not str(release.version).startswith('20.0'):raise AccessError('Pilot disabled')
    uid=int(setting('USER_ID')); cid=int(setting('COMPANY_ID')); config=int(setting('CONFIG_ID'))
    if uid==SUPERUSER_ID:raise AccessError('Non-superuser required')
    env=request.env(user=uid,context={'allowed_company_ids':[cid]},su=False)
    if not env.user.active or cid not in env.user.company_ids.ids or not env.user.has_group('point_of_sale.group_pos_manager'):raise AccessError('Account invalid')
    c=env['pos.config'].search([('id','=',config),('company_id','=',cid),('active','=',True)],limit=1)
    if not c:raise AccessError('Site absent')
    return env,c


def identity(c):return f'{request.db}:{c.company_id.id}:{c.id}'

def branding(c):
    return {'name':c.name,'color':color(c.self_ordering_primary_color if 'self_ordering_primary_color' in c._fields else None)}


def zone():
    z=setting('TIMEZONE');ZoneInfo(z);return z


class RMCustomer(http.Controller):
    @http.route('/smartco/customer/menu',type='http',auth='public',methods=['GET'],save_session=False)
    def menu(self,lang='',**kw):
        try:
            env,c=scope(); p,d=candidates(env,c)
            if 'self_order_available' not in p._fields or 'self_ordering_mode' not in c._fields or c.self_ordering_mode not in ('consultation','mobile','kiosk'):raise AccessError('Native publication unavailable')
            languages={l.code:l.name for l in c.self_ordering_available_language_ids if l.active and l.code.split('_')[0] in ('fr','en')} if 'self_ordering_available_language_ids' in c._fields else {}
            selected=lang if lang in languages else (c.self_ordering_default_language_id.code if 'self_ordering_default_language_id' in c._fields and c.self_ordering_default_language_id.code in languages else next(iter(languages),'fr_FR' if env.lang.startswith('fr') else 'en_US'))
            if lang and lang not in languages:raise ValueError('Language not published')
            products=p.with_context(lang=selected).search(d+[('self_order_available','=',True),('id','in',publication_ids(setting('PRODUCT_IDS')))],limit=501,order='id')
            if len(products)>500:raise ValueError('Catalog limit')
            # Public allowlist + native publication flag. Publish only product name and categories; never internal references, descriptions, prices or costs.
            rows=[{'id':r.id,'name':r.name,'categories':[{'id':k.id,'name':k.name} for k in r.pos_categ_ids]} for r in products]
            link=None
            if callable(getattr(c,'_get_self_order_route',None)):
                link=public_native_link(c.self_ordering_mode,c.self_ordering_service_mode if 'self_ordering_service_mode' in c._fields else None,c._get_self_order_route(),c.id,setting('NATIVE_LINK')=='1')
            can_book=setting('BOOKING_ENABLED')=='1' and len(setting('SECRET'))>=32 and valid_origin(setting('ORIGIN'),setting('ORIGIN'))
            return response({**branding(c),'language':selected,'languages':[{'code':k,'name':v} for k,v in languages.items()],'products':rows,'mode':c.self_ordering_mode,'native_url':link,'booking_token':token(setting('SECRET'),identity(c),datetime.now(timezone.utc)) if can_book else None,'timezone':zone() if can_book else None,'allergens_verified':False,'prices_verified':False,'availability_verified':False,'loyalty_native':all(m in env for m in ['loyalty.program','loyalty.card'])})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,ZoneInfoNotFoundError):return response({'error':'Portail indisponible'},503)

    @http.route('/smartco/customer/reservation',type='http',auth='public',methods=['POST'],csrf=False,save_session=False)
    def booking(self,**kw):
        try:
            env,c=scope(); r=request.httprequest
            if setting('BOOKING_ENABLED')!='1' or not valid_origin(r.headers.get('Origin'),setting('ORIGIN')):raise AccessError('Forbidden')
            if r.mimetype!='application/json' or r.content_length is None or not 0<r.content_length<=4096:raise ValueError('Body limit')
            raw=r.get_data(cache=True)
            if len(raw)>4096:raise ValueError('Body limit')
            body=json.loads(raw)
            if not isinstance(body,dict) or set(body)!={'token','request'}:raise ValueError('Unexpected fields')
            now=datetime.now(timezone.utc); ref=verify_token(body['token'],setting('SECRET'),identity(c),now)
            p=reservation(body['request'],now,zone()); message=f"Réservation NON CONFIRMÉE · {p['local']} ({p['zone']}) · UTC {p['start']} · {p['covers']} couvert(s) · Contact : {p['contact']}"
            with env.cr.savepoint():save_messages(env,c,'web',[(ref,message)])
            return response({'accepted':True,'reference':ref,'confirmed':False})
        except AccessError:return response({'error':'Accès refusé'},403)
        except (UserError,ValueError,TypeError,AttributeError,KeyError,IntegrityError,ZoneInfoNotFoundError):return response({'error':'Demande refusée ou résultat incertain. Conserver la référence et contacter le restaurant.'},409)

    @http.route('/smartco/customer/manifest',type='http',auth='public',methods=['GET'],save_session=False)
    def manifest(self,**kw):
        try:
            _,c=scope(); b=branding(c)
            return request.make_response(json.dumps({'id':'/customer.html','name':b['name'],'short_name':b['name'][:24],'start_url':'/customer.html','scope':'/customer.html','display':'standalone','background_color':'#ffffff','theme_color':b['color'],'icons':[{'src':'/icon.svg','sizes':'any','type':'image/svg+xml'}]}),headers=[('Content-Type','application/manifest+json'),('Cache-Control','no-store')])
        except (AccessError,UserError,ValueError,TypeError,AttributeError):return response({'error':'Portail indisponible'},503)

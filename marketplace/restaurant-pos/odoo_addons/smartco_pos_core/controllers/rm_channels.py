"""Single-site staging webhooks. Never create an order or send a payment."""
import os, json, hmac
from odoo import http, release, SUPERUSER_ID
from odoo.http import request
from odoo.exceptions import AccessError, UserError
from psycopg2 import IntegrityError
from .rm import context
from .ux45 import response
from ..rm_channels_contract import valid_meta,valid_basic,whatsapp_messages,speech_message,native_route


def setting(key):return os.getenv('SMARTCO_RM_'+key,'')

def ingress_scope():
    if setting('CHANNELS_ENABLED')!='1' or not request.db.startswith('smartco_test_') or not str(release.version).startswith('20.0'):
        raise AccessError('Staging only')
    uid=int(setting('CHANNEL_USER_ID')); cid=int(setting('CHANNEL_COMPANY_ID')); config=int(setting('CHANNEL_CONFIG_ID'))
    if uid==SUPERUSER_ID:raise AccessError('Dedicated non-superuser required')
    env=request.env(user=uid,context={'allowed_company_ids':[cid]},su=False)
    if not env.user.active or not env.user.has_group('point_of_sale.group_pos_manager') or cid not in env.user.company_ids.ids:raise AccessError('Service account invalid')
    c=env['pos.config'].search([('id','=',config),('company_id','=',cid),('active','=',True)],limit=1)
    if not c:raise AccessError('Invalid scope')
    return env,c


def raw_body():
    r=request.httprequest
    if r.content_length is None or not 0<r.content_length<=65536:raise ValueError('Body limit')
    raw=r.get_data(cache=True)
    if len(raw)>65536:raise ValueError('Body limit')
    return raw


def save_messages(env,c,channel,items):
    m=env['smartco.pos.channel.event']; provider='rm-inbox:'+channel
    for ref,txt in sorted(items):
        env.cr.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(f'{c.company_id.id}:{c.id}:{provider}:{ref}',))
        domain=[('company_id','=',c.company_id.id),('config_id','=',c.id),('provider','=',provider),('external_ref','=',ref)]
        old=m.search(domain,limit=1)
        payload={'kind':'unconfirmed_message','text':txt}
        if old:
            if old.payload!=payload:raise ValueError('Conflicting replay')
        else:m.create({'company_id':c.company_id.id,'config_id':c.id,'provider':provider,'external_ref':ref,'payload':payload})


def voice(text):return response([{'verb':'say','text':text},{'verb':'hangup'}])

class RMChannels(http.Controller):
    @http.route('/smartco/pos/rm/channels',type='http',auth='user',methods=['GET'])
    def channels(self,config_id=''):
        try:
            env,c=context(config_id)
            mode=c.self_ordering_mode if 'self_ordering_mode' in c._fields else None
            service=c.self_ordering_service_mode if 'self_ordering_service_mode' in c._fields else None
            paths=[]
            if mode in ('consultation','mobile','kiosk') and callable(getattr(c,'_get_self_order_route',None)):
                paths.append({'name':'Menu / accueil natif','url':native_route(c._get_self_order_route(),c.id)})
                if mode=='mobile' and service=='table':
                    for t in env['restaurant.table'].search([('floor_id','in',c.floor_ids.ids),('active','=',True)],limit=200):
                        paths.append({'name':str(t.display_name),'url':native_route(c._get_self_order_route(table_id=t.id),c.id)})
            m=env['smartco.pos.channel.event']; domain=[('company_id','=',env.company.id),('config_id','=',c.id),('provider','in',['rm-inbox:ivr','rm-inbox:whatsapp','rm-inbox:web'])]
            rows=m.search_read(domain,['provider','external_ref','payload','create_date'],limit=101,order='id desc')
            refs=[r['external_ref'] for r in rows[:100]]
            reviewed=set(m.search([('company_id','=',env.company.id),('config_id','=',c.id),('provider','in',['rm:ivr','rm:whatsapp','rm:web']),('external_ref','in',refs)]).mapped('external_ref'))
            return response({'mode':mode,'service':service,'links':paths,'inbox':[{'reference':r['external_ref'],'channel':r['provider'].split(':')[1],'text':(r['payload'] or {}).get('text',''),'date':r['create_date'],'reviewed':r['external_ref'] in reviewed} for r in rows[:100]],'truncated':len(rows)>100})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):return response({'error':'Canaux indisponibles'},409)

    @http.route('/smartco/pos/rm/hooks/whatsapp',type='http',auth='public',methods=['GET','POST'],csrf=False,save_session=False)
    def whatsapp(self,**kw):
        try:
            if request.httprequest.method=='GET':
                ingress_scope(); token=setting('WA_VERIFY_TOKEN'); q=request.httprequest.args
                if not token or q.get('hub.mode')!='subscribe' or not hmac.compare_digest(q.get('hub.verify_token',''),token):raise AccessError('Verification failed')
                challenge=q.get('hub.challenge','')
                if not challenge.isascii() or not challenge.isdigit() or len(challenge)>64:raise ValueError('Invalid challenge')
                return request.make_response(challenge,headers=[('Content-Type','text/plain'),('Cache-Control','no-store')])
            raw=raw_body()
            if not valid_meta(raw,request.httprequest.headers.get('X-Hub-Signature-256'),setting('WA_APP_SECRET')):raise AccessError('Signature invalid')
            env,c=ingress_scope(); items=whatsapp_messages(json.loads(raw),setting('WA_PHONE_ID'))
            with env.cr.savepoint():save_messages(env,c,'whatsapp',items)
            return response({'accepted':True})
        except AccessError:return response({'error':'Forbidden'},403)
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,UserError,IntegrityError):return response({'error':'Invalid or conflicting message'},409)

    @http.route('/smartco/pos/rm/hooks/ivr/start',type='http',auth='public',methods=['POST'],csrf=False,save_session=False)
    def ivr_start(self,**kw):
        try:
            if not valid_basic(request.httprequest.headers.get('Authorization'),setting('IVR_USER'),setting('IVR_PASSWORD')):raise AccessError('Auth')
            ingress_scope(); data=json.loads(raw_body())
            if not setting('IVR_ACCOUNT_SID') or data.get('account_sid')!=setting('IVR_ACCOUNT_SID') or not setting('IVR_TO') or data.get('to')!=setting('IVR_TO'):raise AccessError('Account or destination')
            return response([{'verb':'gather','input':['speech'],'timeout':10,'actionHook':'/smartco/pos/rm/hooks/ivr/collect','say':{'text':'Bonjour. Votre demande sera transmise à un responsable. Ne communiquez aucune donnée bancaire. Que souhaitez-vous ?'}}])
        except (AccessError,ValueError,TypeError,AttributeError,UserError):return response({'error':'Forbidden'},403)

    @http.route('/smartco/pos/rm/hooks/ivr/collect',type='http',auth='public',methods=['POST'],csrf=False,save_session=False)
    def ivr_collect(self,**kw):
        try:
            if not valid_basic(request.httprequest.headers.get('Authorization'),setting('IVR_USER'),setting('IVR_PASSWORD')):raise AccessError('Auth')
            env,c=ingress_scope(); data=json.loads(raw_body())
            if not setting('IVR_ACCOUNT_SID') or data.get('account_sid')!=setting('IVR_ACCOUNT_SID') or not setting('IVR_TO') or data.get('to')!=setting('IVR_TO'):raise AccessError('Account or destination')
            try:item=speech_message(data,setting('IVR_ACCOUNT_SID'))
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):return voice('Je ne peux pas confirmer votre demande. Veuillez contacter directement le restaurant.')
            with env.cr.savepoint():save_messages(env,c,'ivr',[item])
            return voice('Votre demande a été transmise pour vérification. Elle ne constitue pas une commande confirmée. Merci.')
        except AccessError:return response({'error':'Forbidden'},403)
        except (ValueError,TypeError,KeyError,AttributeError,UserError,IntegrityError):return response({'error':'Demande non confirmée'},409)

"""RM03: scoped native service projections; optional Calendar staging fallback.
Never writes native POS orders, preparation lines or course firing flags directly.
"""
import os
from datetime import datetime, timezone
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .rm import context, requests_domain
from .ux45 import response, read_rows
from ..rm_service_contract import reservation, table_projection, prep_delta, layout_projection

LIMIT=500
NATIVE_BOOKING=('appointment.type','appointment.resource','restaurant.reservation')

def booking_enabled(env):
    return (os.getenv('SMARTCO_RM_CALENDAR_BOOKING')=='1' and request.db.startswith('smartco_test_')
            and str(release.version).startswith('20.0') and not any(m in env for m in NATIVE_BOOKING))

def scoped_table(env,c,ident):
    t=env['restaurant.table'].search([('id','=',int(ident)),('floor_id','in',c.floor_ids.ids)],limit=1)
    if not t:raise AccessError('Table not in establishment')
    return t

def booking_request(env,c,ident):
    e=env['smartco.pos.channel.event'].search(requests_domain(env,c)+[('id','=',int(ident))],limit=1)
    if not e or e.order_id or e.rm_pos_order_id:raise AccessError('Request unavailable')
    p=e.payload
    if not isinstance(p,dict) or p.get('kind')!='reservation_request' or p.get('reference')!=e.external_ref:raise ValidationError('Wrong request')
    return e,p

def booking_conflict(env,t,a,b):
    # Narrow elevated existence check only: private Calendar events may be invisible
    # to the operator. No details or writes under sudo; physical table already scoped.
    return bool(env['calendar.event'].sudo().search_count([('smartco_table_id','=',t.id),('start','<',b),('stop','>',a)],limit=1))

class RMService(http.Controller):
    @http.route('/smartco/pos/rm/service/floor',type='http',auth='user',methods=['GET'])
    def floor(self,config_id=''):
        try:
            env,c=context(config_id)
            floors=read_rows(env,'restaurant.floor',[('id','in',c.floor_ids.ids)],['name'],LIMIT)
            tables=read_rows(env,'restaurant.table',[('floor_id','in',c.floor_ids.ids)],['display_name','table_number','floor_id','seats','floor_plan_layout','parent_id','parent_side'],LIMIT)
            orders=read_rows(env,'pos.order',[('company_id','=',env.company.id),('config_id','=',c.id),('state','=','draft')],['name','state','table_id','customer_count','duration','amount_total','currency_id','create_date'],LIMIT)
            if any(x['truncated'] for x in (floors,tables,orders)):raise ValidationError('Incomplete floor projection')
            return response({'floors':floors['rows'],'tables':table_projection([layout_projection(t) for t in tables['rows']],orders['rows']),'native_url':f'/pos/ui/{c.id}' if request.db.startswith('smartco_test_') and str(release.version).startswith('20.0') else None,'note':'Brouillons POS visibles uniquement ; une table sans brouillon n’est pas nécessairement disponible.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError):return response({'error':'Salle inaccessible ou contrat natif incompatible'},409)

    @http.route('/smartco/pos/rm/service/bookings',type='http',auth='user',methods=['GET'])
    def bookings(self,config_id=''):
        try:
            env,c=context(config_id)
            # Read only RM reservations; do not expose unrelated Calendar details or customer data.
            ev=env['smartco.pos.channel.event'].search(requests_domain(env,c),limit=LIMIT+1,order='id desc')
            rows=[]
            for e in ev[:LIMIT]:
                p=e.payload or {}
                if p.get('kind')!='reservation_request':continue
                booking=e.rm_booking_id
                rows.append({'id':e.id,'table_id':booking.smartco_table_id.id if booking else p['table_id'],
                             'covers':booking.smartco_covers if booking else p['covers'],
                             'start':booking.start.isoformat()+'Z' if booking else p['start'],
                             'stop':booking.stop.isoformat()+'Z' if booking else p['stop'],
                             'booking_id':booking.id or None,
                             'status':('confirmed' if booking.active else 'cancelled') if booking else 'pending_review'})
            return response({'rows':rows,'truncated':len(ev)>LIMIT,'enabled':booking_enabled(env),'native_booking_models':[m for m in NATIVE_BOOKING if m in env],'note':'File des demandes de réservation ; pas une liste d’attente client confirmée.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError):return response({'error':'Réservations indisponibles'},409)

    @http.route('/smartco/pos/rm/service/check',type='http',auth='user',methods=['GET'])
    def check(self,config_id='',table_id='',covers='',start='',stop=''):
        try:
            env,c=context(config_id)
            if not booking_enabled(env):raise AccessError('Calendar staging disabled')
            p,a,b=reservation(dict(kind='reservation_request',channel='counter',reference='check-only',confirmed=True,table_id=int(table_id),covers=int(covers),start=start,stop=stop),datetime.now(timezone.utc))
            t=scoped_table(env,c,p['table_id'])
            conflict=booking_conflict(env,t,a.replace(tzinfo=None),b.replace(tzinfo=None))
            return response({'capacity_ok':p['covers']<=t.seats,'calendar_conflict':conflict,'note':'Contrôle indicatif, aucune table bloquée ; reconfirmation nécessaire.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError):return response({'error':'Contrôle de créneau indisponible'},409)

    @http.route('/smartco/pos/rm/service/book',type='http',auth='user',methods=['POST'],csrf=True)
    def book(self,config_id='',request_id='',confirmed='',**kw):
        try:
            env,c=context(config_id)
            if not booking_enabled(env) or confirmed!='true':raise AccessError('Staging confirmation required')
            with env.cr.savepoint():
                e,p=booking_request(env,c,request_id)
                # Actual UPDATE forces concurrent transactions on the same row to retry
                # under repeatable-read isolation; no stale snapshot after plain lock.
                env.cr.execute('UPDATE smartco_pos_channel_event SET write_date=write_date WHERE id=%s',(e.id,))
                e.invalidate_recordset(['rm_booking_id','rm_pos_order_id','order_id'])
                if e.order_id or e.rm_pos_order_id:raise ValidationError('Request already linked')
                if e.rm_booking_id:
                    return response({'booking_id':e.rm_booking_id.id,'replayed':True})
                p,a,b=reservation(p,datetime.now(timezone.utc)); t=scoped_table(env,c,p['table_id'])
                env.cr.execute('UPDATE restaurant_table SET write_date=write_date WHERE id=%s',(t.id,));t.invalidate_recordset(['seats','floor_id'])
                if t.floor_id not in c.floor_ids or p['covers']>t.seats:raise ValidationError('Capacity changed')
                a,b=a.replace(tzinfo=None),b.replace(tzinfo=None)
                if booking_conflict(env,t,a,b):raise ValidationError('Table conflict')
                event=env['calendar.event'].create({'name':'Réservation SmartCo','start':a,'stop':b,'smartco_table_id':t.id,'smartco_pos_config_id':c.id,'smartco_covers':p['covers']})
                e._rm_link_booking(event)
                result={'booking_id':event.id,'replayed':False}
            return response(result)
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError):return response({'error':'Réservation refusée : vérifier le créneau, la capacité, les droits ou le mode staging'},409)

    @http.route('/smartco/pos/rm/service/preparation',type='http',auth='user',methods=['GET'])
    def preparation(self,config_id=''):
        try:
            env,c=context(config_id)
            # Scope through POS order, not through an untrusted station or product.
            d=[('pos_order_id.company_id','=',env.company.id),('pos_order_id.config_id','=',c.id),('pos_order_id.session_id.state','in',['opening_control','opened','closing_control'])]
            prep=read_rows(env,'pos.prep.order',d,['pos_order_id','create_date'],LIMIT)
            lines=read_rows(env,'pos.prep.line',[('prep_order_id','in',[p['id'] for p in prep['rows']])],['prep_order_id','pos_order_line_id','product_id','quantity','cancelled'],LIMIT)
            courses=read_rows(env,'restaurant.order.course',[('order_id.company_id','=',env.company.id),('order_id.config_id','=',c.id),('order_id.state','=','draft')],['name','order_id','index','fired','fired_date','line_ids'],LIMIT)
            for line in lines['rows']:line['net_quantity']=prep_delta(line['quantity'],line['cancelled'])
            return response({'orders':prep,'lines':lines,'courses':courses,'native_url':f'/pos/ui/{c.id}' if request.db.startswith('smartco_test_') and str(release.version).startswith('20.0') else None,'note':'Deltas natifs de préparation, pas un état prêt/servi. Envoi, lancement des suites et KDS dans Odoo.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError):return response({'error':'Préparation native inaccessible ou contrat incompatible'},409)

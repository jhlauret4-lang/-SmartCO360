"""RM06/07: manager-scoped projections; manual partner imports, no provider acknowledgement or accounting writes."""
import json
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from decimal import Decimal
from psycopg2 import IntegrityError
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .rm import context, requests_domain
from .rm_cost import bounded, require_fields
from .ux45 import response
from ..rm_delivery_contract import normalize,key,settlement,latest_delivery,menu_engineering,forecast
from ..rm_cost_contract import aggregate_sales,number

LIMIT=2000

def scope(c):return [('company_id','=',c.company_id.id),('config_id','=',c.id)]

def import_enabled():return request.db.startswith('smartco_test_') and str(release.version).startswith('20.0')

def imports(env,c):
    m=env['smartco.pos.channel.event'];rows=bounded(m,scope(c)+[('provider','in',[f'rm-inbox:{k}:{p}' for k in (('delivery','settlement') if env.user.has_group('account.group_account_manager') else ('delivery',)) for p in ('ubereats','deliveroo','other')])])
    result=[]
    for e in rows:
        r=normalize(e.payload)
        if key(r)!=(e.provider,e.external_ref):raise ValidationError('Invalid import identity')
        result.append(r)
    return result

class RMDelivery(http.Controller):
    @http.route('/smartco/pos/rm/delivery/import',type='http',auth='user',methods=['POST'],csrf=True)
    def import_partner(self,config_id='',payload='',confirmed='',**kw):
        try:
            env,c=context(config_id)
            if not import_enabled() or confirmed!='true':raise AccessError('Manual staging import only')
            if len(payload)>50000:raise ValueError('Payload limit')
            data=json.loads(payload)
            if not isinstance(data,list) or not 1<=len(data)<=100:raise ValueError('Batch limit')
            rows=[normalize(x) for x in data];m=env['smartco.pos.channel.event'];seen={}
            for row in rows:
                if row['kind']=='settlement' and not env.user.has_group('account.group_account_manager'):raise AccessError('Accounting manager required')
                k=key(row)
                if k in seen and seen[k]!=row:raise ValueError('Conflicting batch')
                seen[k]=row
            created=0;replayed=0
            with env.cr.savepoint():
                for (provider,reference),row in sorted(seen.items()):
                    env.cr.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(f'{c.company_id.id}:{c.id}:{provider}:{reference}',))
                    old=m.search(scope(c)+[('provider','=',provider),('external_ref','=',reference)],limit=2)
                    if old:
                        if len(old)!=1 or old.payload!=row:raise ValidationError('Conflicting replay')
                        replayed+=1
                    else:
                        m.create({'company_id':c.company_id.id,'config_id':c.id,'provider':provider,'external_ref':reference,'payload':row});created+=1
            return response({'created':created,'replayed':replayed,'note':'Import déclaratif, pas une commande ni un règlement bancaire.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,IntegrityError):return response({'error':'Import refusé : données, droits, conflit ou staging non autorisé'},409)

    @http.route('/smartco/pos/rm/delivery/status',type='http',auth='user',methods=['GET'])
    def status(self,config_id=''):
        try:
            env,c=context(config_id);data=imports(env,c)
            events=latest_delivery([r for r in data if r['kind']=='delivery'])
            finance_access=env.user.has_group('account.group_account_manager')
            statements=[{**r,**settlement(r)} for r in data if r['kind']=='settlement'] if finance_access else []
            # External-only arithmetic; never imply bank settlement or true margin.
            totals={}
            for r in statements:
                g=totals.setdefault((r['platform'],r['currency']),dict(gross=Decimal(0),refund=Decimal(0),commission=Decimal(0),payout=Decimal(0),difference=Decimal(0)))
                for k in g:g[k]+=Decimal(r[k])
            totals=[dict(platform=k[0],currency=k[1],**{n:str(v) for n,v in g.items()},commission_ratio=str((g['commission']/(g['gross']-g['refund'])*100).quantize(Decimal('0.01'))) if g['gross']>g['refund'] else None) for k,g in sorted(totals.items())]
            # Native sales/delivery linked to this configuration through existing channel event only.
            linked=[];seen=set();by_ref={}
            for e in bounded(env['smartco.pos.channel.event'],scope(c)+[('order_id','!=',False)]):
                o=e.order_id
                if o.company_id!=env.company or o.id in seen:continue
                if o.smartco_channel!='delivery':continue
                seen.add(o.id); require_fields(o,['picking_ids','partner_shipping_id','commitment_date'])
                if len(o.picking_ids)>100:raise ValidationError('Too many linked pickings')
                if o.smartco_external_ref:by_ref.setdefault(o.smartco_external_ref,[]).append(o)
                linked.append({'id':o.id,'name':o.name,'state':o.state,'commitment_date':str(o.commitment_date or ''),'carrier':o.carrier_id.display_name if 'carrier_id' in o._fields and o.carrier_id else None,'pickings':[{'name':p.name,'state':p.state,'scheduled':str(p.scheduled_date or '') if 'scheduled_date' in p._fields else None,'driver_assigned':bool(p.driver_id) if 'driver_id' in p._fields else None} for p in o.picking_ids if p.company_id==env.company]})
            carriers=None
            if 'delivery.carrier' in env:
                try:
                    carrier=env['delivery.carrier'];require_fields(carrier,['company_id','name'])
                    carriers=[{'id':ca.id,'name':ca.name,'method':ca.delivery_type if 'delivery_type' in ca._fields else None,'countries':len(ca.country_ids) if 'country_ids' in ca._fields else None,'states':len(ca.state_ids) if 'state_ids' in ca._fields else None} for ca in bounded(carrier,[('company_id','in',[False,env.company.id])],100)]
                except (AccessError,UserError,ValueError,TypeError,AttributeError):carriers=None
            for r in statements:
                matches=by_ref.get(r['platform']+':'+r['order_ref'],[])
                r['odoo_comparison']=None
                if len(matches)==1:
                    o=matches[0]
                    if o.currency_id.name==r['currency'] and o.state=='sale':
                        r['odoo_comparison']={'sale_id':o.id,'gross_difference':str(Decimal(r['gross'])-number(o.amount_total)),'note':'Comparaison TTC brute, pas un rapprochement bancaire'}
            return response({'enabled':import_enabled(),'finance_access':finance_access,'events':events,'statements':statements,'totals':totals,'linked_sales':linked,'carriers':carriers,'native_models':{m:m in env for m in ['delivery.carrier','stock.picking','stock.picking.batch','fleet.vehicle','hr.employee','account.bank.statement.line','account.move']},'note':'Imports déclaratifs non vérifiés auprès des plateformes. Rapprochement arithmétique uniquement, sans lien bancaire ni marge réelle.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError):return response({'error':'Livraison inaccessible ou projection incomplète'},409)

    @http.route('/smartco/pos/rm/management/report',type='http',auth='user',methods=['GET'])
    def report(self,config_id='',sites='',days='7'):
        try:
            env,c=context(config_id);days=int(days)
            if not 7<=days<=31:raise ValueError('Period 7–31 complete UTC days')
            ids=sorted(set(int(x) for x in sites.split(',') if x)) or [c.id]
            if c.id not in ids or len(ids)>10:raise ValueError('Invalid sites')
            cs=env['pos.config'].search([('company_id','=',env.company.id),('active','=',True),('id','in',ids)])
            if set(cs.ids)!=set(ids):raise AccessError('Site outside current company')
            stop=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0,tzinfo=None);start=stop-timedelta(days=days)
            model=env['pos.order'];require_fields(model,['company_id','config_id','date_order','state','amount_total','currency_id','table_id'])
            base=[('company_id','=',env.company.id),('config_id','in',ids)]
            orders=bounded(model,base+[('state','in',['paid','done','invoiced']),('date_order','>=',start),('date_order','<',stop)])
            # Signed native POS totals by site and currency; don't add external statements to these totals.
            group={};daily={};channels={}
            for o in orders:
                k=(o.config_id.id,o.currency_id.name);g=group.setdefault(k,{'site':o.config_id.name,'currency':k[1],'count':0,'total':Decimal(0)})
                g['count']+=1;g['total']+=number(o.amount_total)
                series=daily.setdefault(k,{(start+timedelta(days=i)).date().isoformat():Decimal(0) for i in range(days)})
                series[o.date_order.date().isoformat()]+=number(o.amount_total)
                ch=(k,'table' if o.table_id else 'non attribué');channels[ch]=channels.get(ch,Decimal(0))+number(o.amount_total)
            groups=[{**g,'total':str(g['total']),'average_daily':forecast(list(daily[k].values())),'daily':[{'date':d,'total':str(v)} for d,v in daily[k].items()]} for k,g in sorted(group.items())]
            # Only fully costed simple positive sales; no fake menu cost for missing native costs.
            cost_access=env.user.has_group('stock.group_stock_manager')
            lines=bounded(env['pos.order.line'],[('order_id','in',orders.ids)]) if cost_access else env['pos.order.line'].browse()
            require_fields(env['pos.order.line'],['product_id','qty','price_subtotal','total_cost','is_total_cost_computed','currency_id','combo_parent_id','combo_line_ids','refunded_orderline_id'])
            menu=[];excluded=defaultdict(int)
            for site in (cs if cost_access else []):
                result=aggregate_sales([dict(product_id=l.product_id.id,name=l.product_id.display_name,currency=l.currency_id.name,qty=l.qty,revenue=l.price_subtotal,cost=l.total_cost,computed=l.is_total_cost_computed,refund=bool(l.refunded_orderline_id or l.order_id.is_refund_or_negative()),combo=bool(l.combo_parent_id or l.combo_line_ids or l.product_id.type=='combo')) for l in lines if l.order_id.config_id==site])
                for k,v in result['excluded'].items():excluded[k]+=v
                excluded['incomplete_cost_products']+=sum(bool(r['pending']) for r in result['rows'])
                menu.extend([dict(site=site.name,**r) for r in menu_engineering(result['rows'])])
            stale=bounded(model,base+[('state','=','draft'),('create_date','<',datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(minutes=30))])
            pending=bounded(env['smartco.pos.channel.event'],[('company_id','=',env.company.id),('config_id','in',ids),('provider','in',['rm:'+x for x in ('web','qr','ivr','whatsapp','aggregator','counter')]),('order_id','=',False),('rm_pos_order_id','=',False),('rm_booking_id','=',False)])
            return response({'groups':groups,'channels':[{'site_id':k[0][0],'currency':k[0][1],'channel':k[1],'total':str(v)} for k,v in sorted(channels.items())],'menu':menu,'cost_access':cost_access,'excluded':dict(excluded),'exceptions':{'drafts':[{'id':o.id,'name':o.name,'site':o.config_id.name} for o in stale],'pending_requests':len(pending)},'start':start.isoformat()+'Z','stop':stop.isoformat()+'Z','note':'Ventes POS signées, TTC natif, jours UTC complets. Moyenne quotidienne historique, pas prévision de couverts. Canal table/non attribué uniquement. Menu Engineering sur ventes simples positives entièrement chiffrées; seuil de popularité 70 % de la moyenne et marge unitaire moyenne pondérée.'})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError):return response({'error':'Rapport inaccessible, période trop large ou contrat natif incompatible'},409)

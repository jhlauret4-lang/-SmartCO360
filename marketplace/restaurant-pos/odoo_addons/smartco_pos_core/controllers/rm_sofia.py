"""RM09: scoped, read-only agent snapshots. Optional opt-in LLM, no tools or ERP writes."""
import os, json
from datetime import datetime, timedelta, timezone
from collections import Counter, defaultdict
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.error import URLError
from decimal import Decimal
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .rm import context, requests_domain
from .rm_cost import bounded, require_fields
from .ux45 import response
from ..rm_cost_contract import aggregate_sales, number
from ..rm_delivery_contract import menu_engineering
from .. import rm_sofia_contract as contract

LIMIT=2000
ERRORS=(AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError,IndexError)

def group(env,name):
    if not env.user.has_group(name):raise AccessError('Additional role required')

def llm_config():
    if os.getenv('SMARTCO_SOFIA_LLM_ENABLED')!='1':return None
    url=os.getenv('SMARTCO_SOFIA_LLM_BASE_URL',''); key=os.getenv('SMARTCO_SOFIA_LLM_KEY',''); model=os.getenv('SMARTCO_SOFIA_LLM_MODEL','')
    if not key or not model:return None
    try:return (contract.endpoint(url),key,model)
    except ValueError:return None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def summarize(snapshot, cfg):
    url,key,model=cfg
    payload={'model':model,'messages':[{'role':'system','content':'Tu es Sofia, assistante de restaurant. Reformule les indicateurs fournis en français, en distinguant faits, limites et propositions à valider. N’invente aucun chiffre. Ne donne pas d’ordre d’exécution, ne prétends à aucune action ni conformité. Aucun outil.'},{'role':'user','content':json.dumps(contract.llm_payload(snapshot),ensure_ascii=False)}],'max_tokens':500,'stream':False}
    req=Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+key},method='POST')
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=12) as res:
        return contract.parse_completion(res.read(65537))

def snapshot(config_id,agent,days):
    if agent not in contract.AGENTS:raise ValueError('Unknown agent')
    env,c=context(config_id)
    if not str(release.version).startswith('20.0'):raise ValidationError('Odoo V20 required')
    days=int(days)
    if days not in (7,14,30):raise ValueError('Invalid period')
    now=datetime.now(timezone.utc).replace(tzinfo=None);stop=now.replace(hour=0,minute=0,second=0,microsecond=0);start=stop-timedelta(days=days)
    company=env.company.id; scope=[('company_id','=',company),('config_id','=',c.id)]
    model=env['pos.order']
    base=scope+[('state','in',['paid','done','invoiced']),('date_order','>=',start),('date_order','<',stop)]
    if agent=='director':
        require_fields(model,['company_id','config_id','state','date_order','amount_total','currency_id','create_date'])
        orders=bounded(model,base,LIMIT)
        stale=model.search_count(scope+[('state','=','draft'),('create_date','<',now-timedelta(minutes=30))])
        pending=env['smartco.pos.channel.event'].search_count(requests_domain(env,c)+[('order_id','=',False),('rm_pos_order_id','=',False),('rm_booking_id','=',False)])
        out=contract.director([{'currency':o.currency_id.name,'total':o.amount_total} for o in orders],stale,pending)
    elif agent in ('food','marketing'):
        lines=env['pos.order.line']; require_fields(lines,['company_id','order_id','product_id','qty','refunded_orderline_id','combo_parent_id','combo_line_ids'])
        if agent=='food':
            group(env,'stock.group_stock_manager');require_fields(lines,['price_subtotal','total_cost','is_total_cost_computed','currency_id'])
        records=bounded(lines,[('company_id','=',company),('order_id.config_id','=',c.id),('order_id.state','in',['paid','done','invoiced']),('order_id.date_order','>=',start),('order_id.date_order','<',stop)],LIMIT)
        def excluded(l):return bool(l.refunded_orderline_id or l.order_id.is_refund_or_negative())
        def combo(l):return bool(l.combo_parent_id or l.combo_line_ids or l.product_id.type=='combo')
        if agent=='food':
            data=aggregate_sales([dict(product_id=l.product_id.id,name=l.product_id.display_name,currency=l.currency_id.name,qty=l.qty,revenue=l.price_subtotal,cost=l.total_cost,computed=l.is_total_cost_computed,refund=excluded(l),combo=combo(l)) for l in records]);out=contract.food(menu_engineering(data['rows']),sum(bool(r['pending']) for r in data['rows']))
        else:
            totals=defaultdict(Decimal);names={}
            for l in records:
                if excluded(l) or combo(l) or number(l.qty)<=0:continue
                # Separate variants; no customer-level data.
                k=l.product_id.id;totals[k]+=number(l.qty);names[k]=l.product_id.display_name
            out=contract.marketing([dict(name=names[k],qty=str(totals[k])) for k in sorted(totals,key=lambda k:(-totals[k],k))])
    elif agent=='buyer':
        group(env,'stock.group_stock_manager');group(env,'purchase.group_purchase_manager');require_fields(c,['picking_type_id'])
        loc=c.picking_type_id.default_location_src_id
        if not loc or loc.company_id!=env.company or loc.usage!='internal':raise ValidationError('Missing POS stock location')
        m=env['stock.warehouse.orderpoint'];require_fields(m,['company_id','location_id','product_id','qty_to_order'])
        rows=bounded(m,[('company_id','=',company),('location_id','child_of',loc.id),('location_id.usage','=','internal')],LIMIT)
        out=contract.buyer([dict(name=r.product_id.display_name,to_order=str(number(r.qty_to_order)),uom=r.product_id.uom_id.name) for r in rows])
    elif agent=='planning':
        require_fields(model,['company_id','config_id','state','date_order','amount_total'])
        orders=bounded(model,base+[('amount_total','>',0)],LIMIT)
        out=contract.planning([o.date_order.hour for o in orders if not o.is_refund_or_negative()],days)
    elif agent=='reception':
        m=env['smartco.pos.channel.event'];channels=('ivr','whatsapp','web')
        records=bounded(m,scope+[('provider','in',['rm-inbox:'+ch for ch in channels]),('create_date','>=',start),('create_date','<',stop)],LIMIT)
        refs=records.mapped('external_ref'); reviewed=bounded(m,scope+[('provider','in',['rm:'+ch for ch in channels]),('external_ref','in',refs)],LIMIT)
        seen={(r.provider,r.external_ref) for r in reviewed}; counts=Counter(r.provider.split(':')[1] for r in records if ('rm:'+r.provider.split(':')[1],r.external_ref) not in seen)
        out=contract.reception(counts)
    else:
        group(env,'account.group_account_manager'); m=env['pos.session'];require_fields(m,['config_id','state','move_ids','stop_at'])
        sd=[('config_id','=',c.id)]; closed=bounded(m,sd+[('state','=','closed'),('stop_at','>=',start),('stop_at','<',stop)],LIMIT)
        out=contract.accounting(len(closed),sum(not s.move_ids for s in closed),m.search_count(sd+[('state','=','closing_control')]))
    out.update(config_id=c.id,company_id=company,start=start.isoformat()+'Z',stop=stop.isoformat()+'Z',generated_at=now.isoformat()+'Z',llm_enabled=bool(llm_config()) and request.db.startswith('smartco_test_'))
    return out

class RMSofia(http.Controller):
    @http.route('/smartco/pos/rm/sofia/snapshot',type='http',auth='user',methods=['GET'])
    def agent_snapshot(self,config_id='',agent='',days='7'):
        try:return response(snapshot(config_id,agent,days))
        except ERRORS:return response({'error':'Agent indisponible : droits, périmètre, données ou contrat V20 incompatible.'},409)

    @http.route('/smartco/pos/rm/sofia/summary',type='http',auth='user',methods=['POST'],csrf=True)
    def agent_summary(self,config_id='',agent='',days='7',confirmed='',**kw):
        try:
            if confirmed!='true' or not request.db.startswith('smartco_test_'):raise AccessError('Explicit staging consent required')
            cfg=llm_config()
            if not cfg:raise AccessError('LLM not configured')
            # Recompute using current session ACL, not client-supplied metrics.
            out=snapshot(config_id,agent,days)
            # Limit concurrent LLM calls for same user and agent within transaction.
            request.env.cr.execute('SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))',(f'sofia:{request.env.uid}:{out["config_id"]}:{agent}',))
            if not request.env.cr.fetchone()[0]:raise ValidationError('Agent already running')
            return response({'summary':summarize(out,cfg),'snapshot':out,'mode':'llm_draft','execution_enabled':False})
        except ERRORS+(URLError,OSError,TimeoutError):return response({'error':'Synthèse indisponible ; aucune action métier effectuée.'},409)

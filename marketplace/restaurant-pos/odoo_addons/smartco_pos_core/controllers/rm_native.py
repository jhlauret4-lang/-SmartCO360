"""Experimental native POS bridge. Disabled unless explicitly enabled on staging.
No raw client ORM payload, payments, stock writes or journal postings.
"""
import hmac
import math
import os
from psycopg2 import IntegrityError
from odoo import http, fields, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError, ValidationError
from .rm import context, candidates
from .ux45 import response, read_rows
from ..rm_native_contract import native_request, stable_uuid, quote_digest


def enabled():
    return (os.getenv('SMARTCO_RM_NATIVE_DRAFT') == '1' and request.db.startswith('smartco_test_')
            and str(release.version).startswith('20.0'))


def require_fields(record, names):
    if not set(names) <= set(record._fields):
        raise ValidationError('Native field contract missing')


def scoped_event(env, config, ident):
    ev=env['smartco.pos.channel.event'].search([('id','=',int(ident)),('company_id','=',env.company.id),('config_id','=',config.id),('provider','=','rm:counter')],limit=1)
    if not ev: raise AccessError('Request inaccessible')
    if ev.order_id:raise ValidationError('Request already linked to a sale order')
    data=native_request(ev.payload)
    if data['reference'] != ev.external_ref: raise ValidationError('Reference mismatch')
    return ev,data


def build_quote(env,c,data):
    require_fields(c,['current_session_id','pricelist_id','currency_id','default_fiscal_position_id','use_presets','journal_id','payment_method_ids','cash_rounding','available_pricelist_ids','use_pricelist'])
    session=c.current_session_id
    if not session or session.state!='opened' or session.config_id!=c or not c.journal_id or c.use_presets or c.cash_rounding:
        raise ValidationError('Open session, journal and simple preset-free configuration required')
    if not c.pricelist_id or c.pricelist_id.currency_id!=c.currency_id or (c.pricelist_id.company_id and c.pricelist_id.company_id!=env.company):
        raise ValidationError('Explicit compatible pricelist required')
    if not c.use_pricelist or c.pricelist_id not in c.available_pricelist_ids:
        raise ValidationError('Enable configured default pricelist for this pilot')
    products,domain=candidates(env,c)
    rows=products.search(domain+[('id','in',[l['product_id'] for l in data['lines']])]); by_id={p.id:p for p in rows}
    if set(by_id)!={l['product_id'] for l in data['lines']}:raise ValidationError('Catalog changed')
    order=env['pos.order']; line_model=env['pos.order.line']
    require_fields(order,['uuid','session_id','config_id','company_id','currency_id','pricelist_id','fiscal_position_id','state','lines','amount_total','amount_tax','amount_paid','amount_return','payment_ids','to_invoice','date_order'])
    require_fields(line_model,['uuid','product_id','qty','tax_ids','price_unit','price_subtotal','price_subtotal_incl','discount','order_id'])
    if not callable(getattr(order,'sync_from_ui',None)) or not callable(getattr(order,'_get_order_tax_totals',None)) or not callable(getattr(line_model,'_onchange_product_id',None)):
        raise ValidationError('Native methods unavailable')
    values={'session_id':session.id,'company_id':env.company.id,'pricelist_id':c.pricelist_id.id,'fiscal_position_id':c.default_fiscal_position_id.id or False,'state':'draft','to_invoice':False}
    pseudo=order.new(values)
    if pseudo.currency_id!=c.currency_id or pseudo.config_id!=c:raise ValidationError('Native currency/configuration mismatch')
    native_lines=[]; public_lines=[]; commands=[]
    for item in data['lines']:
        p=by_id[item['product_id']]; require_fields(p,['type','attribute_line_ids','to_weight','pos_optional_product_ids','combo_ids'])
        if p.type=='combo' or p.attribute_line_ids or p.to_weight or p.pos_optional_product_ids or p.combo_ids:
            raise ValidationError('Options, variants, combos and weighed goods must use native POS')
        if p in c._get_special_products() or ('tip_product_id' in c._fields and p==c.tip_product_id):raise ValidationError('Special product forbidden')
        cmd={'product_id':p.id,'qty':item['qty'],'discount':item.get('discount', 0)}
        commands.append((0,0,cmd))
    pseudo.update({'lines':commands})
    for line in pseudo.lines:
        line._onchange_product_id()  # native pricelist and fiscal position logic
        line._onchange_amount_line_all()
        amounts=[line.price_unit,line.price_subtotal,line.price_subtotal_incl]
        if any(not math.isfinite(v) or v<0 for v in amounts):raise ValidationError('Invalid native prices')
        native_lines.append({'product_id':line.product_id.id,'qty':line.qty,'discount':line.discount,'price_unit':line.price_unit,'price_subtotal':line.price_subtotal,'price_subtotal_incl':line.price_subtotal_incl,'tax_ids':[(6,0,line.tax_ids.ids)]})
        public_lines.append({'product_id':line.product_id.id,'name':line.product_id.display_name,'qty':line.qty,'unit_price':line.price_unit,'subtotal':line.price_subtotal,'total':line.price_subtotal_incl,'tax_ids':sorted(line.tax_ids.ids)})
    totals=pseudo._get_order_tax_totals()
    total=totals['total_amount_currency']; tax=totals['tax_amount_currency']
    if not math.isfinite(total) or not math.isfinite(tax) or total<=0:raise ValidationError('Invalid native total')
    quote={'session_id':session.id,'currency':c.currency_id.name,'currency_id':c.currency_id.id,'pricelist_id':c.pricelist_id.id,'fiscal_position_id':c.default_fiscal_position_id.id or False,'lines':public_lines,'total':total,'tax':tax,'availability_confirmed':False}
    values.update(amount_total=total,amount_tax=tax,amount_paid=0,amount_return=0,payment_ids=[],date_order=fields.Datetime.now())
    return quote,values,native_lines


def existing_result(env,c,ev):
    o=ev.rm_pos_order_id
    if not o:return None
    if o.company_id!=env.company or o.config_id!=c:raise AccessError('Linked order scope invalid')
    return {'order_id':o.id,'state':o.state,'replayed':True,'amount_total':o.amount_total,'currency':o.currency_id.name,'native_url':f'/pos/ui/{c.id}'}


class RMNative(http.Controller):
    @http.route('/smartco/pos/rm/native/setup',type='http',auth='user',methods=['GET'])
    def setup(self,config_id=''):
        try:
            env,c=context(config_id)
            fs=['name','type','use_payment_terminal','journal_id']; pm=read_rows(env,'pos.payment.method',[('id','in',c.payment_method_ids.ids)], [f for f in fs if f in env['pos.payment.method']._fields])
            return response({'enabled':enabled(),'company':env.company.name,'config':c.name,'session':c.current_session_id.state if c.current_session_id else 'none','payment_methods':pm,'native_preparation':all(m in env for m in ['pos.prep.order','pos.prep.line']),'payment_api_enabled':False,'native_url':f'/pos/ui/{c.id}' if request.db.startswith('smartco_test_') and str(release.version).startswith('20.0') else None})
        except (AccessError,UserError,ValueError,TypeError,AttributeError):return response({'error':'Configuration inaccessible'},409)

    @http.route('/smartco/pos/rm/native/quote',type='http',auth='user',methods=['POST'],csrf=True)
    def quote(self,config_id='',request_id='',**kw):
        try:
            env,c=context(config_id)
            if not enabled():raise AccessError('Native draft pilot disabled')
            ev,data=scoped_event(env,c,request_id)
            if old:=existing_result(env,c,ev):return response({'existing':old})
            q,_,_=build_quote(env,c,data)
            return response({'quote':q,'digest':quote_digest([request.db,env.company.id,c.id,ev.id],data,q)})
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError):return response({'error':'Chiffrage refusé : vérifier session, tarif, catalogue et contrat natif'},409)

    @http.route('/smartco/pos/rm/native/convert',type='http',auth='user',methods=['POST'],csrf=True)
    def convert(self,config_id='',request_id='',digest='',confirmed='',**kw):
        try:
            env,c=context(config_id)
            if not enabled() or confirmed!='true' or len(digest)!=64:raise AccessError('Explicit confirmation and staging required')
            with env.cr.savepoint():
                ev,data=scoped_event(env,c,request_id)
                env.cr.execute('SELECT id FROM smartco_pos_channel_event WHERE id=%s FOR UPDATE',(ev.id,))
                ev.invalidate_recordset(['rm_pos_order_id','order_id'])
                if ev.order_id:raise ValidationError('Request already linked to a sale order')
                if old:=existing_result(env,c,ev):return response(old)
                q,values,lines=build_quote(env,c,data)
                if not hmac.compare_digest(digest,quote_digest([request.db,env.company.id,c.id,ev.id],data,q)):
                    raise ValidationError('Quote changed')
                uid=stable_uuid(request.db,env.company.id,c.id,data['reference'])
                orders=env['pos.order']; criteria=[('uuid','=',uid)]
                if orders.search(criteria,limit=1):raise ValidationError('Unlinked UUID exists; reconcile manually')
                values['uuid']=uid
                values['lines']=[(0,0,{**line,'uuid':stable_uuid(request.db,env.company.id,c.id,data['reference'],str(line['product_id']))}) for line in lines]
                orders.sync_from_ui([values])
                o=orders.search(criteria+[('company_id','=',env.company.id),('config_id','=',c.id)],limit=1)
                if not o or o.state!='draft' or o.payment_ids or o.amount_paid or o.session_id.id!=q['session_id'] or o.currency_id.compare_amounts(o.amount_total,q['total']) or o.currency_id.compare_amounts(o.amount_tax,q['tax']):
                    raise ValidationError('Native postcondition failed')
                expected={l['product_id']:l for l in lines}
                if len(o.lines)!=len(expected) or {l.product_id.id for l in o.lines}!=set(expected):raise ValidationError('Native lines mismatch')
                for line in o.lines:
                    item=expected[line.product_id.id]
                    if (line.qty!=item['qty'] or line.discount or line.price_unit!=item['price_unit'] or set(line.tax_ids.ids)!=set(item['tax_ids'][0][2]) or o.currency_id.compare_amounts(line.price_subtotal_incl,item['price_subtotal_incl'])):
                        raise ValidationError('Native line values changed')
                ev._rm_link_pos(o)
                result={'order_id':o.id,'state':o.state,'replayed':False,'amount_total':o.amount_total,'currency':o.currency_id.name,'native_url':f'/pos/ui/{c.id}'}
            return response(result)
        except (AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError,IntegrityError):return response({'error':'Conversion non confirmée. Recharger la même demande, vérifier le prix et la session.'},409)

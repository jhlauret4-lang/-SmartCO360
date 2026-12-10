"""RM11: scoped finance projections, normalized bank comparison and RM12 brief export."""
from datetime import date,timedelta
import json
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError,UserError,ValidationError
from .rm import context,candidates
from .rm_cost import bounded,require_fields
from .ux45 import response
from .. import rm_accounting_contract as contract

ERRORS=(AccessError,UserError,ValueError,TypeError,AttributeError,KeyError,ArithmeticError)

def finance():
    env=request.env
    if not str(release.version).startswith('20.0') or not env.user.has_group('account.group_account_manager'):raise AccessError('Accounting manager required')
    return env['res.company'].with_context(allowed_company_ids=[env.company.id]).env

def dates(start,stop):
    a,b=contract.day(start),contract.day(stop)
    if not 0<=(date.fromisoformat(b)-date.fromisoformat(a)).days<=92:raise ValueError('period')
    return a,b

def journal(env,journal_id):
    j=env['account.journal'].search([('id','=',int(journal_id)),('company_id','=',env.company.id),('type','=','bank')],limit=1)
    if not j:raise AccessError('Journal outside scope')
    return j

def bank_rows(env,j,a,b):
    m=env['account.bank.statement.line'];require_fields(m,['company_id','journal_id','date','amount','is_reconciled'])
    return [{'id':r.id,'date':str(r.date),'amount':str(contract.money(r.amount)),'reconciled':bool(r.is_reconciled)} for r in bounded(m,[('company_id','=',env.company.id),('journal_id','=',j.id),('date','>=',a),('date','<=',b)],500)]

class RMAccounting(http.Controller):
    @http.route('/smartco/pos/rm/accounting/scope',type='http',auth='user',methods=['GET'])
    def scope(self):
        try:
            env=finance();j=env['account.journal'];require_fields(j,['company_id','type','currency_id'])
            return response({'company_id':env.company.id,'company':env.company.name,'journals':[{'id':r.id,'name':r.name,'currency':(r.currency_id or env.company.currency_id).name} for r in bounded(j,[('company_id','=',env.company.id),('type','=','bank')],100)]})
        except ERRORS:return response({'error':'Accès comptable refusé'},403)
    @http.route('/smartco/pos/rm/accounting/report',type='http',auth='user',methods=['GET'])
    def report(self,journal_id='',start='',stop=''):
        try:
            env=finance();a,b=dates(start,stop);j=journal(env,journal_id);bank=bank_rows(env,j,a,b)
            m=env['account.move'];require_fields(m,['company_id','invoice_date','move_type','state','payment_state','amount_residual','currency_id'])
            invoices=bounded(m,[('company_id','=',env.company.id),('move_type','in',['in_invoice','in_refund','out_invoice','out_refund']),('invoice_date','>=',a),('invoice_date','<=',b),('state','=','posted')],500)
            return response({'company_id':env.company.id,'journal_id':j.id,'currency':(j.currency_id or env.company.currency_id).name,'bank':bank,'invoices':[{'id':r.id,'name':r.name,'type':r.move_type,'payment_state':r.payment_state,'residual':str(contract.money(r.amount_residual)),'currency':r.currency_id.name} for r in invoices],'note':'Banque : journal choisi. Factures : société entière, période de facture. Aucun rapprochement ni écriture.'})
        except ERRORS:return response({'error':'Projection comptable indisponible ou période trop volumineuse'},409)
    @http.route('/smartco/pos/rm/accounting/compare',type='http',auth='user',methods=['POST'],csrf=True)
    def comparison(self,journal_id='',start='',stop='',payload='',**kw):
        try:
            env=finance();a,b=dates(start,stop);j=journal(env,journal_id)
            if len(payload)>150000:raise ValueError('size')
            cur=(j.currency_id or env.company.currency_id).name;account,rows=contract.normalize_batch(json.loads(payload),cur,a,b)
            return response({'company_id':env.company.id,'journal_id':j.id,'account_ref':account,'currency':cur,'rows':contract.compare(rows,bank_rows(env,j,a,b)),'note':'Compte externe déclaré, association non vérifiée. Suggestions date/montant uniquement. Aucun rapprochement, import ou écriture.'})
        except ERRORS:return response({'error':'Lot refusé : format, périmètre, doublon ou capacité'},409)
    @http.route('/smartco/pos/rm/creative/brief',type='http',auth='user',methods=['POST'],csrf=True)
    def brief(self,config_id='',product_ids='',language='fr',channel='menu',objective='discovery',**kw):
        try:
            env,c=context(config_id)
            if not str(release.version).startswith('20.0'):raise ValidationError('V20 required')
            ids=[int(x) for x in product_ids.split(',')]
            if not 1<=len(ids)<=30 or len(set(ids))!=len(ids) or min(ids)<=0:raise ValueError('ids')
            p,d=candidates(env,c);rows=p.search(d+[('id','in',ids)])
            if set(rows.ids)!=set(ids):raise AccessError('Product outside catalog')
            return response(contract.creative_brief(env.company.id,c.id,[{'id':r.id,'name':r.name} for r in rows],language,channel,objective))
        except ERRORS:return response({'error':'Brief refusé'},409)

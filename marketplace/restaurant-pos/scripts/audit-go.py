"""Run inside Odoo shell on staging. Read-only registry report, no business data."""
import json, inspect
from pathlib import Path
from odoo import release
from odoo.modules.module import get_module_path

mapping=json.loads((Path(__file__).resolve().parent.parent/'odoo_addons/smartco_pos_core/mapping.json').read_text())
fields={
 'pos.config':'company_id floor_ids payment_method_ids pricelist_id', 'restaurant.table':'floor_id position_h position_v seats write_date', 'pos.session':'config_id state move_id', 'pos.order':'session_id company_id table_id lines payment_ids amount_total amount_paid state picking_ids', 'pos.order.line':'order_id product_id qty price_unit', 'pos.payment':'pos_order_id payment_method_id amount', 'pos.payment.method':'journal_id use_payment_terminal', 'stock.picking':'state move_ids', 'stock.move':'product_id state', 'account.move':'state line_ids', 'account.move.line':'debit credit reconciled', 'product.product':'available_in_pos pos_categ_ids', 'product.combo':'combo_item_ids', 'product.combo.item':'product_id extra_price', 'smartco.pos.preparation':'config_id line_id station state write_date'}
methods={'pos.order':['sync_from_ui','create_from_ui','action_pos_order_paid'], 'pos.session':['action_pos_session_closing_control','action_pos_session_close'], 'stock.picking':['button_validate'], 'account.move':['action_post'], 'account.move.line':['reconcile']}
modules=['point_of_sale','pos_restaurant','pos_self_order','pos_preparation_display','pos_loyalty','loyalty','stock','account','l10n_fr','l10n_fr_account','l10n_fr_pos_cert','l10n_fr_pdp','l10n_fr_pdp_pos','pos_stripe','pos_adyen','pos_iot','iot','smartco_pos_core']
names=sorted({m for row in mapping for m in row['models']}|set(fields)|set(methods))
report={'version':release.version,'models':{},'modules':{},'screens':mapping,'payment_execution_approved':False,'fiscal_approved':False}
for name in names:
    m=env[name] if name in env else None
    present=m is not None
    row={'present':present,'fields':{},'methods':{}}
    for f in fields.get(name,'').split():
        obj=m._fields.get(f) if present else None
        row['fields'][f]={'present':obj is not None,'type':obj.type if obj else None,'relation':getattr(obj,'comodel_name',None)}
    for f in methods.get(name,[]):
        fn=getattr(m,f,None) if present else None
        sig=None
        if callable(fn):
            try: sig=str(inspect.signature(fn))
            except (TypeError,ValueError): pass
        row['methods'][f]={'present':callable(fn),'signature':sig}
    report['models'][name]=row
for name in modules:
    mod=env['ir.module.module'].search([('name','=',name)],limit=1)
    report['modules'][name]={'on_addons_path':bool(get_module_path(name)),'state':mod.state if mod else 'not_listed','installed_version':mod.latest_version if mod and mod.state=='installed' else None}
print('SMARTCO_GO_AUDIT_BEGIN')
print(json.dumps(report,indent=2,ensure_ascii=False))
print('SMARTCO_GO_AUDIT_END')
env.cr.rollback()

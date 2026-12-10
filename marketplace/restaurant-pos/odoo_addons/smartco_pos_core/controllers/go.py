"""GO: native POS handoff; no independent fiscal or payment engine."""
from odoo import http, release
from odoo.http import request
from odoo.exceptions import AccessError, UserError
from .core import record
from .ux45 import response

class Go(http.Controller):
    @http.route('/smartco/pos/go/native', type='http', auth='user', methods=['POST'], csrf=True)
    def native(self, config_id='', **kwargs):
        # Explicit test environment only; standard Odoo route retains native access checks.
        try:
            if not request.db.startswith('smartco_test_') or not str(release.version).startswith('20.0'):
                raise AccessError('Staging V20 required')
            if not request.env.user.has_group('point_of_sale.group_pos_manager'):
                raise AccessError('POS manager required')
            config=record('pos.config', config_id)
            if not config.active or config.company_id != request.env.company:
                raise AccessError('Invalid configuration')
            return response({'url': '/pos/ui/%d' % config.id})
        except (AccessError, UserError, ValueError, TypeError, AttributeError):
            return response({'error': 'Accès staging POS natif refusé'}, 403)

    @http.route('/smartco/pos/go/qualification', type='http', auth='user', methods=['GET'])
    def qualification(self):
        if not request.env.user.has_group('point_of_sale.group_pos_manager'):
            return response({'error':'Manager requis'},403)
        modules=['point_of_sale','pos_restaurant','stock','account','l10n_fr','l10n_fr_pos_cert','pos_iot','iot','pos_stripe','pos_adyen','pos_preparation_display']
        # Module registry is administrative; don't elevate rights. Unreadable remains unverified.
        try:
            rows=request.env['ir.module.module'].search_read([('name','in',modules)],['name','state'])
            states={r['name']:r['state'] for r in rows}
        except AccessError:
            states={}
        return response({'version': release.version,'modules':{m:states.get(m,'non vérifié') for m in modules},'native_handoff_staging':request.db.startswith('smartco_test_') and str(release.version).startswith('20.0'),'fiscal_approved':False,'smartco_payment_enabled':False})

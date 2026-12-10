from odoo import fields, models, api
from odoo.exceptions import AccessError, ValidationError

class Config(models.Model):
    _inherit = 'pos.config'
    smartco_siret = fields.Char(size=14)
    smartco_kind = fields.Char()
    smartco_kitchen_layout = fields.Json(copy=False)

class Booking(models.Model):
    _inherit = 'calendar.event'
    smartco_pos_config_id = fields.Many2one('pos.config', index=True)
    smartco_table_id = fields.Many2one('restaurant.table')
    smartco_covers = fields.Integer(default=0)

class Order(models.Model):
    _inherit = 'sale.order'
    smartco_channel = fields.Selection([('pickup','Retrait'),('delivery','Livraison')])
    smartco_external_ref = fields.Char(index=True, copy=False)

class Base(models.AbstractModel):
    _name = 'smartco.pos.scoped'
    _description = 'SmartCo company scope'
    _check_company_auto = True
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company, index=True)
    config_id = fields.Many2one('pos.config', required=True, check_company=True)

class Preparation(models.Model):
    _name = 'smartco.pos.preparation'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo preparation'
    line_id = fields.Many2one('pos.order.line', required=True, check_company=True)
    station = fields.Char(required=True)
    state = fields.Selection([('queued','À préparer'),('cooking','En cours'),('ready','Prêt'),('served','Servi')],default='queued',required=True)

class AuditEvent(models.Model):
    _name = 'smartco.pos.audit.event'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo audit.event'
    event_key = fields.Char(required=True, index=True)
    payload = fields.Json(required=True)
    digest = fields.Char()
    def write(self, vals):
        raise AccessError('Append only')
    def unlink(self):
        raise AccessError('Append only')

class EdgeEvent(models.Model):
    _name = 'smartco.pos.edge.event'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo edge.event'
    event_key = fields.Char(required=True,index=True)
    payload = fields.Json(required=True)
    state = fields.Selection([('pending','En attente'),('applied','Appliqué'),('failed','Erreur')],default='pending')

class Device(models.Model):
    _name = 'smartco.pos.device'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo device'
    name = fields.Char(required=True)
    kind = fields.Selection([('printer','Imprimante'),('terminal','TPE'),('drawer','Tiroir')],required=True)

class Shift(models.Model):
    _name = 'smartco.pos.shift'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo shift'
    employee_id = fields.Many2one('hr.employee',required=True,check_company=True)
    start = fields.Datetime(required=True)
    stop = fields.Datetime(required=True)
    @api.constrains('start','stop')
    def _check_dates(self):
        for rec in self:
            if rec.stop <= rec.start:
                raise ValidationError('Invalid shift interval')

class MenuItem(models.Model):
    _name = 'smartco.pos.menu.item'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo menu.item'
    product_id = fields.Many2one('product.product',required=True,check_company=True)
    published = fields.Boolean(default=False)

class ChannelEvent(models.Model):
    _name = 'smartco.pos.channel.event'
    _inherit = 'smartco.pos.scoped'
    _description = 'SmartCo channel.event'
    external_ref = fields.Char(required=True,index=True)
    provider = fields.Char(required=True)
    order_id = fields.Many2one('sale.order',check_company=True)
    payload = fields.Json()
    rm_pos_order_id = fields.Many2one('pos.order', check_company=True, ondelete='restrict', copy=False, index=True, readonly=True)

    rm_booking_id = fields.Many2one('calendar.event', ondelete='restrict', copy=False, index=True, readonly=True)

    def _rm_link_booking(self, event):
        self.ensure_one()
        if (not self.provider.startswith('rm:') or self.rm_booking_id or self.rm_pos_order_id or self.order_id
                or (self.payload or {}).get('kind')!='reservation_request'
                or event.smartco_pos_config_id!=self.config_id or event.smartco_table_id.id!=self.payload.get('table_id')):
            raise ValidationError('Invalid RM booking link')
        return super(ChannelEvent,self).write({'rm_booking_id':event.id})

    def _rm_link_pos(self, order):
        self.ensure_one()
        if self.provider != 'rm:counter' or self.rm_pos_order_id or self.rm_booking_id or order.company_id != self.company_id or order.config_id != self.config_id:
            raise ValidationError('Invalid RM POS link')
        return super(ChannelEvent, self).write({'rm_pos_order_id': order.id})

    def unlink(self):
        if any((r.provider or '').startswith(('rm:', 'rm-inbox:')) for r in self):
            raise AccessError('RM request deletion forbidden')
        return super().unlink()

    @api.model_create_multi
    def create(self, vals_list):
        from ..rm_delivery_contract import normalize, key
        for v in vals_list:
            if str(v.get('provider','')).startswith(('rm-inbox:delivery:', 'rm-inbox:settlement:')):
                if not self.env.cr.dbname.startswith('smartco_test_'):
                    raise AccessError('Partner import staging only')
                try:
                    row=normalize(v.get('payload'))
                    if row!=v.get('payload') or key(row)!=(v.get('provider'),v.get('external_ref')) or v.get('order_id'):
                        raise ValueError('Invalid import identity or link')
                except (ValueError,TypeError,KeyError) as exc:
                    raise ValidationError('Invalid partner import') from exc
        if any(str(v.get('provider','')).startswith('rm-inbox:settlement:') for v in vals_list) and not self.env.user.has_group('account.group_account_manager'):
            raise AccessError('Accounting manager required')
        if any(v.get('rm_pos_order_id') or v.get('rm_booking_id') for v in vals_list):
            raise AccessError('RM link is server-managed')
        return super().create(vals_list)

    def init(self):
        # Only the new RM namespace; historical provider records untouched.
        # Fail installation if duplicate RM keys already exist; do not delete data.
        self.env.cr.execute("""CREATE UNIQUE INDEX IF NOT EXISTS smartco_rm_request_scope_uniq
            ON smartco_pos_channel_event (company_id, config_id, provider, external_ref)
            WHERE provider LIKE 'rm:%'""")
        self.env.cr.execute("""CREATE UNIQUE INDEX IF NOT EXISTS smartco_rm_inbox_scope_uniq
            ON smartco_pos_channel_event (company_id, config_id, provider, external_ref)
            WHERE provider LIKE 'rm-inbox:%'""")

    def write(self, vals):
        if 'order_id' in vals and any((r.provider or '').startswith(('rm-inbox:settlement:', 'rm-inbox:delivery:')) for r in self):
            raise AccessError('Partner import is not a native order link')
        if set(vals)&{'rm_pos_order_id','rm_booking_id'} or ('order_id' in vals and any(r.rm_pos_order_id or r.rm_booking_id for r in self)):
            raise AccessError('RM link is server-managed')
        if set(vals) & {'company_id', 'config_id', 'provider', 'external_ref', 'payload'} and (any((r.provider or '').startswith(('rm:', 'rm-inbox:')) for r in self) or str(vals.get('provider', '')).startswith(('rm:', 'rm-inbox:'))):
            raise AccessError('RM request identity and content are immutable')
        return super().write(vals)

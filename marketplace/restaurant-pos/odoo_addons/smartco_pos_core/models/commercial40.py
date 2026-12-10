from odoo import fields, models
class Company(models.Model):
    _inherit = 'res.company'
    smartco_stripe_subscription = fields.Char(copy=False, index=True, groups='base.group_system')
    smartco_subscription_state = fields.Char(copy=False, groups='base.group_system')
    smartco_subscription_plan = fields.Char(copy=False, groups='base.group_system')
    smartco_provision_siret = fields.Char(copy=False, index=True)
class Product(models.Model):
    _inherit = 'product.template'
    smartco_restaurant_equipment = fields.Boolean(default=False)

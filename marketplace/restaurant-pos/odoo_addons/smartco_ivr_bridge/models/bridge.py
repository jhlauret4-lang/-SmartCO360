import re

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

BRIDGE = 'smartco_ivr_bridge'
NUMBER = re.compile(r'\+[1-9][0-9]{6,14}')
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,95}')
TOPICS = [('unknown', 'À préciser'), ('booking', 'Réservation'), ('takeaway', 'Commande à emporter'), ('information', 'Renseignement')]
OUTCOMES = [('received', 'Reçu'), ('transfer_requested', 'Transfert demandé'), ('transferred', 'Transféré'), ('closed', 'Clôturé'), ('failed', 'En échec')]


class CallRoute(models.Model):
    _name = 'smartco.ivr.route'
    _description = 'Routage téléphonique SmartCo'
    _rec_name = 'number'
    _check_company_auto = True

    number = fields.Char('Numéro entrant', required=True)
    config_id = fields.Many2one('pos.config', string='Établissement', required=True, check_company=True, ondelete='restrict')
    company_id = fields.Many2one(related='config_id.company_id', store=True, index=True)
    active = fields.Boolean(default=True)
    _unique_number = models.Constraint('UNIQUE(number)', 'Ce numéro entrant est déjà configuré.')

    @api.constrains('number')
    def _check_number(self):
        for route in self:
            if not NUMBER.fullmatch(route.number or ''):
                raise ValidationError('Saisissez un numéro au format E.164, par exemple +33123456789.')

    @api.constrains('config_id')
    def _check_route_history(self):
        for route in self:
            if self.env['smartco.ivr.event'].sudo().search_count([
                ('route_id', '=', route.id), ('config_id', '!=', route.config_id.id),
            ], limit=1):
                raise ValidationError('Ce routage est lié à des appels historiques.')


class CallEvent(models.Model):
    _name = 'smartco.ivr.event'
    _description = 'Historique des appels SmartCo'
    _rec_name = 'call_id'
    _order = 'id desc'
    _check_company_auto = True

    route_id = fields.Many2one('smartco.ivr.route', string='Routage', required=True, check_company=True, ondelete='restrict')
    config_id = fields.Many2one('pos.config', string='Établissement', required=True, check_company=True, ondelete='restrict', index=True)
    company_id = fields.Many2one(related='config_id.company_id', store=True, index=True)
    call_id = fields.Char('Identifiant d’appel', required=True, index=True)
    event_key = fields.Char('Identifiant événement', required=True)
    topic = fields.Selection(TOPICS, string='Motif', required=True)
    outcome = fields.Selection(OUTCOMES, string='Issue', required=True)
    booking_id = fields.Many2one('calendar.event', string='Réservation Odoo', ondelete='set null')
    _unique_event = models.Constraint('UNIQUE(route_id, call_id, event_key)', 'Cet événement a déjà été reçu.')

    def _for_360(self):
        self.ensure_one()
        booking = self.booking_id.exists()
        config = self.config_id.sudo()
        return {
            'call_id': self.call_id,
            'event_key': self.event_key,
            'restaurant': {'id': config.id, 'name': config.name},
            'route_id': self.route_id.id,
            'topic': self.topic,
            'outcome': self.outcome,
            'received_at': self.create_date.isoformat() + 'Z',
            'booking': {'id': booking.id, 'path': f'/odoo/calendar.event/{booking.id}'}
            if booking and booking.has_access('read') else None,
        }

    @api.model
    def ingest(self, number, call_id, event_key, topic='unknown', outcome='received', booking_id=None):
        """Receive a normalized event from the authenticated IVR service account."""
        if not self.env.user.has_group(f'{BRIDGE}.group_ivr_ingest'):
            raise AccessError('Compte IVR requis.')
        if (not isinstance(number, str) or not NUMBER.fullmatch(number)
                or not all(isinstance(value, str) and IDENTIFIER.fullmatch(value) for value in (call_id, event_key))
                or topic not in dict(TOPICS) or outcome not in dict(OUTCOMES)
                or (booking_id is not None and (type(booking_id) is not int or booking_id < 1))):
            raise ValidationError('Événement IVR invalide.')
        route = self.env['smartco.ivr.route'].search([('number', '=', number)], limit=1)
        if not route or not route.config_id.sudo().active:
            raise AccessError('Aucun établissement autorisé pour ce numéro.')
        calls = self.sudo()
        if booking_id:
            booking = self.env['calendar.event'].browse(booking_id).exists()
            if not booking or not booking.has_access('read') or booking.smartco_pos_config_id != route.config_id:
                raise AccessError('Réservation inaccessible pour cet établissement.')
        previous = calls.search([('route_id', '=', route.id), ('call_id', '=', call_id), ('event_key', '=', event_key)], limit=1)
        if previous:
            if (previous.topic, previous.outcome, previous.booking_id.id or None) != (topic, outcome, booking_id):
                raise ValidationError('Cet identifiant événement correspond à un autre contenu.')
            event = previous
        else:
            event = calls.create({
                'route_id': route.id, 'config_id': route.config_id.id, 'call_id': call_id,
                'event_key': event_key, 'topic': topic, 'outcome': outcome, 'booking_id': booking_id or False,
            })
        return event.with_env(self.env)._for_360()

    @api.model
    def feed(self, call_id=None, limit=100):
        """Return the recent events available to the authenticated SmartCo 360 account."""
        if not self.env.user.has_group(f'{BRIDGE}.group_360_read'):
            raise AccessError('Compte SmartCo 360 requis.')
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValidationError('Limite attendue entre 1 et 500.')
        if call_id is not None and (not isinstance(call_id, str) or not IDENTIFIER.fullmatch(call_id)):
            raise ValidationError('Identifiant d’appel invalide.')
        domain = [('call_id', '=', call_id)] if call_id else []
        events = self.search(domain, limit=limit + 1)
        return {'events': [event._for_360() for event in events[:limit]], 'truncated': len(events) > limit}

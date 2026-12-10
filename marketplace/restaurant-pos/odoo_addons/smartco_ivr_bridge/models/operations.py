from datetime import datetime, timedelta, timezone
from hashlib import sha256

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError
from odoo.fields import Domain

from odoo.addons.smartco_pos_core.controllers.rm_native import build_quote
from odoo.addons.smartco_pos_core.rm_contract import normalize, utc

from .bridge import BRIDGE, IDENTIFIER, NUMBER


class CallRoute(models.Model):
    _inherit = 'smartco.ivr.route'

    booking_enabled = fields.Boolean('Réservations Calendar par IVR')
    transfer_number = fields.Char('Numéro de transfert')

    @api.constrains('transfer_number', 'number')
    def _check_transfer_number(self):
        for route in self:
            if route.transfer_number and (
                not NUMBER.fullmatch(route.transfer_number) or route.transfer_number == route.number
            ):
                raise ValidationError('Le numéro de transfert doit être au format E.164 et différent du numéro entrant.')


class CallEvent(models.Model):
    _inherit = 'smartco.ivr.event'

    @api.model
    def _jamboz_route(self, number):
        if not self.env.user.has_group(f'{BRIDGE}.group_ivr_ingest'):
            raise AccessError('Compte IVR requis.')
        if not isinstance(number, str) or not NUMBER.fullmatch(number):
            raise ValidationError('Numéro entrant invalide.')
        route = self.env['smartco.ivr.route'].search([('number', '=', number), ('active', '=', True)], limit=1)
        if not route or not route.config_id.sudo().active:
            raise AccessError('Aucun établissement autorisé pour ce numéro.')
        return route.sudo().with_context({}, allowed_company_ids=[route.company_id.id], lang=self.env.user.lang)

    @api.model
    def _jamboz_products(self, config):
        templates = config.env['product.template']
        domain = templates._load_pos_data_domain({'pos.config': config})
        excluded = config._get_special_products()
        if 'tip_product_id' in config._fields:
            excluded |= config.tip_product_id
        return Domain('product_tmpl_id', 'any', domain) & ~Domain('id', 'in', excluded.ids)

    @api.model
    def menu(self, number, after_id=0, limit=100, language=None, search=None):
        """Return a paginated POS menu without exposing internal product fields."""
        route = self._jamboz_route(number)
        if type(after_id) is not int or after_id < 0 or type(limit) is not int or not 1 <= limit <= 200:
            raise ValidationError('Pagination invalide.')
        if search is not None and (not isinstance(search, str) or len(search) > 80):
            raise ValidationError('Recherche invalide.')
        config = route.config_id
        if language is not None:
            if not isinstance(language, str) or len(language) > 16 or not config.env['res.lang'].search_count([
                ('code', '=', language), ('active', '=', True)
            ], limit=1):
                raise ValidationError('Langue Odoo indisponible.')
            config = config.with_context(lang=language)
        domain = self._jamboz_products(config) & Domain('id', '>', after_id)
        if search and search.strip():
            domain &= Domain('name', 'ilike', search.strip())
        records = config.env['product.product'].search(domain, order='id', limit=limit + 1)
        products = records[:limit]
        prices = config.pricelist_id._get_products_price(products, quantity=1, currency=config.currency_id) if config.pricelist_id else {}
        return {
            'restaurant': {'id': config.id, 'name': config.name},
            'currency': config.currency_id.name,
            'price_kind': 'pos_pricelist_indicative',
            'items': [{
                'id': product.id, 'name': product.name, 'variant_name': product.display_name,
                'description': product.description_sale or '',
                'categories': [{'id': cat.id, 'name': cat.name} for cat in product.pos_categ_ids],
                'price': prices.get(product.id),
                'photo_path': f'/web/image/product.product/{product.id}/image_128' if product.image_128 else None,
                'attributes': product.product_template_attribute_value_ids.mapped('name'),
                'needs_staff_review': bool(product.type == 'combo' or product.attribute_line_ids
                                          or product.to_weight or product.pos_optional_product_ids or product.combo_ids),
            } for product in products],
            'next_after_id': products[-1].id if len(records) > limit else None,
        }

    @api.model
    def handoff(self, number, call_id, event_key, topic='unknown'):
        route = self._jamboz_route(number)
        self.ingest(number, call_id, event_key, topic=topic, outcome='transfer_requested' if route.transfer_number else 'failed')
        return {'configured': bool(route.transfer_number), 'transfer_number': route.transfer_number or None,
                'status': 'transfer_requested' if route.transfer_number else 'unavailable'}

    @api.model
    def _operation_ref(self, route, call_id, request_key, prefix):
        if not all(isinstance(value, str) and IDENTIFIER.fullmatch(value) for value in (call_id, request_key)):
            raise ValidationError('Identifiants de demande invalides.')
        return prefix + sha256(f'{route.id}|{call_id}|{request_key}'.encode()).hexdigest()

    @api.model
    def _request_model(self, route):
        return route.env['smartco.pos.channel.event']

    @api.model
    def _find_request(self, route, reference):
        return self._request_model(route).search([
            ('config_id', '=', route.config_id.id), ('company_id', '=', route.company_id.id),
            ('provider', '=', 'rm:ivr'), ('external_ref', '=', reference),
        ], limit=1)

    @api.model
    def _pickup_data(self, lines, reference):
        try:
            return normalize(dict(kind='order_request', channel='ivr', reference=reference,
                                  confirmed=True, mode='pickup', lines=lines))
        except (ValueError, TypeError) as error:
            raise ValidationError('Panier invalide.') from error

    @api.model
    def quote_pickup(self, number, lines):
        route = self._jamboz_route(number)
        data = self._pickup_data(lines, 'jamboz-quote')
        quote, _, _ = build_quote(route.env, route.config_id, data)
        return quote

    @api.model
    def request_pickup(self, number, call_id, request_key, lines, confirmed=False):
        route = self._jamboz_route(number)
        if confirmed is not True:
            raise ValidationError('Confirmation explicite requise.')
        reference = self._operation_ref(route, call_id, request_key, 'jamboz-order-')
        data = self._pickup_data(lines, reference)
        request = self._find_request(route, reference)
        if request:
            if request.payload != data:
                raise ValidationError('Cette clé correspond déjà à un autre panier.')
        else:
            ids = {line['product_id'] for line in data['lines']}
            domain = self._jamboz_products(route.config_id) & Domain('id', 'in', list(ids))
            if set(route.env['product.product'].search(domain).ids) != ids:
                raise ValidationError('Un produit est absent de la carte de cet établissement.')
            request = self._request_model(route).create({
                'company_id': route.company_id.id, 'config_id': route.config_id.id,
                'provider': 'rm:ivr', 'external_ref': reference, 'payload': data,
            })
        return {'reference': reference, 'request_id': request.id, 'status': 'pending_review'}

    @api.model
    def _booking_window(self, route, start, stop, covers):
        if not route.booking_enabled:
            raise ValidationError('Les réservations IVR ne sont pas activées pour cet établissement.')
        if any(model in route.env for model in ('appointment.type', 'appointment.resource', 'restaurant.reservation')):
            raise ValidationError('Le moteur de réservation installé nécessite un connecteur dédié.')
        try:
            begin, end = utc(start), utc(stop)
        except (ValueError, TypeError) as error:
            raise ValidationError('Dates UTC requises.') from error
        now = datetime.now(timezone.utc)
        if not now < begin <= now + timedelta(days=90) or not timedelta(0) < end-begin <= timedelta(hours=6):
            raise ValidationError('Créneau invalide.')
        if type(covers) is not int or not 1 <= covers <= 100:
            raise ValidationError('Nombre de couverts invalide.')
        return begin.replace(tzinfo=None), end.replace(tzinfo=None)

    @api.model
    def _available_tables(self, route, begin, end, covers, exclude=None):
        tables = route.env['restaurant.table'].search([
            ('floor_id', 'in', route.config_id.floor_ids.ids), ('seats', '>=', covers),
        ], order='seats,id')
        conflicts = route.env['calendar.event'].search([
            ('smartco_table_id', 'in', tables.ids), ('active', '=', True), ('start', '<', end), ('stop', '>', begin),
            ('id', '!=', exclude.id if exclude else 0),
        ])
        return tables - conflicts.smartco_table_id

    @api.model
    def availability(self, number, start, stop, covers, alternative_slots=None):
        route = self._jamboz_route(number)
        begin, end = self._booking_window(route, start, stop, covers)
        alternatives = []
        available = bool(self._available_tables(route, begin, end, covers))
        if alternative_slots is not None:
            if not isinstance(alternative_slots, list) or len(alternative_slots) > 10:
                raise ValidationError('Dix créneaux alternatifs au maximum.')
            for slot in alternative_slots:
                if not isinstance(slot, dict) or set(slot) != {'start', 'stop'}:
                    raise ValidationError('Créneau alternatif invalide.')
                alt_begin, alt_end = self._booking_window(route, slot['start'], slot['stop'], covers)
                if not available and (alt_begin, alt_end) != (begin, end) and slot not in alternatives:
                    if self._available_tables(route, alt_begin, alt_end, covers):
                        alternatives.append(slot)
        return {'available': available, 'start': start, 'stop': stop, 'covers': covers,
                'alternatives': alternatives}

    @api.model
    def _lock_booking_table(self, table):
        # Serialize with the existing restaurant Calendar confirmation path.
        table.env.cr.execute('UPDATE restaurant_table SET write_date=write_date WHERE id=%s', (table.id,))
        table.invalidate_recordset(['seats', 'floor_id'])

    @api.model
    def _booking_result(self, request):
        event = request.rm_booking_id
        return {'reference': request.external_ref, 'booking_id': event.id,
                'status': 'confirmed' if event.active else 'cancelled',
                'start': event.start.isoformat()+'Z', 'stop': event.stop.isoformat()+'Z',
                'covers': event.smartco_covers, 'revision': self._booking_revision(event)}

    @api.model
    def create_booking(self, number, call_id, request_key, start, stop, covers, confirmed=False):
        route = self._jamboz_route(number)
        if confirmed is not True:
            raise ValidationError('Confirmation explicite requise.')
        reference = self._operation_ref(route, call_id, request_key, 'jamboz-book-')
        request = self._find_request(route, reference)
        if request:
            try:
                unchanged = (utc(start).isoformat(), utc(stop).isoformat(), covers) == (
                    request.payload['start'], request.payload['stop'], request.payload['covers'])
            except (ValueError, TypeError):
                unchanged = False
            if not unchanged:
                raise ValidationError('Cette clé correspond déjà à une autre réservation.')
            return self._booking_result(request)
        begin, end = self._booking_window(route, start, stop, covers)
        tables = self._available_tables(route, begin, end, covers)
        if not tables:
            return {'status': 'unavailable'}
        table = tables[0]
        self._lock_booking_table(table)
        if table not in self._available_tables(route, begin, end, covers):
            return {'status': 'unavailable'}
        data = normalize(dict(kind='reservation_request', channel='ivr', reference=reference,
                              confirmed=True, table_id=table.id, covers=covers, start=start, stop=stop))
        request = self._request_model(route).create({
            'company_id': route.company_id.id, 'config_id': route.config_id.id,
            'provider': 'rm:ivr', 'external_ref': reference, 'payload': data,
        })
        event = route.env['calendar.event'].create({
            'name': 'Réservation SmartCo IVR', 'start': begin, 'stop': end,
            'smartco_pos_config_id': route.config_id.id, 'smartco_table_id': table.id, 'smartco_covers': covers,
        })
        request._rm_link_booking(event)
        return self._booking_result(request)

    @api.model
    def _existing_booking(self, route, reference):
        if not isinstance(reference, str) or not reference.startswith('jamboz-book-') or len(reference) != 76:
            raise ValidationError('Référence de réservation invalide.')
        request = self._find_request(route, reference)
        if not request.rm_booking_id or request.rm_booking_id.smartco_pos_config_id != route.config_id:
            raise AccessError('Réservation inaccessible.')
        return request

    @api.model
    def _booking_revision(self, event):
        return sha256(repr((event.id, event.start, event.stop, event.smartco_table_id.id,
                            event.smartco_covers, event.active)).encode()).hexdigest()

    @api.model
    def booking_status(self, number, reference):
        route = self._jamboz_route(number)
        return self._booking_result(self._existing_booking(route, reference))

    @api.model
    def change_booking(self, number, reference, start, stop, covers, revision, confirmed=False):
        route = self._jamboz_route(number)
        if confirmed is not True:
            raise ValidationError('Confirmation explicite requise.')
        request = self._existing_booking(route, reference)
        event = request.rm_booking_id
        begin, end = self._booking_window(route, start, stop, covers)
        if (event.start, event.stop, event.smartco_covers) == (begin, end, covers) and event.active:
            return self._booking_result(request)
        if revision != self._booking_revision(event):
            raise ValidationError('La réservation a changé. Rechargez sa référence.')
        if not event.active or event.start <= fields.Datetime.now():
            raise ValidationError('Réservation close.')
        tables = self._available_tables(route, begin, end, covers, exclude=event)
        if not tables:
            return {'status': 'unavailable'}
        table = event.smartco_table_id if event.smartco_table_id in tables else tables[0]
        self._lock_booking_table(table)
        if table not in self._available_tables(route, begin, end, covers, exclude=event):
            return {'status': 'unavailable'}
        event.write({'start': begin, 'stop': end, 'smartco_table_id': table.id, 'smartco_covers': covers})
        return self._booking_result(request)

    @api.model
    def cancel_booking(self, number, reference, confirmed=False):
        route = self._jamboz_route(number)
        if confirmed is not True:
            raise ValidationError('Confirmation explicite requise.')
        request = self._existing_booking(route, reference)
        event = request.rm_booking_id
        if event.active and event.start <= fields.Datetime.now():
            raise ValidationError('Réservation close.')
        if event.active:
            event.write({'active': False})
        return self._booking_result(request)

    @api.model
    def pilot_metrics(self, number, days=7):
        route = self._jamboz_route(number)
        if type(days) is not int or not 1 <= days <= 30:
            raise ValidationError('Période attendue entre 1 et 30 jours.')
        since = fields.Datetime.now()-timedelta(days=days)
        domain = [('route_id', '=', route.id), ('create_date', '>=', since)]
        events = route.env['smartco.ivr.event']
        counts = events._read_group(domain, ['outcome'], ['__count'])
        requests = self._request_model(route).search([
            ('config_id', '=', route.config_id.id), ('provider', '=', 'rm:ivr'),
            ('external_ref', '=like', 'jamboz-%'), ('create_date', '>=', since),
        ])
        bookings = requests.rm_booking_id
        return {'days': days, 'call_events_by_outcome': dict(counts),
                'bookings_confirmed': len(bookings.filtered('active')),
                'bookings_cancelled': len(bookings.filtered(lambda event: not event.active)),
                'pickup_requests': sum(row.payload.get('kind') == 'order_request' for row in requests)}

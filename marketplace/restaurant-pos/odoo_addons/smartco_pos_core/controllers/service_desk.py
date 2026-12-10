"""Scoped service desk for the disposable Odoo 20 preview."""
import hashlib
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from dateutil.relativedelta import relativedelta
from uuid import UUID, uuid5, NAMESPACE_URL
from decimal import Decimal

from odoo import Command, fields, http
from odoo.exceptions import AccessError, UserError
from odoo.http import request

from .rm import context, candidates
from .rm_native import build_quote
from .rm_service import scoped_table
from .ux45 import response
from ..rm_contract import metrics
from ..rm_delivery_contract import normalize, key, latest_delivery


def guarded(write=False):
    def decorate(method):
        def run(self, config_id='', **params):
            try:
                env, config = context(config_id)
                if write:
                    if not request.db.startswith('smartco_test_') or os.getenv('SMARTCO_SERVICE_DESK') != '1':
                        raise AccessError('Écriture réservée à la recette.')
                    with env.cr.savepoint():
                        return response(method(self, env, config, **params))
                return response(method(self, env, config, **params))
            except (UserError, ValueError, TypeError, KeyError, ArithmeticError) as error:
                message = str(error) if isinstance(error, UserError) else 'Données invalides.'
                return response({'error': message}, 409)
        return run
    return decorate


def uuid(value):
    if not isinstance(value, str):
        raise ValueError()
    return str(UUID(value))


def scoped_order(env, config, ident):
    order = env['pos.order'].search([
        ('id', '=', int(ident)), ('company_id', '=', env.company.id), ('config_id', '=', config.id),
    ], limit=1)
    if not order:
        raise AccessError('Commande inaccessible.')
    return order


def revision(order):
    stamp = [order.write_date, [(line.id, line.write_date) for line in order.lines.sorted('id')]]
    return hashlib.sha256(json.dumps(stamp, default=str).encode()).hexdigest()


def lock_order(order, expected=None, editable=False):
    order.env.cr.execute('SELECT id FROM pos_order WHERE id = %s FOR UPDATE', (order.id,))
    order.invalidate_recordset()
    if expected is not None and revision(order) != expected:
        raise UserError('La commande a changé. Rechargez-la avant de continuer.')
    if editable and (order.state != 'draft' or order.session_id.state != 'opened'):
        raise UserError('Seule une commande ouverte peut être modifiée.')


def describe(order):
    return {
        'id': order.id, 'name': order.pos_reference or order.name, 'state': order.state,
        'revision': revision(order), 'covers': order.customer_count, 'operator': order.user_id.name,
        'currency': order.currency_id.name, 'total': order.amount_total, 'tax': order.amount_tax,
        'paid': order.amount_paid, 'table': order.table_id.id or None,
        'payments': [{'id': p.id, 'name': p.payment_method_id.name, 'amount': p.amount} for p in order.payment_ids],
        'lines': [{
            'id': line.uuid, 'product': line.product_id.id, 'name': line.product_id.display_name,
            'qty': line.qty, 'note': line.note or '', 'course': line.course_id.index or 0,
            'sent': bool(line.prep_line_ids), 'unit': line.price_unit, 'total': line.price_subtotal_incl,
            'discount': line.discount,
        } for line in order.lines],
    }


def cart(payload):
    rows = json.loads(payload)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        raise UserError('La commande doit contenir de 1 à 50 lignes.')
    clean = []
    for row in rows:
        key = uuid(row['id'])
        product, qty, course = row['product_id'], row['qty'], row.get('course', 0)
        note, discount = row.get('note', ''), row.get('discount', 0)
        if any(type(n) is not int for n in (product, qty, course, discount)):
            raise ValueError()
        if not (0 < product < 2**31 and 1 <= qty <= 99 and 0 <= course <= 20 and 0 <= discount <= 100):
            raise ValueError()
        if not isinstance(note, str) or len(note) > 160 or any(ord(char) < 32 for char in note):
            raise ValueError()
        clean.append(dict(id=key, product_id=product, qty=qty, course=course, note=note.strip(), discount=discount))
    if len({row['id'] for row in clean}) != len(clean):
        raise ValueError()
    return clean


def quote_cart(env, config, payload):
    rows = cart(payload)
    quote, values, lines = build_quote(env, config, {'lines': rows})
    return rows, quote, values, lines


def limit_batch(records):
    if len(records) > 2500:
        raise UserError('Période trop large pour un résultat complet.')
    return records


def kitchen_layout(config):
    layout = config.smartco_kitchen_layout or {'stations': [], 'equipment': {}}
    revision = hashlib.sha256(json.dumps(layout, sort_keys=True).encode()).hexdigest()
    return {**layout, 'revision': revision}


def validate_layout(payload):
    if len(payload) > 32000:
        raise UserError('Plan de cuisine trop volumineux.')
    data = json.loads(payload)
    if not isinstance(data, dict) or set(data) != {'stations', 'equipment'}:
        raise ValueError()
    stations, equipment = data['stations'], data['equipment']
    if not isinstance(stations, list) or len(stations) > 30 or not isinstance(equipment, dict) or len(equipment) > 100:
        raise ValueError()

    def text(value, maximum):
        return isinstance(value, str) and 0 < len(value) <= maximum and value == value.strip()

    identifiers, names, categories = set(), set(), set()
    for station in stations:
        if not isinstance(station, dict) or set(station) != {'id', 'name', 'minutes', 'categories'}:
            raise ValueError()
        ident, name, minutes, families = (station[key] for key in ('id', 'name', 'minutes', 'categories'))
        if (not text(ident, 64) or not text(name, 60) or type(minutes) is not int or not 1 <= minutes <= 120
                or not isinstance(families, list) or len(families) > 100 or not all(text(item, 200) for item in families)):
            raise ValueError()
        if ident in identifiers or name.casefold() in names or categories.intersection(families) or len(set(families)) != len(families):
            raise UserError('Les postes et les affectations doivent être uniques.')
        identifiers.add(ident)
        names.add(name.casefold())
        categories.update(families)
    if any(not text(ident, 64) or type(count) is not int or not 1 <= count <= 999 for ident, count in equipment.items()):
        raise ValueError()
    return data


class ServiceDesk(http.Controller):
    @http.route('/smartco/pos/desk/kitchen-layout', type='http', auth='user', methods=['GET'])
    @guarded()
    def read_kitchen_layout(self, env, config):
        return kitchen_layout(config)

    @http.route('/smartco/pos/desk/kitchen-layout/save', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded(write=True)
    def save_kitchen_layout(self, env, config, payload='', revision=''):
        if not env.user.has_group('point_of_sale.group_pos_manager'):
            raise AccessError('Droits de gestionnaire POS requis.')
        layout = validate_layout(payload)
        env.cr.execute('SELECT id FROM pos_config WHERE id = %s FOR UPDATE', (config.id,))
        config.invalidate_recordset(['smartco_kitchen_layout'])
        if revision != kitchen_layout(config)['revision']:
            raise UserError('Le plan a changé. Rechargez les réglages cuisine.')
        config.write({'smartco_kitchen_layout': layout})
        return kitchen_layout(config)

    @http.route('/smartco/pos/desk/orders', type='http', auth='user', methods=['GET'])
    @guarded()
    def orders(self, env, config, order_id=''):
        if order_id:
            return describe(scoped_order(env, config, order_id))
        orders = env['pos.order'].search([
            ('config_id', '=', config.id), ('company_id', '=', env.company.id),
            ('session_id.state', 'in', ('opened', 'opening_control', 'closing_control')),
            ('state', 'in', ('draft', 'paid', 'done', 'invoiced')),
        ], limit=201, order='date_order desc, id desc')
        return {'orders': [{
            'id': o.id, 'name': o.pos_reference or o.name, 'state': o.state, 'total': o.amount_total,
            'covers': o.customer_count, 'operator': o.user_id.name, 'lines': len(o.lines),
            'table': o.table_id.id or None, 'currency': o.currency_id.name, 'date': o.date_order,
        } for o in orders[:200]], 'truncated': len(orders) > 200}

    @http.route('/smartco/pos/desk/quote', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded()
    def quote(self, env, config, payload=''):
        _, quote, _, _ = quote_cart(env, config, payload)
        return quote

    @http.route('/smartco/pos/desk/save', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded(write=True)
    def save(self, env, config, payload='', order_id='', version='', reference='', table_id='', covers='1'):
        rows, quote, values, native_lines = quote_cart(env, config, payload)
        model = env['pos.order']
        table = scoped_table(env, config, table_id) if table_id else env['restaurant.table']
        covers = int(covers)
        if not 1 <= covers <= (table.seats if table else 99):
            raise UserError('Nombre de couverts incompatible avec cette table.')
        if table and not config.module_pos_restaurant:
            raise UserError('Le mode restaurant doit être activé.')
        if order_id:
            current = scoped_order(env, config, order_id)
            lock_order(current, version, editable=True)
            if current.session_id.id != quote['session_id'] or current.table_id != table:
                raise UserError('La table ou la session a changé.')
            if current.payment_ids:
                raise UserError('La commande comporte déjà un règlement.')
            if current.partner_id or current.pricelist_id != config.pricelist_id or current.fiscal_position_id != config.default_fiscal_position_id:
                raise UserError('Tarification spécifique : reprenez la commande dans le POS natif.')
            values.pop('date_order')
            order_uuid = current.uuid
        else:
            order_uuid = str(uuid5(NAMESPACE_URL, f'{request.db}:{config.id}:desk:{uuid(reference)}'))
            env.cr.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (order_uuid,))
            current = model.search([('uuid', '=', order_uuid), ('config_id', '=', config.id)], limit=1)
            if current:
                if current.table_id != table or current.state != 'draft':
                    raise UserError('Référence déjà utilisée. Rechargez la commande.')
                # Replay after network uncertainty must not apply edits.
                if [(l.uuid, l.product_id.id, l.qty, l.note or '', l.course_id.index or 0, l.discount)
                    for l in current.lines] != [(r['id'], r['product_id'], r['qty'], r['note'], r['course'], r['discount']) for r in rows]:
                    raise UserError('Référence déjà utilisée pour une autre commande.')
                return describe(current)
            if table:
                env.cr.execute('SELECT id FROM restaurant_table WHERE id = %s FOR UPDATE', (table.id,))
                if model.search_count([('config_id', '=', config.id), ('table_id', '=', table.id), ('state', '=', 'draft')], limit=1):
                    raise UserError('Cette table a déjà une commande ouverte. Rechargez le plan de salle.')
        old = {l.uuid: l for l in current.lines}
        incoming = {row['id']: row for row in rows}
        for key, line in old.items():
            row = incoming.get(key)
            if line.prep_line_ids and (not row or (line.product_id.id, line.qty, line.note or '', line.course_id.index or 0, line.discount)
                                      != (row['product_id'], row['qty'], row['note'], row['course'], row['discount'])):
                raise UserError('Une ligne envoyée en cuisine doit être corrigée dans le POS natif.')
        commands = [Command.delete(line.id) for key, line in old.items() if key not in incoming]
        for row, item in zip(rows, native_lines, strict=True):
            commands.append(Command.create({**item, 'uuid': row['id'], 'note': row['note']}))
        values.update(uuid=order_uuid, table_id=table.id or False, customer_count=covers, lines=[list(command) for command in commands])
        model.sync_from_ui([values])
        saved = model.search([('uuid', '=', order_uuid), ('config_id', '=', config.id)], limit=1)
        if not saved or saved.state != 'draft' or saved.currency_id.compare_amounts(saved.amount_total, quote['total']):
            raise UserError('Le brouillon Odoo ne correspond pas au chiffrage.')
        courses = {course.index: course for course in saved.course_ids}
        for line in saved.lines:
            index = incoming[line.uuid]['course']
            if index and index not in courses:
                courses[index] = env['restaurant.order.course'].create({'name': f'Suite {index}', 'order_id': saved.id, 'index': index})
            line.course_id = courses[index] if index else False
        return describe(saved)

    @http.route('/smartco/pos/desk/kitchen', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded(write=True)
    def kitchen(self, env, config, order_id='', version='', course='', action='send', reference=''):
        order = scoped_order(env, config, order_id)
        lock_order(order)
        key = f'desk:{order.id}:{action}:{uuid(reference)}'
        audits = env['smartco.pos.audit.event']
        existing = audits.search([('config_id', '=', config.id), ('event_key', '=', key)], limit=1)
        if existing:
            return {'order': describe(order), 'ticket': {**existing.payload, 'event_id': existing.id}}
        if action not in ('send', 'fire', 'duplicate'):
            raise ValueError()
        index = int(course or 0)
        if not 0 <= index <= 20:
            raise ValueError()
        lock_order(order, version, editable=action != 'duplicate')
        if action == 'fire':
            target = order.course_ids.filtered(lambda item: item.index == index)
            if len(target) != 1 or not target.line_ids:
                raise UserError('Cette suite ne contient aucune ligne.')
            if not all(line.prep_line_ids for line in target.line_ids):
                raise UserError('Envoyez d’abord la commande en cuisine.')
            if not target.fired:
                target.write({'fired': True, 'fired_date': fields.Datetime.now()})
        elif action == 'send':
            env['pos.prep.order'].update_last_order_change(order)
        elif not order.prep_order_ids:
            raise UserError('Cette commande ne possède aucun envoi à réimprimer.')
        payload = {
            'order': order.pos_reference or order.name, 'table': order.table_id.display_name or 'Comptoir',
            'course': index, 'action': action, 'operator': env.user.name,
            'timestamp': fields.Datetime.to_string(fields.Datetime.now()),
            'lines': [{'name': line.product_id.display_name, 'qty': line.qty, 'note': line.note or ''}
                      for line in order.lines if line.prep_line_ids and (not index or line.course_id.index == index)],
        }
        audit = audits.create({'config_id': config.id, 'company_id': env.company.id, 'event_key': key, 'payload': payload})
        return {'order': describe(order), 'ticket': {**payload, 'event_id': audit.id}}

    @http.route('/smartco/pos/desk/pay', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded(write=True)
    def pay(self, env, config, order_id='', version='', amount='', reference=''):
        order = scoped_order(env, config, order_id)
        lock_order(order)
        wanted = Decimal(amount)
        if not wanted.is_finite() or not 0 < wanted <= 100000 or wanted != wanted.quantize(Decimal('.01')):
            raise UserError('Montant de test invalide.')
        payment_uuid = str(uuid5(NAMESPACE_URL, f'{request.db}:{order.id}:pay:{uuid(reference)}'))
        payment = order.payment_ids.filtered(lambda row: row.uuid == payment_uuid)
        if payment:
            if order.currency_id.compare_amounts(payment.amount, float(wanted)):
                raise UserError('Référence de règlement déjà utilisée.')
            return describe(order)
        lock_order(order, version, editable=True)
        methods = config.payment_method_ids.filtered(lambda method:
            method.name == 'SmartCo · Paiement de test' and method.type == 'bank'
            and method.payment_method_type == 'none' and method.journal_id.code == 'SCQA' and not method.journal_id.bank_account_id)
        if len(methods) != 1 or config.cash_rounding or order.currency_id.compare_amounts(float(wanted), order.amount_total-order.amount_paid) > 0:
            raise UserError('Le règlement de test est indisponible ou dépasse le reste dû.')
        order.add_payment({'pos_order_id': order.id, 'amount': float(wanted), 'payment_method_id': methods.id, 'uuid': payment_uuid})
        if order.currency_id.is_zero(order.amount_total-order.amount_paid):
            if order.to_invoice:
                raise UserError('Confirmez cette commande depuis le POS Odoo.')
            order._process_saved_order(False)
        return describe(order)

    @http.route('/smartco/pos/desk/catalog', type='http', auth='user', methods=['GET'])
    @guarded()
    def catalog(self, env, config):
        model, domain = candidates(env, config)
        products = model.search(domain, limit=501)
        prices = config.pricelist_id._get_products_price(products[:500], quantity=1, currency=config.currency_id)
        return {'products': [{
            'id': p.id, 'price': prices.get(p.id), 'description': p.description_sale or '',
            'photo': bool(p.image_128),
        } for p in products[:500]], 'truncated': len(products) > 500, 'currency': config.currency_id.name}

    @http.route('/smartco/pos/desk/report', type='http', auth='user', methods=['GET'])
    @guarded()
    def report(self, env, config, days='7', sites=''):
        days = int(days)
        if days not in (7, 14, 28):
            raise ValueError()
        ids = {int(value) for value in sites.split(',') if value} or {config.id}
        if len(ids) > 20:
            raise ValueError()
        available = env['pos.config'].search([('id', 'in', list(ids)), ('company_id', '=', env.company.id)])
        if set(available.ids) != ids:
            raise AccessError('Établissement hors périmètre.')
        end = datetime.now(timezone.utc).replace(tzinfo=None)
        start = end - timedelta(days=days)
        domain = [('company_id', '=', env.company.id), ('config_id', 'in', list(ids)),
                  ('state', 'in', ('paid', 'done', 'invoiced'))]

        def period(first, last):
            records = limit_batch(env['pos.order'].search(domain + [('date_order', '>=', first), ('date_order', '<', last)], limit=2501))
            rows = records.read(['state', 'amount_total', 'currency_id'])
            return records, metrics(rows)

        orders, current = period(start, end)
        _, previous = period(start - timedelta(days=days), start)
        _, last_year = period(start - relativedelta(years=1), end - relativedelta(years=1))
        totals = defaultdict(Decimal)
        for order in orders:
            totals[(order.session_id.name, order.currency_id.name)] += Decimal(str(order.amount_total))
        return {'current': current, 'previous': previous, 'last_year': last_year, 'days': days,
                'services': [{'name': name, 'currency': currency, 'total': str(total)} for (name, currency), total in sorted(totals.items())],
                'note': 'Ventes POS signées, tests inclus. Horodatage UTC.'}

    @http.route('/smartco/pos/desk/pickups', type='http', auth='user', methods=['GET'])
    @guarded()
    def pickups(self, env, config):
        events = env['smartco.pos.channel.event'].search([
            ('config_id', '=', config.id), ('company_id', '=', env.company.id), ('provider', '=', 'rm:web'),
        ], limit=201, order='id desc')
        events = events[:200].filtered(lambda event: (event.payload or {}).get('kind') == 'order_request'
                                      and (event.payload or {}).get('mode') == 'pickup')
        audit = env['smartco.pos.audit.event']
        result = []
        for event in events:
            last = audit.search([
                ('config_id', '=', config.id), ('event_key', '=like', f'desk-pickup:{event.id}:%'),
            ], limit=1, order='id desc')
            result.append({'id': event.id, 'name': event.external_ref, 'date': event.create_date,
                           'status': last.payload['status'] if last else 'received'})
        return {'rows': result}

    @http.route('/smartco/pos/desk/fulfil', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded(write=True)
    def fulfil(self, env, config, channel='', ident='', status='', reference=''):
        ref = uuid(reference)
        chain = ('received', 'accepted', 'preparing', 'ready', 'dispatched', 'delivered')
        events = env['smartco.pos.channel.event']
        audits = env['smartco.pos.audit.event']
        if channel == 'pickup':
            event = events.search([('id', '=', int(ident)), ('config_id', '=', config.id), ('provider', '=', 'rm:web')], limit=1)
            if not event or (event.payload or {}).get('kind') != 'order_request' or event.payload.get('mode') != 'pickup':
                raise AccessError('Retrait inaccessible.')
            prefix = f'desk-pickup:{event.id}:'
            env.cr.execute('SELECT id FROM smartco_pos_channel_event WHERE id = %s FOR UPDATE', (event.id,))
            audit_domain = [('config_id', '=', config.id), ('event_key', '=like', prefix + '%')]
            last = audits.search(audit_domain, limit=1, order='id desc')
            prior = last.payload['status'] if last else 'received'
            if prior == status:
                return {'status': status}
            if status not in chain or chain.index(status) != chain.index(prior) + 1:
                raise UserError('Étape de retrait incompatible.')
            audits.create({'config_id': config.id, 'event_key': prefix + ref, 'payload': {'status': status}})
            return {'status': status}
        if channel not in ('ubereats', 'deliveroo', 'other') or not ident.startswith('smartco-test-') or ident != 'smartco-test-' + uuid(ident.removeprefix('smartco-test-')):
            raise AccessError('Seuls les tickets partenaires de recette sont modifiables.')
        env.cr.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (f'desk:{config.id}:{channel}:{ident}',))
        provider = f'rm-inbox:delivery:{channel}'
        rows = events.search([
            ('config_id', '=', config.id), ('provider', '=', provider),
            ('external_ref', '=like', ident + ':%'),
        ], limit=101)
        if len(rows) > 100:
            raise UserError('Historique trop long.')
        latest = latest_delivery([row.payload for row in rows]) if rows else []
        prior = latest[0]['status'] if latest else None
        if prior == status:
            return {'status': status}
        if status not in chain or chain.index(status) != (chain.index(prior) + 1 if prior else 0):
            raise UserError('Étape de livraison incompatible.')
        payload = normalize({'kind':'delivery', 'platform':channel, 'order_ref':ident,
                             'event_ref':f'{ident}:{status}', 'status':status,
                             'occurred_at':datetime.now(timezone.utc).isoformat()})
        name, external_ref = key(payload)
        events.create({'config_id': config.id, 'provider': name, 'external_ref': external_ref, 'payload': payload})
        return {'status': status}

    @http.route('/smartco/pos/desk/print', type='http', auth='user', methods=['POST'], csrf=True)
    @guarded(write=True)
    def queue_print(self, env, config, event_id=''):
        events = env['smartco.pos.audit.event']
        event = events.search([('id', '=', int(event_id)), ('config_id', '=', config.id),
                               ('company_id', '=', env.company.id)], limit=1)
        if not event or not event.event_key.startswith('desk:') or event.payload.get('action') != 'duplicate':
            raise AccessError('Duplicata inaccessible.')
        env.cr.execute('SELECT id FROM smartco_pos_audit_event WHERE id = %s FOR UPDATE', (event.id,))
        key = f'desk-print:{event.id}'
        job = events.search([('config_id', '=', config.id), ('event_key', '=', key)], limit=1)
        if not job:
            job = events.create({'config_id': config.id, 'event_key': key, 'payload': event.payload})
        return {'job_id': job.id, 'state': 'pending'}

    @http.route('/smartco/pos/desk/print-feed', type='http', auth='user', methods=['GET'])
    @guarded()
    def print_feed(self, env, config, after='0'):
        if not request.db.startswith('smartco_test_') or os.getenv('SMARTCO_SERVICE_DESK') != '1':
            raise AccessError('File de recette désactivée.')
        jobs = env['smartco.pos.audit.event'].search([
            ('config_id', '=', config.id), ('company_id', '=', env.company.id),
            ('event_key', '=like', 'desk-print:%'), ('id', '>', int(after)),
        ], limit=100, order='id')
        return {'jobs': [{'id': job.id, 'document': job.payload} for job in jobs]}

    @http.route('/smartco/pos/desk/operations', type='http', auth='user', methods=['GET'])
    @guarded()
    def operations(self, env, config, area=''):
        if area == 'settings':
            session = config.current_session_id
            return {'title': config.name, 'rows': [
                {'name': 'Opérateur connecté', 'value': env.user.name},
                {'name': 'Session POS en cours', 'value': session.name if session else 'Aucune'},
                {'name': 'État de session', 'value': session.state if session else 'Fermée'},
                {'name': 'Devise', 'value': config.currency_id.name},
                {'name': 'Tarif par défaut', 'value': config.pricelist_id.name or 'Aucun'},
                {'name': 'Moyens de paiement', 'value': ', '.join(config.payment_method_ids.mapped('name'))},
                {'name': 'Imprimantes configurées', 'value': ', '.join((config.preparation_printer_ids | config.receipt_printer_ids).mapped('name')) or 'Aucune'},
            ]}
        if area == 'inventory':
            if not env.user.has_group('stock.group_stock_user'):
                raise AccessError('Droits Inventaire requis pour les quantités.')
            location = config.picking_type_id.default_location_src_id
            if not location:
                return {'title': 'Aucun emplacement source configuré', 'rows': []}
            model, domain = candidates(env, config)
            products = model.search(domain, limit=101)
            if len(products) > 100:
                return {'title': 'Catalogue trop large : ouvrez Inventaire pour les quantités', 'rows': []}
            products = products.filtered('is_storable').with_context(location=location.id)
            return {'title': location.display_name, 'rows': [
                {'name': item.display_name, 'value': str(item.qty_available) + ' ' + item.uom_id.name}
                for item in products
            ]}
        if area != 'accounting':
            raise ValueError()
        session = config.current_session_id
        if not session:
            return {'title': 'Aucune session POS ouverte', 'rows': []}
        payments = limit_batch(env['pos.payment'].search([
            ('session_id', '=', session.id), ('company_id', '=', env.company.id),
            ('pos_order_id.state', 'in', ('paid', 'done', 'invoiced')),
        ], limit=2501))
        grouped = defaultdict(Decimal)
        for payment in payments:
            grouped[payment.payment_method_id.name] += Decimal(str(payment.amount))
        return {'title': session.name, 'rows': [
            {'name': name, 'value': f'{amount:.2f} {config.currency_id.name}'} for name, amount in sorted(grouped.items())
        ]}

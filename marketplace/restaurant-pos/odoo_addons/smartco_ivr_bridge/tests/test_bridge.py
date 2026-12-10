from datetime import datetime, timedelta, timezone

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBridge(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env.company
        cls.config = cls.env['pos.config'].create({'name': 'Restaurant IVR recette', 'module_pos_restaurant': True})
        floor = cls.env['restaurant.floor'].create({
            'name': 'Salle IVR', 'pos_config_ids': [Command.link(cls.config.id)],
        })
        cls.env['restaurant.table'].create({'floor_id': floor.id, 'table_number': 101, 'seats': 4})
        cls.number = '+33100009987'
        cls.env['smartco.ivr.route'].create({
            'number': cls.number, 'config_id': cls.config.id, 'booking_enabled': True,
            'transfer_number': '+33100009988',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Dessert IVR recette', 'available_in_pos': True, 'list_price': 5,
        })

        def account(login, group, scope):
            groups = cls.env.ref('base.group_user') | cls.env.ref('smartco_ivr_bridge.' + group)
            return cls.env['res.users'].create({
                'name': login, 'login': login, 'company_id': scope.id,
                'company_ids': [Command.set(scope.ids)], 'group_ids': [Command.set(groups.ids)],
            })

        writer = account('test_restaurant_ivr_writer', 'group_ivr_ingest', company)
        reader = account('test_restaurant_ivr_360', 'group_360_read', company)
        other = cls.env['res.company'].create({'name': 'Autre société IVR recette'})
        unrelated = account('test_restaurant_ivr_unrelated', 'group_360_read', other)
        events = cls.env['smartco.ivr.event']
        cls.writer = events.with_user(writer)
        cls.reader = events.with_user(reader)
        cls.unrelated = events.with_user(unrelated).with_context(allowed_company_ids=other.ids)

    def test_scoped_feed_and_replays(self):
        args = dict(number=self.number, call_id='recipe-call', event_key='started', topic='booking')
        first = self.writer.ingest(**args)
        self.assertEqual(self.writer.ingest(**args), first)
        self.assertEqual(self.reader.feed(call_id='recipe-call')['events'], [first])
        self.assertEqual(self.unrelated.feed(call_id='recipe-call')['events'], [])
        with self.assertRaises(ValidationError):
            self.writer.ingest(**args, outcome='closed')
        with self.assertRaises(AccessError):
            self.reader.ingest(**args)

    def test_booking_lifecycle_and_takeaway(self):
        menu = self.writer.menu(self.number, search='Dessert IVR recette')
        self.assertEqual([item['id'] for item in menu['items']], self.product.ids)
        begin = datetime.now(timezone.utc) + timedelta(days=1)
        start, stop = begin.isoformat(), (begin + timedelta(hours=1)).isoformat()
        booking = self.writer.create_booking(self.number, 'recipe-call', 'booking', start, stop, 4, confirmed=True)
        self.assertEqual(booking['status'], 'confirmed')
        after = (begin + timedelta(hours=2)).isoformat()
        after_stop = (begin + timedelta(hours=3)).isoformat()
        available = self.writer.availability(self.number, start, stop, 4, [{'start': after, 'stop': after_stop}])
        self.assertFalse(available['available'])
        self.assertEqual(len(available['alternatives']), 1)
        moved = self.writer.change_booking(
            self.number, booking['reference'], after, after_stop, 4, booking['revision'], confirmed=True,
        )
        self.assertNotEqual(moved['revision'], booking['revision'])
        self.assertEqual(self.writer.cancel_booking(self.number, booking['reference'], confirmed=True)['status'], 'cancelled')
        lines = [{'product_id': self.product.id, 'qty': 1}]
        request = self.writer.request_pickup(self.number, 'recipe-call', 'pickup', lines, confirmed=True)
        self.assertEqual(request['status'], 'pending_review')
        self.assertEqual(self.writer.request_pickup(self.number, 'recipe-call', 'pickup', lines, confirmed=True), request)

import json
from pathlib import Path
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError

@tagged('post_install', '-at_install')
class TestContract(TransactionCase):
    def test_native_registry(self):
        for name in ('pos.order','pos.order.line','pos.payment','stock.move','account.move','res.partner','mrp.bom'):
            self.assertIn(name, self.env)
    def test_mapping(self):
        rows=json.loads((Path(__file__).parent.parent/'mapping.json').read_text())
        self.assertEqual(len({r['screen'] for r in rows}),len(rows))
        for row in rows:
            for name in row['models']:
                if name.startswith('smartco.'):
                    self.assertIn(name,self.env)
    def test_audit_immutable(self):
        model=self.env['smartco.pos.audit.event']
        with self.assertRaises(AccessError): model.browse().write({})
        with self.assertRaises(AccessError): model.browse().unlink()

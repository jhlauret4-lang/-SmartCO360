import importlib.util, pathlib, sys, types, unittest
root=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core'
# Load pure helpers without importing Odoo addon package.
pkg=types.ModuleType('rm_native_testpkg');pkg.__path__=[str(root)];sys.modules[pkg.__name__]=pkg
from rm_native_testpkg.rm_native_contract import native_request, stable_uuid, quote_digest
class Native(unittest.TestCase):
    def data(self):return dict(kind='order_request',channel='counter',reference='req-123456',confirmed=True,mode='pickup',lines=[{'product_id':1,'qty':2}])
    def test_allowed(self):self.assertEqual(native_request(self.data())['lines'][0]['qty'],2)
    def test_channels(self):
        for channel in ['web','qr','ivr','whatsapp','aggregator']:
            with self.assertRaises(ValueError):native_request({**self.data(),'channel':channel})
    def test_modes(self):
        for changes in [{'mode':'delivery'},{'mode':'dine_in','table_id':1}]:
            with self.assertRaises(ValueError):native_request({**self.data(),**changes})
    def test_untrusted_amount(self):
        for key in ['payment','amount_total','state','price','discount','session_id','uuid']:
            with self.assertRaises(ValueError):native_request({**self.data(),key:0})
    def test_deterministic(self):self.assertEqual(stable_uuid('db',1,2,'req'),stable_uuid('db',1,2,'req'))
    def test_scope_and_line_isolation(self):
        a=stable_uuid('db',1,2,'req');self.assertEqual(len({a,stable_uuid('db2',1,2,'req'),stable_uuid('db',2,2,'req'),stable_uuid('db',1,3,'req'),stable_uuid('db',1,2,'req','1')}),5)
    def test_digest_change(self):
        a=quote_digest([1,2],self.data(),{'total':2,'tax':1});self.assertNotEqual(a,quote_digest([1,2],self.data(),{'total':3,'tax':1}));self.assertNotEqual(a,quote_digest([1,3],self.data(),{'total':2,'tax':1}))
    def test_digest_canonical(self):self.assertEqual(quote_digest([1],self.data(),{'tax':1,'total':2}),quote_digest([1],self.data(),{'total':2,'tax':1}))
    def test_nonfinite(self):
        with self.assertRaises(ValueError):quote_digest([1],self.data(),{'total':float('nan')})

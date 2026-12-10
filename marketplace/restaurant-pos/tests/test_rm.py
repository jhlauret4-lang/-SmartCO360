import importlib.util, pathlib, unittest
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_contract.py'
spec=importlib.util.spec_from_file_location('rm_contract',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class RM(unittest.TestCase):
    def order(self,**kw):return dict(kind='order_request',channel='ivr',reference='ref-123456',confirmed=True,mode='pickup',lines=[{'product_id':1,'qty':2}],**kw)
    def test_merge_and_sort(self):
        x=self.order();x['lines']+=[{'product_id':1,'qty':3},{'product_id':2,'qty':1}];self.assertEqual(m.normalize(x)['lines'],[{'product_id':1,'qty':5},{'product_id':2,'qty':1}])
    def test_no_confirmation(self):
        x=self.order();x['confirmed']=False
        with self.assertRaises(ValueError):m.normalize(x)
    def test_no_client_price(self):
        x=self.order();x['lines'][0]['price']=0
        with self.assertRaises(ValueError):m.normalize(x)
    def test_no_payment(self):
        with self.assertRaises(ValueError):m.normalize(self.order(payment='confirmed'))
    def test_no_extra_pii(self):
        with self.assertRaises(ValueError):m.normalize(self.order(phone='123'))
    def test_table_required(self):
        x=self.order();x['mode']='dine_in'
        with self.assertRaises(ValueError):m.normalize(x)
    def test_qty_boolean_and_total_limit(self):
        for lines in [[{'product_id':True,'qty':1}],[{'product_id':1,'qty':70},{'product_id':1,'qty':30}]]:
            x=self.order();x['lines']=lines
            with self.assertRaises(ValueError):m.normalize(x)
    def test_reservation(self):
        x=dict(kind='reservation_request',channel='web',reference='reference-1',confirmed=True,table_id=1,covers=2,start='2030-01-01T10:00:00Z',stop='2030-01-01T12:00:00Z');self.assertEqual(m.normalize(x)['covers'],2);x['stop']='2030-01-01T09:00:00Z'
        with self.assertRaises(ValueError):m.normalize(x)
    def test_utc_required(self):
        for s in ['2030-01-01T10:00:00','2030-01-01T10:00:00+01:00']:
            with self.assertRaises(ValueError):m.utc(s)
    def test_replay(self):
        x=m.normalize(self.order());self.assertIsNone(m.existing_result([],x));self.assertEqual(m.existing_result([{'id':2,'payload':x}],x),2)
        with self.assertRaises(ValueError):m.existing_result([{'id':2,'payload':{}}],x)
        with self.assertRaises(ValueError):m.existing_result([{'id':2,'payload':x},{'id':3,'payload':x}],x)
    def test_no_totals_truncated(self):self.assertIsNone(m.metrics([],True))
    def test_report_currency_and_signed(self):
        rows=[{'state':'paid','currency_id':[1,'EUR'],'amount_total':10},{'state':'done','currency_id':[1,'EUR'],'amount_total':-2},{'state':'draft','currency_id':[1,'EUR'],'amount_total':999},{'state':'paid','currency_id':[2,'CHF'],'amount_total':7}]
        self.assertEqual(m.metrics(rows),[{'currency':'EUR','count':2,'total':'8','average':'4.00'},{'currency':'CHF','count':1,'total':'7','average':'7.00'}])

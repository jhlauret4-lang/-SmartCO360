import pathlib,sys,types,unittest
from datetime import datetime,timezone
root=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core'
pkg=types.ModuleType('rm_service_testpkg');pkg.__path__=[str(root)];sys.modules[pkg.__name__]=pkg
from rm_service_testpkg.rm_service_contract import reservation, overlaps, table_projection, prep_delta, layout_projection
class Service(unittest.TestCase):
    now=datetime(2026,12,8,tzinfo=timezone.utc)
    def booking(self,**kw):return dict(kind='reservation_request',channel='ivr',reference='req-123456',confirmed=True,table_id=1,covers=2,start='2026-12-09T12:00:00Z',stop='2026-12-09T13:00:00Z',**kw)
    def test_booking(self):self.assertEqual(reservation(self.booking(),self.now)[0]['covers'],2)
    def test_past(self):
        with self.assertRaises(ValueError):reservation(self.booking(),datetime(2026,12,10,tzinfo=timezone.utc))
    def test_horizon(self):
        with self.assertRaises(ValueError):reservation({**self.booking(),'start':'2027-12-09T12:00:00Z','stop':'2027-12-09T13:00:00Z'},self.now)
    def test_no_order(self):
        with self.assertRaises(ValueError):reservation(dict(kind='order_request',channel='counter',reference='req-123456',confirmed=True,mode='pickup',lines=[{'product_id':1,'qty':1}]),self.now)
    def test_overlap(self):self.assertTrue(overlaps(1,3,2,4));self.assertFalse(overlaps(1,2,2,4))
    def test_projection(self):
        rows=table_projection([{'id':1},{'id':2}],[{'id':10,'state':'draft','table_id':[1,'T1']},{'id':11,'state':'paid','table_id':[1,'T1']},{'id':12,'state':'draft','table_id':[3,'Other']}]);self.assertEqual([o['id'] for o in rows[0]['draft_orders']],[10]);self.assertEqual(rows[1]['draft_orders'],[])
    def test_delta(self):self.assertEqual(prep_delta(3,1),2);self.assertEqual(prep_delta(3,3),0)
    def test_invalid_delta(self):
        for a,b in [(1,2),(1,-1),(-1,0)]:
            with self.assertRaises(ValueError):prep_delta(a,b)
    def test_native_layout(self):
        p=layout_projection({'table_number':12,'floor_plan_layout':{'left':23,'top':45,'width':130,'height':90,'shape':'round'}});self.assertEqual((p['name'],p['position_h'],p['position_v'],p['width'],p['shape']),('Table 12',23,45,130,'round'))
    def test_bad_layout(self):
        p=layout_projection({'floor_plan_layout':{'left':float('nan'),'width':-1,'height':True}});self.assertEqual((p['position_h'],p['width'],p['height']),(0,100,100))

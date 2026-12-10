import unittest, importlib.util, pathlib
from decimal import Decimal
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_cost_contract.py'
spec=importlib.util.spec_from_file_location('rm_cost_contract',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Cost(unittest.TestCase):
 def row(self,**kw):return dict(dict(product_id=1,name='Plat',currency='EUR',qty=2,revenue=20,cost=8,computed=True,refund=False,combo=False),**kw)
 def test_yield(self):self.assertEqual(m.ingredient_cost(3,10,5),Decimal('1.5'))
 def test_invalid_yield(self):
  for y in (0,-1,float('inf'),True):
   with self.assertRaises(ValueError):m.ingredient_cost(3,y,5)
 def test_negative_cost(self):
  with self.assertRaises(ValueError):m.ingredient_cost(3,1,-1)
 def test_pending_cost(self):
  g=m.aggregate_sales([self.row(),self.row(computed=False,cost=0)])['rows'][0];self.assertEqual((g['revenue'],g['covered_revenue'],g['cost'],g['margin'],g['pending'],g['cost_ratio']),(40,20,8,12,1,40))
 def test_all_pending(self):
  g=m.aggregate_sales([self.row(computed=False)])['rows'][0];self.assertIsNone(g['cost']);self.assertIsNone(g['margin']);self.assertIsNone(g['cost_ratio'])
 def test_refund(self):self.assertEqual(m.aggregate_sales([self.row(refund=True),self.row(qty=-2)])['excluded']['refund_or_nonpositive'],2)
 def test_combo(self):self.assertEqual(m.aggregate_sales([self.row(combo=True)])['excluded']['combo'],1)
 def test_currency(self):self.assertEqual(len(m.aggregate_sales([self.row(),self.row(currency='CHF')])['rows']),2)
 def test_zero_revenue(self):self.assertIsNone(m.aggregate_sales([self.row(revenue=0)])['rows'][0]['cost_ratio'])
 def test_negative_native_cost(self):self.assertEqual(m.aggregate_sales([self.row(cost=-2)])['rows'][0]['pending'],1)
 def test_nonfinite(self):
  with self.assertRaises(ValueError):m.aggregate_sales([self.row(revenue=float('nan'))])

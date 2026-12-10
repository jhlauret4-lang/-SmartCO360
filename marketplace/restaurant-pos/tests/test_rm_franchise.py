import unittest,importlib.util,pathlib
from datetime import date
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_franchise_contract.py'
s=importlib.util.spec_from_file_location('franchise',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Franchise(unittest.TestCase):
 def site(self,c=1,s=2,cur='EUR'):return dict(company_id=c,site_id=s,currency=cur,site='Test',company='Groupe')
 def order(self,c=1,s=2,cur='EUR',i=3,ht='10',ttc='11'):return dict(company_id=c,site_id=s,currency=cur,order_id=i,ht=ht,ttc=ttc)
 def test_ids(self):self.assertEqual(m.ids('2,1'),[2,1])
 def test_invalid_ids(self):
  for x in ('','0','-1','1,1','1,',' 1','2147483648',','.join(str(i) for i in range(1,12))):
   with self.assertRaises(ValueError):m.ids(x)
 def test_scope(self):self.assertEqual(m.authorized([2],[1,2]),[2])
 def test_scope_default_active_only(self):self.assertEqual(m.active_scope(None,[1,2],1),{1})
 def test_scope_intersection(self):self.assertEqual(m.active_scope([1,2,3],[1,2],1),{1,2})
 def test_cross_scope(self):
  with self.assertRaises(ValueError):m.authorized([3],[1,2])
 def test_separate_companies(self):
  r=m.benchmark([self.site(),self.site(2,4,'CHF')],[self.order(),self.order(2,4,'CHF')]);self.assertEqual([(x['currency'],x['total_ht']) for x in r],[('EUR','10'),('CHF','10')])
 def test_empty_site(self):self.assertEqual(m.benchmark([self.site()],[])[0]['count'],0)
 def test_refund(self):self.assertEqual(m.benchmark([self.site()],[self.order(),self.order(i=5,ht='-4',ttc='-4.4')])[0]['total_ht'],'6')
 def test_duplicate_order(self):
  with self.assertRaises(ValueError):m.benchmark([self.site()],[self.order(),self.order()])
 def test_currency_drift(self):
  with self.assertRaises(ValueError):m.benchmark([self.site()],[self.order(cur='USD')])
 def test_royalty(self):self.assertEqual(m.royalty(1000,5,20)['estimate_unrounded'],'70')
 def test_negative_royalty(self):self.assertEqual(m.royalty(-100,5,20)['estimate_unrounded'],'20')
 def test_invalid_royalty(self):
  for x in (-1,101,'NaN',True):
   with self.assertRaises(ValueError):m.royalty(1000,x,0)
 def test_offer_dates(self):
  self.assertTrue(m.valid_offer(date(2026,1,1),date(2026,12,9),date(2026,12,9)));self.assertFalse(m.valid_offer(None,date(2026,12,8),date(2026,12,9)))
 def test_export(self):
  r=m.scope_export(dict(basis='test',start='a',stop='b',groups=[],secret='x'));self.assertFalse(r['execution_enabled']);self.assertNotIn('secret',r)
if __name__=='__main__':unittest.main()

import unittest,importlib.util,pathlib
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_accounting_contract.py'
s=importlib.util.spec_from_file_location('rm_accounting',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Accounting(unittest.TestCase):
 def row(self,**kw):return dict(reference='tx-1',date='2026-01-01',amount='-10.50',currency='EUR',status='completed')|kw
 def batch(self,*r):return m.normalize_batch(dict(account_ref='account-1',transactions=list(r)),'EUR','2026-01-01','2026-01-31')[1]
 def test_valid(self):self.assertEqual(self.batch(self.row())[0]['amount'],'-10.50')
 def test_pending(self):
  with self.assertRaises(ValueError):self.batch(self.row(status='pending'))
 def test_duplicate(self):
  with self.assertRaises(ValueError):self.batch(self.row(),self.row())
 def test_currency(self):
  with self.assertRaises(ValueError):self.batch(self.row(currency='USD'))
 def test_date(self):
  with self.assertRaises(ValueError):self.batch(self.row(date='2026-02-01'))
 def test_nan(self):
  with self.assertRaises(ValueError):self.batch(self.row(amount='NaN'))
 def test_zero(self):
  with self.assertRaises(ValueError):self.batch(self.row(amount='0'))
 def test_exact(self):self.assertEqual(m.compare(self.batch(self.row()),[dict(id=1,date='2026-01-01',amount='-10.5')])[0]['status'],'candidate')
 def test_signed(self):self.assertEqual(m.compare(self.batch(self.row()),[dict(id=1,date='2026-01-01',amount='10.5')])[0]['status'],'missing')
 def test_ambiguous(self):self.assertEqual(m.compare(self.batch(self.row()),[dict(id=i,date='2026-01-01',amount='-10.5') for i in (1,2)])[0]['status'],'ambiguous')
 def test_incoming_ambiguous(self):self.assertEqual(m.compare(self.batch(self.row(),self.row(reference='tx-2')),[dict(id=1,date='2026-01-01',amount='-10.5')])[0]['status'],'ambiguous')
 def test_extra_field(self):
  with self.assertRaises(ValueError):self.batch(self.row(iban='private'))
 def test_creative(self):
  b=m.creative_brief(1,2,[dict(id=3,name='Burger',cost=10)],'fr','menu','discovery');self.assertFalse(b['execution_enabled']);self.assertNotIn('cost',b['products'][0]);self.assertTrue(b['review_required'])
 def test_creative_channel(self):
  with self.assertRaises(ValueError):m.creative_brief(1,2,[dict(id=3,name='Burger')],'fr','other','discovery')
 def test_creative_duplicate(self):
  with self.assertRaises(ValueError):m.creative_brief(1,2,[dict(id=3,name='Burger')]*2,'fr','menu','discovery')
 def page(self,**kw):
  row=dict(id='tx-1',bank_account_id='acct-1',currency='EUR',status='completed',side='debit',amount_cents=1050,amount='10.50',settled_at='2026-01-01T10:00:00Z',is_external_transaction=False)|kw
  return dict(transactions=[row],meta=dict(current_page=1,total_pages=1,total_count=1,next_page=None))
 def qonto(self,*pages):return m.normalize_qonto_pages(list(pages),'acct-1','EUR','2026-01-01','2026-01-31')
 def test_qonto_signed(self):self.assertEqual(self.qonto(self.page())['transactions'][0]['amount'],'-10.5')
 def test_qonto_credit(self):self.assertEqual(self.qonto(self.page(side='credit'))['transactions'][0]['amount'],'10.5')
 def test_qonto_other_account(self):
  with self.assertRaises(ValueError):self.qonto(self.page(bank_account_id='other'))
 def test_qonto_amount_conflict(self):
  with self.assertRaises(ValueError):self.qonto(self.page(amount='20'))
 def test_qonto_incomplete(self):
  p=self.page();p['meta']['next_page']=2
  with self.assertRaises(ValueError):self.qonto(p)
 def test_qonto_external(self):
  with self.assertRaises(ValueError):self.qonto(self.page(is_external_transaction=True))
if __name__=='__main__':unittest.main()

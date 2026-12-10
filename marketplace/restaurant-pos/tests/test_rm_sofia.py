import unittest,importlib.util,pathlib,json
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_sofia_contract.py'
s=importlib.util.spec_from_file_location('sofia',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Sofia(unittest.TestCase):
 def test_seven_agents(self):self.assertEqual(len(m.AGENTS),7)
 def test_director_currencies(self):
  r=m.director([dict(currency='EUR',total=5),dict(currency='EUR',total=-2),dict(currency='USD',total=5)],1,2)
  self.assertEqual([(x['label'],x['value']) for x in r['details']],[('EUR','3'),('USD','5')]);self.assertEqual(len(r['recommendations']),2)
 def test_no_execution(self):
  for r in [m.director([],0,0),m.food([],0),m.buyer([]),m.planning([],7),m.reception({}),m.marketing([]),m.accounting(0,0,0)]:
   self.assertFalse(r['execution_enabled']);self.assertTrue(all(x['requires_human'] for x in r['recommendations']))
 def test_bad_count(self):
  for x in (-1,True,1.2):
   with self.assertRaises(ValueError):m.count(x)
 def test_bad_total(self):
  with self.assertRaises(ValueError):m.director([dict(currency='EUR',total='NaN')],0,0)
 def test_food_missing(self):
  r=m.food([dict(name='Plat',currency='EUR',segment='Cheval de trait')],2);self.assertEqual(r['metrics'][1]['value'],2);self.assertEqual(len(r['recommendations']),2)
 def test_buyer_positive(self):
  r=m.buyer([dict(name='A',to_order='3',uom='kg'),dict(name='B',to_order='0',uom='kg')]);self.assertEqual(len(r['details']),1)
 def test_planning(self):self.assertEqual(m.planning([12,12,15],7)['details'][0]['label'],'12:00 UTC')
 def test_planning_invalid(self):
  with self.assertRaises(ValueError):m.planning([24],7)
 def test_reception(self):self.assertEqual(m.reception({'ivr':3})['metrics'][0]['value'],3)
 def test_accounting_inconsistent(self):
  with self.assertRaises(ValueError):m.accounting(1,2,0)
 def test_llm_privacy(self):
  r=m.marketing([dict(name='PERSONAL_NAME',qty=3)]);r['config_id']=12345;r['payload']='RAW_MESSAGE';p=json.dumps(m.llm_payload(r));self.assertNotIn('PERSONAL_NAME',p);self.assertNotIn('12345',p);self.assertNotIn('RAW_MESSAGE',p)
 def test_bad_evidence(self):
  with self.assertRaises(ValueError):m.result('food',[],[],[m.advice('a','b',['missing'])],[])
 def test_llm_endpoint(self):self.assertEqual(m.endpoint('https://example.test/v1'),'https://example.test/v1/chat/completions')
 def test_llm_endpoint_reject(self):
  for u in ['http://host','https://user:pass@host','https://host/?x=1','https://host/other','https://host/#x']:
   with self.assertRaises(ValueError):m.endpoint(u)
 def test_completion(self):self.assertEqual(m.parse_completion(b'{"choices":[{"finish_reason":"stop","message":{"content":"Draft"}}]}'),'Draft')
 def test_completion_reject(self):
  for data in [{'finish_reason':'length','message':{'content':'x'}},{'finish_reason':'stop','message':{'content':'x','tool_calls':[{}]}},{'finish_reason':'stop','message':{'content':''}}]:
   with self.assertRaises(ValueError):m.parse_completion(json.dumps({'choices':[data]}).encode())
if __name__=='__main__':unittest.main()

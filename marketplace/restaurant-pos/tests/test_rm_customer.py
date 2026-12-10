import importlib.util, unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
p=Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_customer_contract.py'
s=importlib.util.spec_from_file_location('rm_customer_contract',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

class CustomerTests(unittest.TestCase):
    now=datetime(2026,12,9,10,tzinfo=timezone.utc)
    secret='a'*32
    def data(self):return dict(day='2026-12-10',time='19:30',covers=2,contact='test@example.org',confirmed=True)
    def test_brand(self):self.assertEqual(m.color('#AbCdEf'),'#abcdef');self.assertEqual(m.color('url(evil)'),'#ffdb45')
    def test_allowlist(self):self.assertEqual(m.publication_ids('2,3,2'),[2,3])
    def test_bad_allowlist(self):
        for v in ('','0','1, 2','1 OR 1=1','2147483648'):
            with self.assertRaises(ValueError):m.publication_ids(v)
    def test_token(self):
        t=m.token(self.secret,'db:1:2',self.now);self.assertEqual(m.verify_token(t,self.secret,'db:1:2',self.now),t.split('.')[0])
    def test_cross_scope(self):
        t=m.token(self.secret,'db:1:2',self.now)
        with self.assertRaises(ValueError):m.verify_token(t,self.secret,'db:1:3',self.now)
    def test_expiration(self):
        t=m.token(self.secret,'db',self.now)
        with self.assertRaises(ValueError):m.verify_token(t,self.secret,'db',self.now+timedelta(minutes=31))
    def test_tamper(self):
        t=m.token(self.secret,'db',self.now);t=t[:-1]+('0' if t[-1]!='0' else '1')
        with self.assertRaises(ValueError):m.verify_token(t,self.secret,'db',self.now)
    def test_origin(self):
        self.assertTrue(m.valid_origin('https://restaurant.test','https://restaurant.test'))
        for v in ('https://evil.test','http://restaurant.test','https://restaurant.test/','null'):
            self.assertFalse(m.valid_origin(v,'https://restaurant.test'))
        self.assertFalse(m.valid_origin('http://restaurant.test','http://restaurant.test'))
    def test_reservation(self):self.assertEqual(m.reservation(self.data(),self.now,'Europe/Paris')['start'],'2026-12-10T18:30:00+00:00')
    def test_reservation_reject(self):
        for changes in ({'covers':True},{'covers':13},{'confirmed':False},{'day':'2026-12-08'},{'contact':'abc'},{'contact':'x\n@example.org'},{'price':1}):
            with self.assertRaises(ValueError):m.reservation(self.data()|changes,self.now,'Europe/Paris')
    def test_dst(self):
        for d in ('2026-03-29','2026-10-25'):
            a=datetime.fromisoformat(d).replace(tzinfo=timezone.utc)-timedelta(days=1)
            with self.assertRaises(ValueError):m.reservation(self.data()|{'day':d,'time':'02:30'},a,'Europe/Paris')
    def test_native_link(self):
        self.assertEqual(m.public_native_link('consultation','table','/pos-self/5',5,True),'/pos-self/5')
        self.assertEqual(m.public_native_link('mobile','counter','/pos-self/5?access_token=abc',5,True),'/pos-self/5?access_token=abc')
        for mode,service,path in [('mobile','table','/pos-self/5?access_token=abc'),('kiosk','counter','/pos-self/5?access_token=abc'),('mobile','counter','/pos-self/5?access_token=abc&table_identifier=x'),('consultation','table','/pos-self/6'),('consultation','table','//evil.test')]:
            self.assertIsNone(m.public_native_link(mode,service,path,5,True))
        self.assertIsNone(m.public_native_link('consultation','table','/pos-self/5',5,False))

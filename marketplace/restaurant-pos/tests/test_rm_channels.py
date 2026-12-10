import unittest, importlib.util, pathlib, hashlib, hmac, base64
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_channels_contract.py'
spec=importlib.util.spec_from_file_location('rm_channels_contract',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Channels(unittest.TestCase):
    def wa(self):return {'object':'whatsapp_business_account','entry':[{'changes':[{'field':'messages','value':{'metadata':{'phone_number_id':'42'},'messages':[{'id':'wamid.abc','type':'text','text':{'body':'Deux cafés'},'from':'secret'}]}}]}]}
    def ivr(self):return {'reason':'speechDetected','account_sid':'acc','call_sid':'call','speech':{'is_final':True,'alternatives':[{'confidence':.9,'transcript':'Deux cafés'}]}}
    def test_signature(self):
        raw=b'hello';sig='sha256='+hmac.new(b'key',raw,hashlib.sha256).hexdigest();self.assertTrue(m.valid_meta(raw,sig,'key'));self.assertFalse(m.valid_meta(raw+b'!',sig,'key'));self.assertFalse(m.valid_meta(raw,sig,''))
    def test_basic(self):
        h='Basic '+base64.b64encode(b'user:password').decode();self.assertTrue(m.valid_basic(h,'user','password'));self.assertFalse(m.valid_basic(h,'user','wrong'));self.assertFalse(m.valid_basic(h,'',''))
    def test_wa_minimizes(self):
        items=m.whatsapp_messages(self.wa(),'42');self.assertEqual(items,[(m.reference('whatsapp','wamid.abc'),'Deux cafés')]);self.assertNotIn('secret',str(items))
    def test_wa_wrong_phone(self):
        with self.assertRaises(ValueError):m.whatsapp_messages(self.wa(),'43')
    def test_wa_status_only(self):
        p=self.wa();p['entry'][0]['changes'][0]['value'].pop('messages');self.assertEqual(m.whatsapp_messages(p,'42'),[])
    def test_ivr(self):self.assertEqual(m.speech_message(self.ivr(),'acc'),(m.reference('ivr','call'),'Deux cafés'))
    def test_ivr_wrong_account(self):
        with self.assertRaises(ValueError):m.speech_message(self.ivr(),'wrong')
    def test_ivr_low_confidence(self):
        p=self.ivr();p['speech']['alternatives'][0]['confidence']=.5
        with self.assertRaises(ValueError):m.speech_message(p,'acc')
    def test_ivr_interim(self):
        p=self.ivr();p['speech']['is_final']=False
        with self.assertRaises(ValueError):m.speech_message(p,'acc')
    def test_text(self):
        for v in ('','x'*2001,'abc\0'):
            with self.assertRaises(ValueError):m.clean_text(v)
    def test_qr(self):
        self.assertEqual(m.native_route('/pos-self/5?access_token=a&table_identifier=b',5),'/pos-self/5?access_token=a&table_identifier=b')
        for p in ('https://evil.test','//evil.test','/pos-self/6','/pos-self/5#x'):
            with self.assertRaises(ValueError):m.native_route(p,5)
    def test_reference(self):
        self.assertEqual(m.reference('ivr','x'),m.reference('ivr','x'));self.assertNotEqual(m.reference('ivr','x'),m.reference('whatsapp','x'))

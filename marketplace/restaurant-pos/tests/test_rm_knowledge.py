import unittest,importlib.util,pathlib,hashlib,json
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_knowledge_contract.py'
s=importlib.util.spec_from_file_location('rm_knowledge',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Knowledge(unittest.TestCase):
 def doc(self,id,text):return dict(id=id,name=f'Document {id}',sha256=hashlib.sha256(text.encode()).hexdigest(),text=text)
 def test_scope(self):
  h='a'*64;self.assertEqual(m.approvals(json.dumps({'1:2':{'3':h},'2:2':{'4':h}}),1,2),{3:h})
 def test_empty_scope(self):self.assertEqual(m.approvals('{}',1,2),{})
 def test_bad_approval(self):
  with self.assertRaises(ValueError):m.approvals('{"1:2":{"3":"bad"}}',1,2)
 def test_size_approval(self):
  with self.assertRaises(ValueError):m.approvals(json.dumps({'1:2':{str(i):'a'*64 for i in range(1,32)}}),1,2)
 def test_approval_content(self):
  raw='Fermeture de caisse'.encode();self.assertEqual(m.approved_text(raw,hashlib.sha256(raw).hexdigest()),raw.decode())
 def test_mutated(self):
  with self.assertRaises(ValueError):m.approved_text(b'Changed','a'*64)
 def test_binary(self):
  raw=b'\xff';
  with self.assertRaises(UnicodeError):m.approved_text(raw,hashlib.sha256(raw).hexdigest())
 def test_control(self):
  raw=b'abc\x00';
  with self.assertRaises(ValueError):m.approved_text(raw,hashlib.sha256(raw).hexdigest())
 def test_retrieve_accent(self):self.assertEqual(m.retrieve('procedure fermeture', [self.doc(1,'Procédure de fermeture'),self.doc(2,'Recette pizza')])[0]['attachment_id'],1)
 def test_no_match(self):self.assertEqual(m.retrieve('chocolat',[self.doc(1,'fermeture de caisse')]),[])
 def test_no_content(self):self.assertEqual(m.retrieve('caisse',[]),[])
 def test_stopwords(self):self.assertEqual(m.retrieve('le et la',[self.doc(1,'le et la')]),[])
 def test_offsets(self):
  d=self.doc(1,'pomme '*200+'fermeture caisse');r=m.retrieve('fermeture', [d])[0];self.assertEqual(r['excerpt'],d['text'][r['start']:r['end']]);self.assertEqual(r['sha256'],d['sha256'])
 def test_limit(self):self.assertEqual(len(m.retrieve('caisse',[self.doc(i,'caisse') for i in range(1,8)])),5)
 def test_campaign(self):
  b=dict(channel='menu',language='fr',objective='promotion',products=[dict(id=1,name='Burger')],execution_enabled=False,review_required=True);r=m.campaign(b,'Restaurant');self.assertEqual(r['format'],'A4');self.assertFalse(r['publication']['approved']);self.assertFalse(r['publication']['automatic']);self.assertEqual(r['body'],'Burger')
 def test_signage(self):self.assertEqual(m.campaign(dict(channel='signage',language='en',objective='discovery',products=[dict(id=1,name='Burger')]),'X')['format'],'1920x1080')
 def test_channel(self):
  with self.assertRaises(ValueError):m.campaign(dict(channel='unknown',language='en'),'X')
 def test_printable_escapes(self):
  b=dict(channel='menu',language='fr',objective='discovery',products=[dict(id=1,name='<script>alert(1)</script>')]);h=m.printable(m.campaign(b,'<img onerror=x>'));self.assertNotIn('<script>',h);self.assertNotIn('<img ',h);self.assertIn('&lt;script&gt;',h);self.assertIn('BROUILLON',h)
 def test_cited(self):self.assertEqual(m.cited_answer('{"answer":"Consulter la procédure","citations":[1]}',2)['citations'],[1])
 def test_fabricated_reference(self):
  with self.assertRaises(ValueError):m.cited_answer('{"answer":"Test","citations":[3]}',2)
 def test_no_citation(self):
  with self.assertRaises(ValueError):m.cited_answer('{"answer":"Test","citations":[]}',2)

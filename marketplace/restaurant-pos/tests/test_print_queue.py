import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'edge'))
from print_queue import PrintQueue
class TestQueue(unittest.TestCase):
    def test_no_double_claim(self):
        with tempfile.TemporaryDirectory() as d:
            q=PrintQueue(d+'/q.db');q.enqueue('a','bar','ticket');q.enqueue('a','bar','ticket');self.assertTrue(q.claim('a'));self.assertFalse(q.claim('a'));self.assertTrue(q.acknowledge('a'))
            with self.assertRaises(ValueError):q.enqueue('a','bar','different')

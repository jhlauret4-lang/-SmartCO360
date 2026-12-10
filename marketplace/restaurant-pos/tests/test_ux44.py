import unittest,tempfile,concurrent.futures
from edge.escpos import encode_ticket
from edge.print_queue import PrintQueue
class UX44(unittest.TestCase):
    def test_control_injection(self):
        with self.assertRaises(ValueError): encode_ticket(['bad\x1b'])
    def test_print_claim_race(self):
        with tempfile.TemporaryDirectory() as d:
            q=PrintQueue(d+'/q.db');q.enqueue('1','bar','test')
            with concurrent.futures.ThreadPoolExecutor(8) as ex: results=list(ex.map(lambda _:q.claim('1'),range(20)))
            self.assertEqual(sum(results),1)
    def test_encoding(self): self.assertEqual(encode_ticket(['OK']),b'\x1b@OK\n\n\n')

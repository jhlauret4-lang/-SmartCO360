import unittest,tempfile
from pathlib import Path
from edge.outbox import Outbox
class TestOutbox(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'queue.db'; q=Outbox(p);q.enqueue('a',{'x':1});q.enqueue('a',{'x':1});self.assertEqual(len(Outbox(p).pending()),1)
            with self.assertRaises(ValueError): q.enqueue('a',{'x':2})
            q.acknowledge('a');self.assertEqual(Outbox(p).pending(),[])

import tempfile,unittest
from edge.outbox import Outbox
from edge.replay_go import replay_technical
class ReplayGO(unittest.TestCase):
    def test_committed_ack_only(self):
        with tempfile.TemporaryDirectory() as d:
            q=Outbox(d+'/q.db');q.enqueue('a',{'type':'device.health'});q.enqueue('b',{'type':'payment.confirmed'})
            self.assertEqual(replay_technical(q,lambda k,v:{'id':'wrong','committed':True}),{'acknowledged':0,'pending':1,'blocked':1})
            self.assertEqual(replay_technical(q,lambda k,v:{'id':k,'committed':True}),{'acknowledged':1,'pending':0,'blocked':1})
            self.assertEqual(len(Outbox(d+'/q.db').pending()),1)
    def test_outage_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            q=Outbox(d+'/q.db');q.enqueue('a',{'type':'edge.diagnostic'})
            def fail(*args):raise TimeoutError()
            self.assertEqual(replay_technical(q,fail)['pending'],1)
            self.assertEqual(replay_technical(Outbox(d+'/q.db'),lambda k,v:{'id':k,'committed':True})['acknowledged'],1)

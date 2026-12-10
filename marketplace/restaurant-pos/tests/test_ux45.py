import socket,threading,tempfile,unittest
from edge.print_queue import PrintQueue
from edge.transport45 import PrinterTransport

class UX45(unittest.TestCase):
    def test_tcp_once_no_false_ack(self):
        with tempfile.TemporaryDirectory() as d, socket.socket() as server:
            server.bind(('127.0.0.1',0));server.listen(1);server.settimeout(3);received=[]
            def recv():
                with server.accept()[0] as c:
                    c.settimeout(3)
                    while True:
                        chunk=c.recv(4096)
                        if not chunk:break
                        received.append(chunk)
            th=threading.Thread(target=recv);th.start()
            q=PrintQueue(d+'/q.db');t=PrinterTransport(q,{'bar':server.getsockname()})
            self.assertEqual(t.send('one','bar',['Test']), 'uncertain')
            self.assertEqual(t.send('one','bar',['Test']), 'already_claimed')
            th.join(4);self.assertFalse(th.is_alive());self.assertEqual(b''.join(received),b'\x1b@Test\n\n\n')
    def test_unknown_station(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): PrinterTransport(PrintQueue(d+'/q.db'),{}).send('one','unknown',['test'])
    def test_conflicting_replay(self):
        with tempfile.TemporaryDirectory() as d:
            q=PrintQueue(d+'/q.db');q.enqueue('a','bar',['x'])
            with self.assertRaises(ValueError):q.enqueue('a','bar',['y'])

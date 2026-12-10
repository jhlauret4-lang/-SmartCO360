"""Qualification TCP ESC/POS; configured addresses only, no automatic retry after claim."""
import socket
from .escpos import encode_ticket

class PrinterTransport:
    def __init__(self, queue, endpoints, timeout=3):
        self.queue=queue; self.endpoints=dict(endpoints); self.timeout=timeout
    def send(self,key,station,lines):
        if station not in self.endpoints: raise ValueError('Station not configured')
        if not isinstance(lines,list): raise ValueError('Invalid lines')
        payload=encode_ticket(lines)
        self.queue.enqueue(key,station,lines)
        if not self.queue.claim(key): return 'already_claimed'
        # A TCP success is not a physical print acknowledgement.
        try:
            with socket.create_connection(self.endpoints[station],timeout=self.timeout) as sock:
                sock.settimeout(self.timeout); sock.sendall(payload)
        except OSError:
            return 'uncertain'
        return 'uncertain'

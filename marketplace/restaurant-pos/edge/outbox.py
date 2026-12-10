"""Durable local queue; transport deliberately not enabled until server contract validated."""
from contextlib import closing
import sqlite3,json
class Outbox:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS outbox (id TEXT PRIMARY KEY, body TEXT NOT NULL, ack INTEGER DEFAULT 0)')
    def enqueue(self,key,payload):
        body=json.dumps(payload,sort_keys=True,separators=(',',':'))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT OR IGNORE INTO outbox(id,body) VALUES (?,?)',(key,body))
            if db.execute('SELECT body FROM outbox WHERE id=?',(key,)).fetchone()[0]!=body: raise ValueError('Idempotency conflict')
    def pending(self):
        with closing(sqlite3.connect(self.path)) as db, db: return db.execute('SELECT id,body FROM outbox WHERE ack=0 ORDER BY rowid').fetchall()
    def acknowledge(self,key):
        with closing(sqlite3.connect(self.path)) as db, db: db.execute('UPDATE outbox SET ack=1 WHERE id=?',(key,))

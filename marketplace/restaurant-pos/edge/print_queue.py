"""Durable print intent spool. No raw device access; ambiguous delivery is never retried automatically."""
from contextlib import closing
import sqlite3, json
class PrintQueue:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS print_jobs (id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL DEFAULT \'pending\')')
    def enqueue(self,key,station,document):
        body=json.dumps({'station':station,'document':document},sort_keys=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT OR IGNORE INTO print_jobs(id,payload) VALUES (?,?)',(key,body))
            if db.execute('SELECT payload FROM print_jobs WHERE id=?',(key,)).fetchone()[0]!=body: raise ValueError('Conflict')
    def claim(self,key):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("UPDATE print_jobs SET state='uncertain' WHERE id=? AND state='pending'",(key,)).rowcount==1
    def acknowledge(self,key):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("UPDATE print_jobs SET state='confirmed' WHERE id=? AND state='uncertain'",(key,)).rowcount==1

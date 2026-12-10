"""Local prototype: append-only import of demo audit exports; no Odoo writes."""
import argparse, hashlib, json, sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
DB=Path(__file__).with_name('edge.sqlite3')
def ingest(events):
    with sqlite3.connect(DB) as db:
        db.execute('CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, body TEXT NOT NULL)')
        for event in events:
            body=json.dumps(event,ensure_ascii=False,separators=(',',':'))
            existing=db.execute('SELECT body FROM events WHERE id=?',(event['id'],)).fetchone()
            if existing and existing[0]!=body: raise ValueError('Conflicting event ID')
            db.execute('INSERT OR IGNORE INTO events VALUES (?,?)',(event['id'],body))
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path=='/health' else 404)
        self.send_header('Content-Type','application/json');self.send_header('Access-Control-Allow-Origin','*');self.end_headers();self.wfile.write(b'{"demo":true}')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--import-file');a=p.parse_args()
    if a.import_file: ingest(json.loads(Path(a.import_file).read_text()));print('Imported demo events')
    else: HTTPServer(('127.0.0.1',8787),Handler).serve_forever()

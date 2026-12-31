"""Loopback HTTP ingestion service for calibrated hand-motion clips."""
import argparse
import hmac
import json
import secrets
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from dataset import DEFAULT_DB, SCHEMA_VERSION, connect
from storage import folders, store_clip

MAX_BODY = 4 * 1024 * 1024
DEFAULT_PORT = 8765

def token_path(db_path):
    return Path(db_path).resolve().parent / "hub.token"

def ensure_token(db_path):
    path = token_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="ascii") as f:
            f.write(secrets.token_urlsafe(32))
    except FileExistsError:
        pass
    token = path.read_text(encoding="ascii").strip()
    if len(token) < 32:
        raise ValueError("Invalid hub.token; stop the hub and replace the token file")
    return token

class HubServer(HTTPServer):
    def __init__(self, db_path, token, port=DEFAULT_PORT):
        self.db_path = Path(db_path).resolve()
        self.token = token
        folders(self.db_path)
        with closing(connect(self.db_path)): pass
        super().__init__(("127.0.0.1", port), Handler)

class Handler(BaseHTTPRequestHandler):
    server_version = "PianoDataHub/1"
    def setup(self):
        super().setup()
        self.connection.settimeout(10)
    def reply(self, status, payload):
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
    def authorized(self):
        value = self.headers.get("Authorization", "")
        if not hmac.compare_digest(value.encode("utf-8"), ("Bearer "+self.server.token).encode("utf-8")):
            self.reply(401, {"error":"Authorization required"})
            return False
        return True
    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"status":"online","schema_version":SCHEMA_VERSION})
        if not self.authorized(): return
        try:
            with closing(connect(self.server.db_path)) as db:
                if self.path == "/v1/classes":
                    return self.reply(200, {"classes":[dict(r) for r in db.execute("SELECT * FROM classes ORDER BY id")]})
                if self.path == "/v1/stats":
                    rows=db.execute("""SELECT COUNT(*) AS clips,
                        COALESCE(SUM(class_id IS NULL),0) AS unlabeled,
                        COALESCE(SUM(source='synthetic'),0) AS synthetic,
                        COALESCE(SUM(source='realsense'),0) AS realsense
                        FROM clips""").fetchone()
                    return self.reply(200, dict(rows))
        except sqlite3.Error:
            return self.reply(503, {"error":"Database unavailable; retry"})
        self.reply(404, {"error":"Not found"})
    def do_POST(self):
        if self.path != "/v1/clips":
            return self.reply(404, {"error":"Not found"})
        if not self.authorized(): return
        if self.headers.get("Transfer-Encoding"):
            return self.reply(400, {"error":"Send a fixed Content-Length"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error":"Expected application/json"})
        try: length=int(self.headers.get("Content-Length",""))
        except ValueError: return self.reply(411, {"error":"Content-Length required"})
        if not 0<length<=MAX_BODY:
            return self.reply(413, {"error":"Invalid or excessive body size"})
        try:
            body=self.rfile.read(length)
            if len(body)!=length:
                return self.reply(400, {"error":"Incomplete request body"})
            clip=json.loads(body.decode("utf-8"))
            # Direct persistent transaction. No raw video or automatic labels.
            with closing(connect(self.server.db_path)) as db:
                sid,new=store_clip(db,clip)
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError) as e:
            return self.reply(422, {"error":str(e)})
        except sqlite3.Error:
            return self.reply(503, {"error":"Database unavailable; retry the same clip"})
        except (OSError,TimeoutError):
            return self.reply(408, {"error":"Request interrupted; retry the same clip"})
        self.reply(201 if new else 200, {"clip_id":sid,"created":new,"stored":True})
    def log_message(self, fmt, *args):
        # Avoid logging participant IDs or request bodies.
        super().log_message(fmt,*args)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=DEFAULT_DB)
    p.add_argument("--port",type=int,default=DEFAULT_PORT)
    a=p.parse_args()
    token=ensure_token(a.db)
    with HubServer(a.db,token,a.port) as server:
        print(f"Data Hub: http://127.0.0.1:{server.server_port}",flush=True)
        print(f"Database: {server.db_path}",flush=True)
        print(f"Local credential: {token_path(a.db)} (keep private)",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=="__main__":main()

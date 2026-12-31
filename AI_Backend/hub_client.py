"""Sensor-side client. A future RealSense adapter calls send_clip after calibration."""
import argparse
import json
from pathlib import Path
from urllib.request import Request,urlopen,ProxyHandler,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from data_hub import token_path, DEFAULT_PORT
from dataset import DEFAULT_DB, validate

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class HubClient:
    def __init__(self,db_path=DEFAULT_DB,port=DEFAULT_PORT):
        self.base=f"http://127.0.0.1:{int(port)}"
        self.db_path=Path(db_path)
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
    def request(self,path,body=None,auth=True):
        headers={"Accept":"application/json"}
        if auth:
            headers["Authorization"]="Bearer "+token_path(self.db_path).read_text(encoding="ascii").strip()
        if body is not None:
            headers["Content-Type"]="application/json"
            body=json.dumps(body,allow_nan=False,separators=(",",":")).encode("utf-8")
        req=Request(self.base+path,data=body,headers=headers)
        with self.opener.open(req,timeout=15) as r:
            return json.loads(r.read())
    def send_clip(self,clip):
        validate(clip)
        return self.request("/v1/clips",clip)
    def stats(self):return self.request("/v1/stats")
    def classes(self):return self.request("/v1/classes")
    def health(self):return self.request("/health",auth=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=DEFAULT_DB)
    p.add_argument("--port",type=int,default=DEFAULT_PORT)
    s=p.add_subparsers(dest="cmd",required=True)
    sub=s.add_parser("send");sub.add_argument("file",type=Path)
    for cmd in ("health","stats","classes"):s.add_parser(cmd)
    a=p.parse_args()
    client=HubClient(a.db,a.port)
    try:
        result=client.send_clip(json.loads(a.file.read_text(encoding="utf-8"))) if a.cmd=="send" else getattr(client,a.cmd)()
        print(json.dumps(result,indent=2))
    except HTTPError as e:
        p.exit(1,f"Hub error {e.code}: {e.read().decode('utf-8',errors='replace')}\n")
    except (URLError,OSError,ValueError) as e:
        p.exit(1,f"Cannot complete hub request: {e}\n")

if __name__=="__main__":main()

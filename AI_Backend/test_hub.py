import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen,Request
from data_hub import HubServer,ensure_token
from hub_client import HubClient
from test_dataset import example

class HubTests(unittest.TestCase):
    def test_persistent_upload_and_auth(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"piano.sqlite3"
            token=ensure_token(db)
            with HubServer(db,token,0) as server:
                worker=threading.Thread(target=server.serve_forever,daemon=True)
                worker.start()
                try:
                    c=HubClient(db,server.server_port)
                    self.assertEqual(c.health()["status"],"online")
                    with self.assertRaises(HTTPError) as err:
                        urlopen(c.base+"/v1/stats",timeout=3)
                    self.assertEqual(err.exception.code,401)
                    first=c.send_clip(example());second=c.send_clip(example())
                    self.assertTrue(first["created"]);self.assertFalse(second["created"])
                    self.assertEqual(first["clip_id"],second["clip_id"])
                    self.assertEqual(c.stats()["clips"],1)
                    self.assertEqual(c.stats()["unlabeled"],1)
                    with self.assertRaises(HTTPError) as err:
                        c.request("/v1/clips",{})
                    self.assertEqual(err.exception.code,422)
                finally:
                    server.shutdown();worker.join()
            with HubServer(db,token,0) as server:
                worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                try:self.assertEqual(HubClient(db,server.server_port).stats()["clips"],1)
                finally:server.shutdown();worker.join()

if __name__=="__main__":unittest.main()

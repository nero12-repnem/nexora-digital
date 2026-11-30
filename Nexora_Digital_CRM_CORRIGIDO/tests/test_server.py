import unittest,tempfile,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
class DBTests(unittest.TestCase):
 def test_init(self):
  with tempfile.TemporaryDirectory() as d:
   original=server.DB
   try:
    server.DB=Path(d)/'nexora.db';server.init()
    with server.connect() as c:
     self.assertEqual(c.execute("SELECT count(*) FROM leads").fetchone()[0],0)
   finally:server.DB=original

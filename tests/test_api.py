import json, os, subprocess, time, unittest, urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8099'

class PortalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env=os.environ.copy();env['PORT']='8099'
        cls.proc=subprocess.Popen(['python','server.py'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(30):
            try:
                urllib.request.urlopen(BASE+'/api/health',timeout=.5);return
            except Exception:time.sleep(.2)
        raise RuntimeError('server failed to start')
    @classmethod
    def tearDownClass(cls): cls.proc.terminate(); cls.proc.wait(timeout=5)
    def request(self,path,payload=None):
        data=json.dumps(payload).encode() if payload is not None else None
        req=urllib.request.Request(BASE+path,data=data,headers={'Content-Type':'application/json'},method='POST' if data else 'GET')
        with urllib.request.urlopen(req) as r:return r.status,json.loads(r.read())
    def test_health(self):
        status,data=self.request('/api/health');self.assertEqual(status,200);self.assertEqual(data['status'],'ok')
    def test_submit_and_track(self):
        status,data=self.request('/api/grievances',{'student_name':'Test Student','student_email':'test.student@gbu.ac.in','enrollment_no':'99TEST001','department':'School of ICT','category':'IT Services','priority':'Medium','subject':'Automated test ticket','description':'Created by the automated API test.'})
        self.assertEqual(status,201);ticket=data['ticket_id']
        status,data=self.request(f'/api/grievances/{ticket}?email=test.student%40gbu.ac.in');self.assertEqual(status,200);self.assertEqual(data['ticket']['ticket_id'],ticket)

if __name__=='__main__': unittest.main()

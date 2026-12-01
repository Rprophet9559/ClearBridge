"""Executable acceptance and security checks. No paid API or desktop input."""
import http.client
import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
import uuid
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from clearbridge.actions import validate
from clearbridge.interpreter import Interpreter, deadline_call
from clearbridge.service import Service
from clearbridge.storage import Store
from main import make_handler

class FakeDesktop:
    def __init__(self): self.calls=[]; self.target=(1,2,20,20,640,360); self.fail=False
    def snapshot(self): return self.target
    def execute(self,action,target,event):
        if self.fail: raise ValueError('Focus changed')
        self.calls.append(action)
    def close(self): pass
    def open(self): return 'Opened'

class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        (Path(__file__).resolve().parents[1]/'build').mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'build')
        self.store=Store(Path(self.temp.name)/'voicesafe.db')
        self.desktop=FakeDesktop()
        self.service=Service(Interpreter(demo=True),self.store,self.desktop,countdown=0.01)
    def tearDown(self): self.service.close(); self.temp.cleanup()
    def submit(self,text='Please type Hello world'):
        rid=str(uuid.uuid4()); self.service.submit(rid,text); return rid
    def live(self): self.service.settings({'practice':False,'voice':False,'volume':0.7})
    def wait_terminal(self,rid):
        end=time.monotonic()+1
        while self.service.state(rid)['status'] in {'queued','executing'} and time.monotonic()<end: time.sleep(.005)
        return self.service.state(rid)['status']
    def test_US1_nonempty_preview(self):
        rid=self.submit(); self.assertEqual(self.service.state(rid)['status'],'pending')
        self.assertIn('Hello world',self.service.state(rid)['description'])
    def test_US1_blank_rejected(self):
        for text in ('','   ','\n\t'):
            with self.subTest(text=text),self.assertRaises(ValueError): self.submit(text)
    def test_input_length_limited(self):
        with self.assertRaises(ValueError): self.submit('x'*2001)
    def test_practice_never_executes(self):
        rid=self.submit(); self.service.approve(rid,'Please type Hello world')
        self.assertEqual(self.service.state(rid)['status'],'practice-approved');self.assertEqual(self.desktop.calls,[])
    def test_no_execution_before_approval(self):
        self.live();self.submit();self.assertEqual(self.desktop.calls,[])
    def test_live_executes_once(self):
        self.live();rid=self.submit();self.service.approve(rid,'Please type Hello world')
        self.assertEqual(self.wait_terminal(rid),'executed')
        with self.assertRaises(ValueError): self.service.approve(rid,'Please type Hello world')
        self.assertEqual(len(self.desktop.calls),1)
    def test_edit_invalidates_approval_on_backend(self):
        rid=self.submit()
        with self.assertRaises(ValueError): self.service.approve(rid,'Please type Changed')
        self.assertEqual(self.service.state(rid)['status'],'cancelled')
    def test_cancel_prevents_approval(self):
        rid=self.submit();self.service.cancel(rid)
        with self.assertRaises(ValueError): self.service.approve(rid,'Please type Hello world')
    def test_cancel_before_submission_prevents_late_request(self):
        rid=str(uuid.uuid4());self.service.cancel(rid)
        with self.assertRaises(ValueError): self.service.submit(rid,'Please type Hello world')
    def test_cancel_during_interpretation(self):
        started,release=threading.Event(),threading.Event();errors=[]
        def delayed(text): started.set();release.wait(1);return {'type':'wait','parameters':{'seconds':0}}
        self.service.interpreter.interpret=delayed;rid=str(uuid.uuid4())
        def submit():
            try:self.service.submit(rid,'Wait 0 seconds')
            except ValueError as e:errors.append(e)
        worker=threading.Thread(target=submit);worker.start();started.wait(1);self.service.cancel(rid);release.set();worker.join(1)
        self.assertEqual(self.service.state(rid)['status'],'cancelled');self.assertTrue(errors)
    def test_cancel_during_countdown(self):
        self.live();self.service.countdown=.2;rid=self.submit();self.service.approve(rid,'Please type Hello world');self.service.cancel(rid)
        self.assertEqual(self.wait_terminal(rid),'cancelled');self.assertEqual(self.desktop.calls,[])
    def test_expired_action_cannot_run(self):
        rid=self.submit();self.service.requests[rid].created-=121
        with self.assertRaises(ValueError):self.service.approve(rid,'Please type Hello world')
        self.assertEqual(self.service.state(rid)['status'],'expired')
    def test_changed_target_cannot_run(self):
        self.live();rid=self.submit();self.desktop.target=(1,2,21,20,640,360)
        with self.assertRaises(ValueError):self.service.approve(rid,'Please type Hello world')
        self.assertEqual(self.desktop.calls,[])
    def test_execution_failure_reported(self):
        self.live();rid=self.submit();self.desktop.fail=True;self.service.approve(rid,'Please type Hello world')
        self.assertEqual(self.wait_terminal(rid),'failed');self.assertEqual(self.desktop.calls,[])
    def test_superseded_request_cannot_run(self):
        first=self.submit();self.submit('Wait 0 seconds')
        with self.assertRaises(ValueError):self.service.approve(first,'Please type Hello world')
    def test_duplicate_request_id_rejected(self):
        rid=self.submit()
        with self.assertRaises(ValueError):self.service.submit(rid,'Wait 0 seconds')
    def test_history_omits_input_and_action_parameters(self):
        rid=self.submit('Please type confidential-test-string');self.service.approve(rid,'Please type confidential-test-string')
        self.assertNotIn('confidential-test-string',json.dumps(self.store.history()))
        self.assertNotIn(b'confidential-test-string',Path(self.store.path).read_bytes())
    def test_restart_discards_pending_and_starts_practice(self):
        self.live();rid=self.submit();other=Service(Interpreter(True),self.store,FakeDesktop())
        self.assertTrue(other.practice)
        with self.assertRaises(ValueError):other.approve(rid,'Please type Hello world')
    def test_settings_persist_without_credentials(self):
        self.service.settings({'practice':True,'voice':True,'volume':.4})
        self.assertEqual(self.store.preferences(),{'voice':'true','volume':'0.4'})
    def test_settings_change_invalidates_pending(self):
        rid=self.submit();self.service.settings({'practice':True,'voice':False,'volume':.5})
        self.assertEqual(self.service.state(rid)['status'],'cancelled')
    def test_model_output_revalidated(self):
        self.service.interpreter.interpret=lambda text:{'type':'shell','parameters':{'command':'anything'}}
        with self.assertRaises(ValueError):self.submit()
        self.assertEqual(self.desktop.calls,[])
    def test_timeout_discards_interpretation(self):
        self.service.interpreter.interpret=lambda text:deadline_call(lambda:time.sleep(.05),.001)
        with self.assertRaises(TimeoutError):self.submit()
        self.assertEqual(self.store.history()[0]['outcome'],'rejected')
    def test_parameters_and_boundary_values(self):
        valid=[{'type':'wait','parameters':{'seconds':0}},{'type':'wait','parameters':{'seconds':10}},
               {'type':'click','parameters':{'x':0,'y':0}},{'type':'click','parameters':{'x':639,'y':359}},
               {'type':'type_text','parameters':{'text':'a'*200}},{'type':'press_key','parameters':{'key':'tab'}}]
        for value in valid:
            with self.subTest(value=value):self.assertIsNotNone(validate(value))
    def test_invalid_parameters(self):
        invalid=[None,[],{}, {'type':'wait','parameters':{'seconds':True}}, {'type':'wait','parameters':{'seconds':float('nan')}},
          {'type':'wait','parameters':{'seconds':11}},{'type':'wait','parameters':{'seconds':-1}},
          {'type':'click','parameters':{'x':640,'y':1}},{'type':'click','parameters':{'x':1,'y':360}},
          {'type':'click','parameters':{'x':1.0,'y':1}},{'type':'press_key','parameters':{'key':'delete'}},
          {'type':'type_text','parameters':{'text':'x'*201}},{'type':'type_text','parameters':{'text':'a\nb'}},
          {'type':'type_text','parameters':{'text':''}},{'type':'wait','parameters':{'seconds':1,'extra':2}},
          {'type':'wait','parameters':{'seconds':1},'extra':2}]
        for value in invalid:
            with self.subTest(value=value),self.assertRaises(ValueError):validate(value)
    def test_openai_request_contract(self):
        proposal={'decision':'action','type':'wait','text':None,'key':None,'x':None,'y':None,'seconds':2}
        result={'output':[{'content':[{'type':'output_text','text':json.dumps(proposal)}]}]}
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*a):self.close()
        with patch.dict('os.environ',{'OPENAI_API_KEY':'test-only-not-a-real-key'}):interpreter=Interpreter()
        with patch('urllib.request.urlopen',return_value=Response(json.dumps(result).encode())) as request:
            self.assertEqual(interpreter.interpret('Wait two seconds')['type'],'wait')
            payload=json.loads(request.call_args.args[0].data)
            self.assertFalse(payload['store']);self.assertTrue(payload['text']['format']['strict'])
    def test_openai_rejects_conflicting_fields(self):
        proposal={'decision':'action','type':'wait','text':'unexpected','key':None,'x':None,'y':None,'seconds':2}
        payload={'output':[{'content':[{'type':'output_text','text':json.dumps(proposal)}]}]}
        with patch.dict('os.environ',{'OPENAI_API_KEY':'test-only'}):interpreter=Interpreter()
        with patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(payload).encode())):
            with self.assertRaises(ValueError):interpreter.interpret('wait')

class HttpTests(unittest.TestCase):
    def setUp(self):
        AcceptanceTests.setUp(self);self.server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.service,'test-token','http://127.0.0.1:1'))
        self.port=self.server.server_address[1];self.origin=f'http://127.0.0.1:{self.port}'
        self.server.RequestHandlerClass=make_handler(self.service,'test-token',self.origin)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();AcceptanceTests.tearDown(self)
    def request(self,path='/api/state',method='GET',body=None,headers=None):
        conn=http.client.HTTPConnection('127.0.0.1',self.port)
        h={'X-ClearBridge-Token':'test-token','Origin':self.origin,'Content-Type':'application/json'}
        if headers:h.update(headers)
        conn.request(method,path,None if body is None else json.dumps(body),h);response=conn.getresponse();data=response.read();conn.close();return response.status,data
    def test_missing_session_token_rejected(self):self.assertEqual(self.request(headers={'X-ClearBridge-Token':''})[0],403)
    def test_wrong_origin_rejected(self):self.assertEqual(self.request(method='POST',body={},headers={'Origin':'https://unapproved.example'})[0],403)
    def test_wrong_host_rejected(self):self.assertEqual(self.request(headers={'Host':'unapproved.example'})[0],403)
    def test_missing_origin_on_mutation_rejected(self):self.assertEqual(self.request('/api/cancel','POST',{},headers={'Origin':''})[0],403)
    def test_cross_site_navigation_rejected(self):self.assertEqual(self.request('/',headers={'Sec-Fetch-Site':'cross-site'})[0],403)
    def test_http_submission_approval_and_history(self):
        rid=str(uuid.uuid4());body={'id':rid,'text':'Please type Hello'}
        self.assertEqual(self.request('/api/submit','POST',body)[0],200)
        status,data=self.request('/api/approve','POST',body);self.assertEqual(status,200);self.assertEqual(json.loads(data)['status'],'practice-approved')
        status,data=self.request();self.assertEqual(status,200);self.assertEqual(json.loads(data)['history'][0]['outcome'],'practice-approved')
    def test_page_and_assets_served(self):
        for path in ('/','/app.js','/style.css'):
            with self.subTest(path=path):self.assertEqual(self.request(path)[0],200)
    def test_unknown_route_is_404(self):self.assertEqual(self.request('/api/missing')[0],404)

if __name__=='__main__':
    (Path(__file__).resolve().parents[1]/'build').mkdir(exist_ok=True)
    unittest.main(verbosity=2)

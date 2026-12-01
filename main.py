"""Run ClearBridge on loopback only. See README.md for setup."""
import argparse
import io
import json
from pathlib import Path
import secrets
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from clearbridge.desktop import DesktopTarget, practice_window
from clearbridge.interpreter import Interpreter, deadline_call
from clearbridge.service import Service
from clearbridge.storage import Store

ROOT=Path(__file__).resolve().parent
FEEDBACK={'ready':'Your action is ready. Please review the details on screen.',
          'practice':'Practice complete. No computer action was performed.',
          'executed':'Your approved action is complete.',
          'cancelled':'The request was cancelled.',
          'failed':'The action stopped. Please check the message on screen.',
          'transcribed':'Please review and edit the words on screen.'}

def make_handler(service, token, origin):
    expected_host=urllib.parse.urlsplit(origin).netloc
    voice_slots=threading.BoundedSemaphore(2)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,status,data,content_type='application/json'):
            if not isinstance(data,bytes): data=json.dumps(data).encode()
            self.send_response(status)
            for key,value in {'Content-Type':content_type,'Content-Length':str(len(data)),
                    'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
                    'X-Frame-Options':'DENY','Cross-Origin-Resource-Policy':'same-origin',
                    'Referrer-Policy':'no-referrer',
                    'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; media-src 'self' blob:; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"}.items():
                self.send_header(key,value)
            self.end_headers()
            try: self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError): pass
        def authorized(self,api=False,post=False):
            if self.headers.get('Host') != expected_host:
                self.send(403,{'error':'Unapproved host.'}); return False
            incoming=self.headers.get('Origin')
            if (post and incoming != origin) or (incoming and incoming != origin) or self.headers.get('Sec-Fetch-Site')=='cross-site':
                self.send(403,{'error':'Unapproved browser origin.'}); return False
            if api and not secrets.compare_digest(self.headers.get('X-ClearBridge-Token',''),token):
                self.send(403,{'error':'Session expired. Reload the page.'}); return False
            return True
        def do_GET(self):
            path=urllib.parse.urlsplit(self.path).path
            if not self.authorized(api=path.startswith('/api/')): return
            if path in {'/','/app.js','/style.css'}:
                name={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[path]
                data=(ROOT/'web'/name).read_bytes()
                if path=='/': data=data.replace(b'__SESSION_TOKEN__',token.encode())
                self.send(200,data,{'/':'text/html; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/style.css':'text/css; charset=utf-8'}[path]); return
            if path=='/api/state':
                prefs=service.store.preferences()
                self.send(200,{'practice':service.practice,'voice':prefs.get('voice','false')=='true',
                    'volume':float(prefs.get('volume','0.7')),'demo':service.interpreter.demo,
                    'configured':bool(service.interpreter.key) or service.interpreter.demo,
                    'history':service.store.history()}); return
            if path=='/api/request':
                try:
                    request_id=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('id',[''])[0]
                    self.send(200,service.state(request_id))
                except ValueError as e: self.send(400,{'error':str(e)})
                return
            self.send(404,{'error':'Not found.'})
        def do_POST(self):
            if not self.authorized(api=True,post=True): return
            try:
                if self.headers.get_content_type() != 'application/json': raise ValueError('JSON required.')
                length=int(self.headers.get('Content-Length','0'))
                if length<=0 or length>16000: raise ValueError('Invalid request size.')
                self.connection.settimeout(5)
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict): raise ValueError('JSON object required.')
                path=urllib.parse.urlsplit(self.path).path
                if path=='/api/submit': result=service.submit(data.get('id'),data.get('text'))
                elif path=='/api/approve': result=service.approve(data.get('id'),data.get('text'))
                elif path=='/api/cancel': result=service.cancel(data.get('id'))
                elif path=='/api/settings': result=service.settings(data)
                elif path=='/api/target': result={'message':service.desktop.open()}
                elif path=='/api/feedback':
                    if service.store.preferences().get('voice')!='true': raise ValueError('Spoken feedback is disabled.')
                    message=FEEDBACK.get(data.get('event'))
                    if not message: raise ValueError('Unknown feedback event.')
                    if not voice_slots.acquire(blocking=False): raise ValueError('Voice feedback is busy.')
                    def audio():
                        try:
                            from gtts import gTTS
                            output=io.BytesIO(); gTTS(message,lang='en',timeout=15).write_to_fp(output)
                            return output.getvalue()
                        finally: voice_slots.release()
                    self.send(200,deadline_call(audio,30),'audio/mpeg'); return
                else:
                    self.send(404,{'error':'Not found.'}); return
                self.send(200,result)
            except (ValueError,TimeoutError) as error: self.send(400,{'error':str(error)})
            except Exception: self.send(500,{'error':'The request could not be completed. Please retry.'})
    return Handler

def main():
    parser=argparse.ArgumentParser(description='ClearBridge local browser assistant')
    parser.add_argument('--demo',action='store_true',help='Use limited offline examples instead of the LLM')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--practice-window',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.practice_window: practice_window(args.practice_window); return
    if not 1024<=args.port<=65535: parser.error('Choose a port from 1024 to 65535.')
    service=Service(Interpreter(args.demo),Store(ROOT/'voicesafe.db'),DesktopTarget())
    origin=f'http://127.0.0.1:{args.port}'
    server=ThreadingHTTPServer(('127.0.0.1',args.port),make_handler(service,secrets.token_urlsafe(32),origin))
    server.daemon_threads=True
    print(f'ClearBridge: {origin}\nMode: {"offline demo" if args.demo else "OpenAI interpretation"}\nPress Ctrl+C to stop.')
    if not args.no_browser: webbrowser.open(origin)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: service.close(); server.server_close()

if __name__=='__main__': main()

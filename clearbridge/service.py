"""Server-owned state machine; terminal requests cannot execute again."""
from dataclasses import dataclass, field
import hashlib
import threading
import time
import uuid
from .actions import validate

@dataclass
class RequestState:
    request_id: str
    digest: str
    status: str = 'interpreting'
    action: object = None
    target: object = None
    created: float = field(default_factory=time.monotonic)
    cancelled: threading.Event = field(default_factory=threading.Event)

class Service:
    def __init__(self, interpreter, store, desktop, ttl=120, countdown=5):
        self.interpreter, self.store, self.desktop = interpreter, store, desktop
        self.lock = threading.RLock()
        self.requests = {}
        self.practice = True  # Always starts safe, even if last run was live.
        self.ttl, self.countdown = ttl, countdown

    def _finish(self, state, outcome):
        state.status = outcome
        self.store.record(state.request_id, state.action.kind if state.action else 'none', outcome)
        state.action = None; state.digest = ''; state.target = None

    def _expire(self, state):
        if state.status in {'pending','interpreting'} and time.monotonic()-state.created > self.ttl:
            state.cancelled.set(); self._finish(state,'expired')

    def submit(self, request_id, text):
        try:
            if str(uuid.UUID(request_id)) != request_id: raise ValueError()
        except Exception: raise ValueError('A valid unique request identifier is required.') from None
        if not isinstance(text,str) or not text.strip(): raise ValueError('Please speak or type a request first.')
        text = text.strip()
        if len(text)>2000: raise ValueError('Please keep requests under 2,000 characters.')
        with self.lock:
            if request_id in self.requests: raise ValueError('This request identifier has already been used.')
            if len(self.requests)>=1000: raise ValueError('Session limit reached. Restart ClearBridge.')
            for old in self.requests.values():
                self._expire(old)
                if old.status in {'queued','executing'}: raise ValueError('Wait for or cancel the current action first.')
                if old.status in {'pending','interpreting'}:
                    old.cancelled.set(); self._finish(old,'cancelled')
            state = RequestState(request_id, hashlib.sha256(text.encode()).hexdigest())
            self.requests[request_id] = state
        try:
            action = validate(self.interpreter.interpret(text))
            with self.lock:
                self._expire(state)
                if state.status != 'interpreting': raise ValueError('This request is no longer active.')
                state.action = action
                state.target = None if self.practice else self.desktop.snapshot()
                state.status = 'pending'
                return self.view(state)
        except Exception:
            with self.lock:
                if state.status == 'interpreting': self._finish(state,'rejected')
            raise

    def view(self,state):
        return {'id':state.request_id,'status':state.status,
                'description':state.action.description() if state.action else '',
                'practice':self.practice, 'expires_in':max(0,int(self.ttl-(time.monotonic()-state.created)))}

    def state(self, request_id):
        with self.lock:
            if request_id not in self.requests: raise ValueError('Request not found. Review it again.')
            state=self.requests[request_id]; self._expire(state)
            return self.view(state)

    def cancel(self, request_id):
        with self.lock:
            state=self.requests.get(request_id)
            if state is None:
                # A cancellation may reach the server before its submission.
                try: valid=str(uuid.UUID(request_id))==request_id
                except Exception: valid=False
                if not valid or len(self.requests)>=1000: raise ValueError('Invalid cancellation identifier.')
                state=RequestState(request_id,''); self.requests[request_id]=state
            state.cancelled.set()
            if state.status in {'pending','interpreting','queued'}: self._finish(state,'cancelled')
            return self.view(state)

    def approve(self, request_id, text):
        with self.lock:
            state=self.requests.get(request_id)
            if not state: raise ValueError('Request not found. Review it again.')
            self._expire(state)
            if state.status != 'pending': raise ValueError('This request is not awaiting approval.')
            if not isinstance(text,str) or hashlib.sha256(text.strip().encode()).hexdigest() != state.digest:
                state.cancelled.set(); self._finish(state,'cancelled')
                raise ValueError('The request changed. Review it again before approving.')
            action=validate(state.action.wire())
            if self.practice:
                self._finish(state,'practice-approved'); return self.view(state)
            if self.desktop.snapshot() != state.target:
                self._finish(state,'target-changed'); raise ValueError('The practice window changed. Review again.')
            state.status='queued'
            threading.Thread(target=self._run,args=(state,action,state.target),daemon=True).start()
            return self.view(state)

    def _run(self,state,action,target):
        if state.cancelled.wait(self.countdown): return
        with self.lock:
            if state.status != 'queued' or state.cancelled.is_set(): return
            state.status='executing'
        outcome='executed'
        try: self.desktop.execute(action,target,state.cancelled)
        except Exception: outcome='cancelled' if state.cancelled.is_set() else 'failed'
        with self.lock:
            self._finish(state,outcome)

    def settings(self, values):
        with self.lock:
            if any(s.status in {'queued','executing'} for s in self.requests.values()):
                raise ValueError('Cancel or finish the running action before changing settings.')
            if type(values.get('practice')) is not bool or type(values.get('voice')) is not bool:
                raise ValueError('Invalid settings.')
            volume=values.get('volume')
            if type(volume) not in (float,int) or not 0<=volume<=1: raise ValueError('Volume must be between zero and one.')
            for state in self.requests.values():
                if state.status in {'pending','interpreting'}:
                    state.cancelled.set(); self._finish(state,'cancelled')
            self.practice=values['practice']
            self.store.save_preferences({'voice':str(values['voice']).lower(),'volume':str(volume)})
            return {'practice':self.practice,'voice':values['voice'],'volume':volume}

    def close(self):
        with self.lock:
            for state in self.requests.values(): state.cancelled.set()
        self.desktop.close()

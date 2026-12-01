"""Independent allowlist validation. Never trust model output directly."""
from dataclasses import dataclass
import math

KEYS = {'enter', 'escape', 'tab', 'up', 'down', 'left', 'right', 'space'}

@dataclass(frozen=True)
class Action:
    kind: str
    value: object

    def description(self):
        if self.kind == 'type_text': return f'Type {self.value!r} in the ClearBridge practice window.'
        if self.kind == 'press_key': return f'Press {self.value} in the ClearBridge practice window.'
        if self.kind == 'click': return f'Click at ({self.value[0]}, {self.value[1]}) inside the practice window.'
        return f'Wait {self.value:g} seconds.'

    def wire(self):
        params = {'type_text': {'text': self.value}, 'press_key': {'key': self.value},
                  'wait': {'seconds': self.value}}
        if self.kind == 'click': return {'type': self.kind, 'parameters': {'x': self.value[0], 'y': self.value[1]}}
        return {'type': self.kind, 'parameters': params[self.kind]}

def validate(raw, width=640, height=360):
    if not isinstance(raw, dict) or set(raw) != {'type', 'parameters'}:
        raise ValueError('The proposed action has an invalid format. Please rephrase your request.')
    kind, p = raw['type'], raw['parameters']
    if not isinstance(kind, str) or not isinstance(p, dict): raise ValueError('Invalid action format.')
    if kind == 'type_text' and set(p) == {'text'}:
        text = p['text']
        if isinstance(text, str) and 1 <= len(text) <= 200 and all(32 <= ord(c) <= 126 for c in text):
            return Action(kind, text)
    if kind == 'press_key' and set(p) == {'key'} and isinstance(p['key'], str) and p['key'] in KEYS:
        return Action(kind, p['key'])
    if kind == 'click' and set(p) == {'x', 'y'}:
        if type(p['x']) is int and type(p['y']) is int and 0 <= p['x'] < width and 0 <= p['y'] < height:
            return Action(kind, (p['x'], p['y']))
    if kind == 'wait' and set(p) == {'seconds'}:
        n = p['seconds']
        if type(n) in (int, float) and math.isfinite(n) and 0 <= n <= 10: return Action(kind, n)
    raise ValueError('Allowed actions are short text, navigation keys, an in-window click, or a wait of 0 to 10 seconds.')

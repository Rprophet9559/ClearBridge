"""Execution is confined to a dedicated process and rechecks focus before each input."""
import ctypes
from ctypes import wintypes
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

class DesktopTarget:
    def __init__(self):
        if os.name == 'nt': ctypes.windll.user32.SetProcessDPIAware()
        self.process = None
        self.title = 'ClearBridge Practice ' + uuid.uuid4().hex[:8]

    def open(self):
        if os.name != 'nt': raise ValueError('Live desktop execution requires Windows. Practice mode still works.')
        if self.process is None or self.process.poll() is not None:
            # The venv redirector can spawn another PID on Windows. The target uses
            # only the standard library, so launch the real base interpreter to
            # keep the process handle and verified window owner identical.
            interpreter = getattr(sys, '_base_executable', sys.executable)
            self.process = subprocess.Popen([interpreter, str(Path(__file__).resolve().parents[1] / 'main.py'), '--practice-window', self.title])
        return 'Practice window opened. Leave it visible and focus its text box before live approval.'

    def snapshot(self, require_focus=False):
        if os.name != 'nt' or self.process is None or self.process.poll() is not None:
            raise ValueError('Open the practice window before reviewing a live action.')
        u = ctypes.windll.user32
        u.FindWindowW.restype = wintypes.HWND
        u.GetForegroundWindow.restype = wintypes.HWND
        hwnd = u.FindWindowW(None, self.title)
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(wintypes.HWND(hwnd or 0), ctypes.byref(pid))
        if not hwnd or pid.value != self.process.pid or u.IsIconic(wintypes.HWND(hwnd)):
            raise ValueError('The practice window is unavailable or minimized. Review the request again.')
        if require_focus and u.GetForegroundWindow() != hwnd:
            raise ValueError('The practice window lost focus. No further input was sent.')
        rect, point = wintypes.RECT(), wintypes.POINT(0,0)
        if not u.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect)) or not u.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(point)):
            raise ValueError('Unable to verify the practice window.')
        if rect.right < 640 or rect.bottom < 360: raise ValueError('The practice window is too small.')
        return (hwnd, pid.value, point.x, point.y, rect.right, rect.bottom)

    def execute(self, action, expected, cancelled):
        import pyautogui as gui
        gui.FAILSAFE = True
        gui.PAUSE = 0.02
        def guard():
            if cancelled.is_set(): raise ValueError('Execution cancelled.')
            if self.snapshot(require_focus=True) != expected:
                raise ValueError('The target moved or changed. Review the request again.')
        guard()
        if action.kind == 'wait':
            end = time.monotonic() + action.value
            while time.monotonic() < end:
                guard(); cancelled.wait(min(0.05, max(0, end-time.monotonic())))
        elif action.kind == 'type_text':
            for character in action.value:
                guard(); gui.write(character)
        elif action.kind == 'press_key':
            guard(); gui.press(action.value)
        elif action.kind == 'click':
            x, y = expected[2] + action.value[0], expected[3] + action.value[1]
            u = ctypes.windll.user32
            u.WindowFromPoint.restype = wintypes.HWND
            u.GetAncestor.restype = wintypes.HWND
            hit = u.WindowFromPoint(wintypes.POINT(x,y))
            if u.GetAncestor(wintypes.HWND(hit or 0), 2) != expected[0]:
                raise ValueError('Another window covers that location. Review and try again.')
            guard(); gui.click(x,y)

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()

def practice_window(title):
    if os.name == 'nt': ctypes.windll.user32.SetProcessDPIAware()
    import tkinter as tk
    root = tk.Tk()
    root.title(title); root.geometry('640x360'); root.resizable(False,False)
    root.configure(bg='#edf4fa')
    tk.Label(root, text='ClearBridge practice window', font=('Segoe UI',18,'bold'), bg='#edf4fa').pack(pady=(16,8))
    tk.Label(root, text='This window has no file, password, purchase or system controls.\nClick in the box, then return here during the approval countdown.', bg='#edf4fa', font=('Segoe UI',11)).pack()
    entry = tk.Text(root, font=('Segoe UI',16), height=5, width=45, wrap='word')
    entry.pack(padx=20,pady=14); entry.focus_set()
    coordinates = tk.Label(root,text='Client coordinates: move the pointer to see x and y',bg='#edf4fa',font=('Segoe UI',11))
    coordinates.pack()
    root.bind_all('<Motion>', lambda e: coordinates.config(text=f'Client coordinates: x={e.x_root-root.winfo_rootx()}, y={e.y_root-root.winfo_rooty()}'))
    root.mainloop()

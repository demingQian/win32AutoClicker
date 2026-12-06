"""
This version of auto clicker uses win32api, might be faster.
"""

import ctypes
from ctypes import wintypes
import win32con
import win32gui
import win32api
import time
import threading  # im crying
from playsound3 import playsound

RUN = True
ON = False
FIRE = False

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Define proper 64-bit safe types (LRESULT is 64-bit on x64 Windows)
LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

# Explicitly set argtypes and restype to prevent 64-bit pointer truncation
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK

user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT

user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL

LLMHF_INJECTED = 0x00000001

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD),
                ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]

class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", wintypes.POINT),
                ("mouseData", wintypes.DWORD),
                ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]

class InputListener:
    def __init__(self):
        self._thread = None
        self._thread_id = None
        self._ready_event = threading.Event()
        self._kb_proc = HOOKPROC(self._keyboard_callback)
        self._ms_proc = HOOKPROC(self._mouse_callback)

    def _keyboard_callback(self, nCode, wParam, lParam):
        global RUN, ON
        if nCode >= 0 and wParam == win32con.WM_KEYDOWN:
            kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if kb.vkCode == 114:
                RUN = False
            if kb.vkCode == 115:
                if ON == False:
                    ON = True
                    playsound("on.wav")
                else:
                    ON = False
                    playsound("off.mp3")
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _mouse_callback(self, nCode, wParam, lParam):
        global FIRE
        if nCode >= 0 and wParam == win32con.WM_LBUTTONDOWN:
            ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            if not bool(ms.flags & LLMHF_INJECTED):
                FIRE = True
        if nCode >= 0 and wParam == win32con.WM_LBUTTONUP:
            ms = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            if not bool(ms.flags & LLMHF_INJECTED):
                FIRE = False
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _run_loop(self):
        self._thread_id = win32api.GetCurrentThreadId()

        # Pass 0 for hMod since Python callbacks live in the current process
        kb_hook = user32.SetWindowsHookExW(win32con.WH_KEYBOARD_LL, self._kb_proc, 0, 0)
        ms_hook = user32.SetWindowsHookExW(win32con.WH_MOUSE_LL, self._ms_proc, 0, 0)

        if not kb_hook or not ms_hook:
            print(f"Hook failed! Win32 Error Code: {ctypes.get_last_error()}", flush=True)

        self._ready_event.set()

        try:
            win32gui.PumpMessages()
        finally:
            if kb_hook:
                user32.UnhookWindowsHookEx(kb_hook)
            if ms_hook:
                user32.UnhookWindowsHookEx(ms_hook)

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._ready_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready_event.wait()

    def stop(self):
        if self._thread and self._thread.is_alive() and self._thread_id:
            win32api.PostThreadMessage(self._thread_id, win32con.WM_QUIT, 0, 0)
            self._thread.join(timeout=2.0)

class LCG:
    """
    psuedo random numbers; Super fast, Random.random() might degrade performance
    parameters already tuned as default values
    seed: random seed
    a: multiplier
    c: increment
    m: modulus
    """
    def __init__(self, seed=42, a=13, c=7, m=12):
        self.X = seed
        self.a = a
        self.c = c
        self.m = m

    def generate(self):
        self.X = (self.a * self.X + self.c) % self.m
        return self.X

def click():
    # Press and release the left mouse button
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0)
    time.sleep(0.05)  # Brief pause helps some apps register the click
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0)

if __name__ == "__main__":
    listener = InputListener()
    listener.start()

    lcg = LCG()
    BASETIME = 0.05

    try:
        while RUN:
            if ON and FIRE:
                click()
            time.sleep(BASETIME + lcg.generate()/100)
    except KeyboardInterrupt:
        print("\nForced shutting down...")
    finally:
        listener.stop()
        print("Hooks removed. Say thank you to Gemini lmao.")
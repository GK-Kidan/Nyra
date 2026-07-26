import os
import threading

import Backbone as Core
from Timer import Time_Extract, Time_Revert   # shared parser — no more duplicate copy

_Cancel = threading.Event()

def Power_PC_Off():
    Core.say("Turning the computer off")
    # 5s OS-side grace (was 1s — no time to react to a misheard command).
    # Cancellable with "cancel the shutdown" (Power_Abort) or `shutdown -a`.
    os.system("shutdown -s -t 5")

def Countdown(secs):
    # waits on the event instead of a blind sleep, so Abort() can cancel it
    if _Cancel.wait(secs):
        return
    Power_PC_Off()

def Power_Control(Phrase=None):
    secs = Time_Extract(Phrase)
    if secs > 0:
        _Cancel.clear()
        threading.Thread(target=Countdown, args=(secs,), daemon=True).start()
        Core.say(f"I'll shut the computer down in {Time_Revert(secs)}")
    else:
        Power_PC_Off()

def Abort():
    _Cancel.set()               # cancels any pending python-side countdown
    os.system("shutdown -a")    # cancels an already-scheduled OS shutdown
    Core.say("Shutdown cancelled")
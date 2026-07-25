import os
import re
import time
import threading

import Backbone as Core

def Power_PC_Off():
    Core.say("Turning the computer off")
    os.system("shutdown -s -t 1")     # cancel within 30s with `shutdown -a`

def Time_Extract(I):
    I = (I or "").lower()
    H, M, S = 0, 0, 0

    try:
        H = int((re.search(r"(\d+)\s*(hour|hours|hr|hrs|h)", I)).group(1))
    except:
        pass
    try:
        M = int((re.search(r"(\d+)\s*(minute|minutes|mins|min|m)", I)).group(1))
    except:
        pass
    try:
        S = int((re.search(r"(\d+)\s*(seconds|second|sec|secs|s)", I)).group(1))
    except:
        pass

    return H * 3600 + M * 60 + S

def Countdown(secs):
    time.sleep(secs)
    Power_PC_Off()

def Power_Control(Phrase=None):
    secs = Time_Extract(Phrase)
    if secs > 0:
        threading.Thread(target= Countdown, args=(secs,), daemon=True).start()
        Core.say(f"I'll shut the computer down in {secs} seconds")
    else:
        Power_PC_Off()
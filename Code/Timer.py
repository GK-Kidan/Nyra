import re
import time
import threading

import Backbone as Core

Timers = {}
Next_ID = 1
Thread_Lock = threading.Lock()

def Time_Extract(I):
    I = (I or "").lower()
    H, M, S = 0, 0, 0

    try:
        H = int((re.search(r"(\d+)\s*(hour|hours|hr|hrs|h)", I)).group(1))
    except (AttributeError, ValueError):
        pass
    try:
        M = int((re.search(r"(\d+)\s*(minute|minutes|mins|min|m)", I)).group(1))
    except (AttributeError, ValueError):
        pass
    try:
        S = int((re.search(r"(\d+)\s*(seconds|second|sec|secs|s)", I)).group(1))
    except (AttributeError, ValueError):
        pass

    return H * 3600 + M * 60 + S


def Time_Revert(total):
    h, rem = divmod(int(total), 3600)
    m, s = divmod(rem, 60)
    Text = []

    if h:
        Text.append(f"{h} hour{'s' if h != 1 else ''}")

    if m:
        Text.append(f"{m} minute{'s' if m != 1 else ''}")

    if s or not Text:
        Text.append(f"{s} second{'s' if s != 1 else ''}")

    return ", ".join(Text)

def Countdown(tid, pause_evt, stop_evt):
    while True:
        if stop_evt.is_set():
            return

        pause_evt.wait()
        time.sleep(1)

        with Thread_Lock:
            if tid not in Timers:
                return
            Timers[tid]["remaining"] -= 1
            remaining = Timers[tid]["remaining"]

        if remaining <= 0:
            break

    Core.Play_Chime("_Time")
    Core.say(f"Timer {tid} is up")

    with Thread_Lock:
        Timers.pop(tid, None)


def add_timer(Input):
    secs = Time_Extract(Input)
    if secs <= 0:
        Core.say("I didn't catch a duration for that timer")
        return

    global Next_ID
    with Thread_Lock:
        tid = Next_ID
        Next_ID += 1
        pause_evt = threading.Event()
        pause_evt.set()
        stop_evt = threading.Event()
        t = threading.Thread(target=Countdown, args=(tid, pause_evt, stop_evt), daemon=True)
        Timers[tid] = {"pause": pause_evt, "stop": stop_evt,
                       "remaining": secs, "total": secs, "thread": t}

    t.start()
    Core.say(f"Timer {tid} set for {Time_Revert(secs)}")


def Timer_Pause(tid):
    with Thread_Lock:
        if tid in Timers:
            Timers[tid]["pause"].clear()

def Timer_Resume(tid):
    with Thread_Lock:
        if tid in Timers:
            Timers[tid]["pause"].set()

def Timer_Delete(tid):
    with Thread_Lock:
        if tid in Timers:
            Timers[tid]["stop"].set()
            Timers[tid]["pause"].set()
            Timers.pop(tid, None)

def check_timers(Input=None):
    m = re.search(r"\d+", Input or "")

    with Thread_Lock:
        if not Timers:
            return "You have no timers running"

        if m:
            tid = int(m.group(0))

            if tid in Timers:
                return f"Timer {tid} finishes in {Time_Revert(Timers[tid]['remaining'])}"

            return f"There's no timer numbered {tid}"

        parts = [f"timer {tid} with {Time_Revert(v['remaining'])} left"
                 for tid, v in Timers.items()]

    return "You have " + ", and ".join(parts)
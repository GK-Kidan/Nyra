import re

import Backbone as Core

Step = 0.10

_DOWN = ("down", "lower", "reduce", "decrease", "quieter", "softer", "tone")
_UP   = ("up", "raise", "increase", "louder", "higher", "pump")

# pycaw/COM is initialised lazily on first use. Building it at import time was
# slowing boot down, and the old `Speakers.EndpointVolume` attribute doesn't
# exist on the raw device pycaw returns — this uses the documented Activate path.
_Volume = None

def _Get_Volume():
    global _Volume
    if _Volume is None:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        speakers  = AudioUtilities.GetSpeakers()
        interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        _Volume   = cast(interface, POINTER(IAudioEndpointVolume))
    return _Volume

def Set_Volume(level):
    _Get_Volume().SetMasterVolumeLevelScalar(max(0.0, min(1.0, level)), None)

def Volume_Control(text):
    t = (text or "").lower()

    try:
        m = re.search(r"(\d{1,3})", t)
        number = int(m.group(1)) if m else None

        Decrease = any(x in t for x in _DOWN)
        Increase = any(x in t for x in _UP)

        if number is not None and not Increase and not Decrease:
            Set_Volume(number / 100)
            Core.say(f"Setting volume to {number} percent")
            return

        if Decrease:
            delta = (number / 100) if number is not None else Step
            Set_Volume(float(_Get_Volume().GetMasterVolumeLevelScalar()) - delta)
            Core.say("Reducing volume")
            return

        if Increase:
            delta = (number / 100) if number is not None else Step
            Set_Volume(float(_Get_Volume().GetMasterVolumeLevelScalar()) + delta)
            Core.say("Increasing volume")
            return

        Core.say("Sorry, I didn't catch the volume change")

    except Exception as e:
        print(f"[Volume] {e}")
        Core.say("I can't reach the volume controls right now")

def Mute():
    try:
        _Get_Volume().SetMute(1, None)
        Core.say("Muted")
    except Exception as e:
        print(f"[Volume] {e}")
        Core.say("I can't reach the volume controls right now")

def Unmute():
    try:
        _Get_Volume().SetMute(0, None)
        Core.say("Unmuted")
    except Exception as e:
        print(f"[Volume] {e}")
        Core.say("I can't reach the volume controls right now")
import re

from pycaw.utils import AudioUtilities
from pycaw.pycaw import IAudioEndpointVolume

import Backbone as Core

Speakers = AudioUtilities.GetSpeakers()
Volume = Speakers.EndpointVolume.QueryInterface(IAudioEndpointVolume)

Step = 0.10  

_DOWN = ("down", "lower", "reduce", "decrease", "quieter", "softer", "tone")
_UP   = ("up", "raise", "increase", "louder", "higher", "pump")

def Set_Volume(level):
    Volume.SetMasterVolumeLevelScalar(max(0.0, min(1.0, level)), None)

def Volume_Control(text):
    t = (text or "").lower()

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
        Set_Volume(float(Volume.GetMasterVolumeLevelScalar()) - delta)
        Core.say("Reducing volume")
        return

    if Increase:
        delta = (number / 100) if number is not None else Step
        Set_Volume(float(Volume.GetMasterVolumeLevelScalar()) + delta)
        Core.say("Increasing volume")
        return

    Core.say("Sorry, I didn't catch the volume change")

def Mute():
    Volume.SetMute(1, None)
    Core.say("Muted")

def Unmute():
    Volume.SetMute(0, None)
    Core.say("Unmuted")
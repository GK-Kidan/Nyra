import Filter_Set
import pyaudio
import json

from pycaw.utils import AudioUtilities
from pycaw.pycaw import IAudioEndpointVolume
from Backbone import say

speakers = AudioUtilities.GetSpeakers()
volume = speakers.EndpointVolume.QueryInterface(IAudioEndpointVolume)

Commands_File = "../Files/Commands.json"

p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=4096)


def Initialise(File):
    with open(File, "r") as f:
        File = json.load(f)
        return File

Commands = Initialise(Commands_File)

#Converts the information from the user into an executable format
def Volume_Control(P):
    G = Filter_Set._filter(Key="_volume",Code=P)
    I = G.split()

    #Converts the volume level into a float value
    try:
        Num = (round(float(I[0]) / 2))
    except:
        Num = None

    #Adjusts the volume downwards
    if (P.split())[0] in Commands["Volume_Down"]:
        say("Reducing Volume")

        current_volume = float(volume.GetMasterVolumeLevelScalar())
        if current_volume >= 0.1:
            current_volume = float(volume.GetMasterVolumeLevelScalar()) - 0.1
        else:
            current_volume = 0

        if Num == None:
            volume.SetMasterVolumeLevelScalar(current_volume, None)
        else:
            volume.SetMasterVolumeLevelScalar(Num/100, None)

    #Adjusts the volume upwards
    if (P.split())[0] in Commands["Volume_Up"]:
        say("Increasing Volume")

        current_volume = float(volume.GetMasterVolumeLevelScalar())
        if current_volume <= 0.9:
            current_volume = float(volume.GetMasterVolumeLevelScalar()) + 0.1
        else:
            current_volume = 1

        if Num == None:
            volume.SetMasterVolumeLevelScalar(current_volume, None)
        else:
            volume.SetMasterVolumeLevelScalar(Num/100, None)

        return
from Filter_Set import _filter
from pvrecorder import PvRecorder
import Backbone as Core

from pycaw.utils import AudioUtilities
from pycaw.pycaw import IAudioEndpointVolume

import pvporcupine
import Reminder
import json
import Allocation
import Music

#Media Control
speakers = AudioUtilities.GetSpeakers()
volume = speakers.EndpointVolume.QueryInterface(IAudioEndpointVolume)

Username = "Titan"

def Initialise(File):
    with open(File, "r") as f:
        File = json.load(f)
        return File

Commands = Initialise(Core.Commands_File)

#Converts the information from the user into an executable format
def Volume_Control(P):
    G = _filter(Key="_volume",Code=P)
    I = G.split()
    Num = None

    #Converts the volume level into a float value
    try:
        Num = (round(float(I[0]) / 2))
    except:
        Num = None

    print(Num)

    #Adjusts the volume downwards
    if (P.split())[0] in Commands["Volume_Down"] or Commands["Volume_Down(OBS)"]:
        Core.say("Reducing Volume")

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
    if (P.split())[0] in Commands["Volume_Up"] or Commands["Volume_Up(OBS)"]:
        Core.say("Increasing Volume")

        current_volume = float(volume.GetMasterVolumeLevelScalar())
        if current_volume <= 0.9:
            current_volume = float(volume.GetMasterVolumeLevelScalar()) + 0.1
        else:
            current_volume = 1

        if Num == None:
            volume.SetMasterVolumeLevelScalar(current_volume, None)
        else:
            volume.SetMasterVolumeLevelScalar(Num/100, None)

#Runs the system as a whole
def Main_System():
    #Starts by reinitilising any set reminders
    Reminder.quick_start()

    porcupine = pvporcupine.create(
        access_key=Core.Porcupine_Access_Key,
        keyword_paths=[Core.Nyra_Hotword_File]
    )
    recoder = PvRecorder(device_index=-1, frame_length=porcupine.frame_length)

    Music.Live_Update_Playlist()
    Core.say(f"Welcome {Username}")

    recoder.start()

    #Keeps the program on
    try:
        while True:
        #Reads for hotword specifically
            keyword_index = porcupine.process(recoder.read())
            #If found it would enable the speech to text mode ready for commands
            if True:
            #if keyword_index >= 0:
                Core.say("What's Up")
                Allocation.Nyra()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Main loop error: {e}")
    finally:
        recoder.stop()
        porcupine.delete()
        Core.say("Goodbye")

Main_System()
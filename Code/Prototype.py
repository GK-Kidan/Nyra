from Filter_Set import _filter
from pvrecorder import PvRecorder
import Backbone as Core

from pycaw.utils import AudioUtilities
from pycaw.pycaw import IAudioEndpointVolume

import pvporcupine
import GUI
import Reminder
import threading
import json
import Allocation

#Permissions
Location = False
File = False
Mic = False

#Media Control
speakers = AudioUtilities.GetSpeakers()
volume = speakers.EndpointVolume.QueryInterface(IAudioEndpointVolume)

with open(Core.Permissions_File, "r+") as f:
    f = json.load(f)
    Location = f["Location_Permission"]
    File = f["File_Usage_Permission"]
    Mic = f["Mic_Usage_Permission"]

def Initialise(File):
    with open(File, "r") as f:
        File = json.load(f)
        return File

Commands = Initialise(Core.Commands_File)

#Converts the information from the user into an executable format
def Volume_Control(P):
    G = _filter(Key="_volume",Code=P)
    I = G.split()

    #Converts the volume level into a float value
    try:
        Num = (round(float(I[0]) / 2))
    except:
        Num = None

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

#Starts the GUI in a seperate thread
def Start_GUI():

    #Opens GUI
    def GUI_Thread():
        GUI.Run_GUI()

    t = threading.Thread(target=GUI_Thread)

    t.start()

#Runs the system as a whole
def Main_System():
    #Starts by reinitilising any set reminders
    Reminder.quick_start()
    Allocation.Timer_Quick()
    #Opens the GUI
    Start_GUI()

    porcupine = pvporcupine.create(
        access_key=Core.Porcupine_Access_Key,
        keyword_paths=[Core.Nyra_Hotword_File]
    )
    recoder = PvRecorder(device_index=-1, frame_length=porcupine.frame_length)

    #Informs the user that the program is fully ready
    Core.say("Running")

    #Keeps the program on
    while True:
        #Secondary Check that the program has had no errors yet
        Core.say("Active")
        #Checks for hot word
        try:
            recoder.start()
            while True:
                #Reads for hotword specifically
                keyword_index = porcupine.process(recoder.read())
                #If found it would enable the speech to text mode ready for commands
                if keyword_index >= 0:
                    Allocation.Nyra()
        except:
            continue

    #Program is closed
    Core.say("Goodbye")

Main_System()
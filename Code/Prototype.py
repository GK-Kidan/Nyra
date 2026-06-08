#Libraries
import pvporcupine

import Backbone as Core

from pvrecorder import PvRecorder
from Reminder import quick_start
from Allocation import Nyra
from Music import Live_Update_Playlist

#Main User Name
Username = "Titan"

#Runs the system as a whole
def Main_System():
    #Starts by reinitilising any set reminders
    quick_start()

    porcupine = pvporcupine.create(
        access_key=Core.Porcupine_Access_Key,
        keyword_paths=[Core.Nyra_Hotword_File]
    )
    recoder = PvRecorder(device_index=-1, frame_length=porcupine.frame_length)

    Live_Update_Playlist()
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
                Nyra()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Main loop error: {e}")
    finally:
        recoder.stop()
        porcupine.delete()
        Core.say("Goodbye")

Main_System()
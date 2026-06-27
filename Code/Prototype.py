import threading
import traceback
import Reminder
import Music
import Allocation
import pvporcupine

import Backbone as Core

from pvrecorder import PvRecorder

def Update_Playlists():
    try:
        Music.Live_Update_Playlist(force=False)
    except Exception as e:
        pass


def Main_System():
    Reminder.Quick_Start()
    threading.Thread(target=Update_Playlists, daemon=True).start()
    Core.say(f"Welcome {Core.User}")

    try:
        porcupine = pvporcupine.create(
            access_key=Core.Porcupine_Access_Key,
            keyword_paths=[Core.Nyra_Hotword_File],
        )
        recorder = PvRecorder(device_index=-1, frame_length=porcupine.frame_length)
        recorder.start()

        try:
            while True:
                if porcupine.process(recorder.read()) >= 0:
                    
                    Core.Play_Chime("_WakeUp")
                    Core.say("What's up")
                    Allocation.Nyra()
        finally:
            recorder.stop()
            porcupine.delete()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        traceback.print_exc()
        print(f"Main loop error: {e}")
    finally:
        Core.say("Goodbye")

if __name__ == "__main__":
    Main_System()

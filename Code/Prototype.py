import os
import time
import threading
import traceback
 
import numpy as np
import pyaudio
import openwakeword
import openwakeword.utils
 
from openwakeword.model import Model as WakeModel
 
import Backbone as Core
import Allocation
import Music
import Reminder
 
# ── Wake word configuration ──────────────────────────────────────────────────
WAKE_MODEL_PATH = "./Nyra_Hotword/hey_nyra.onnx"  # custom model from the training pipeline
WAKE_FALLBACK   = "hey_jarvis"              # pretrained stand-in until hey_nyra.onnx exists
WAKE_FRAMEWORK  = "onnx"                    # tflite-runtime has no Windows build, onnx is required
 
WAKE_THRESHOLD  = 0.55   # score a frame needs to count as a hit (0.0 - 1.0)
WAKE_PATIENCE   = 1      # consecutive hit frames required to trigger (each frame = 80 ms)
WAKE_COOLDOWN   = 2.0    # seconds after an interaction before the next trigger is allowed
VAD_THRESHOLD   = 0.35   # Silero VAD gate: 0 disables it, higher = stricter speech filter
WAKE_DEBUG      = False  # True = print any score above 0.10, for threshold tuning
 
SAMPLE_RATE     = 16000
CHUNK_SAMPLES   = 1280   # 80 ms at 16 kHz, openWakeWord's native frame size
 

def Update_Playlists():
    try:
        Music.Live_Update_Playlist(force=False)
    except Exception as e:
        pass



# ── Wake word detector ───────────────────────────────────────────────────────
def Build_Detector():
    try:
        openwakeword.utils.download_models()
    except Exception as e:
        print(f"[Wake] Model download skipped ({e}), assuming cached copies exist")
 
    return WakeModel(
        wakeword_models=WAKE_MODEL_PATH,
        inference_framework=WAKE_FRAMEWORK,
        vad_threshold=VAD_THRESHOLD,
    )
 
 
def _Open_Mic(pa):
    return pa.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=SAMPLE_RATE,
        input=True,
        frames_per_buffer=CHUNK_SAMPLES,
    )
 
 
def _Reopen_Mic(pa, stream):
    try:
        stream.stop_stream()
        stream.close()
    except Exception:
        pass
    time.sleep(0.5)
    return _Open_Mic(pa)
 
 
def _Handle_Command():
    Core.Play_Chime("_WakeUp")        # instant audible feedback while edge-tts spools up
    Core.say("What's up")
    Allocation.Nyra()
 
 
def Wake_Loop(detector):
    pa     = pyaudio.PyAudio()
    stream = _Open_Mic(pa)
 
    hits         = 0
    last_trigger = 0.0
 
    print("[Wake] Listening for the wake word")
    try:
        while True:
            try:
                data = stream.read(CHUNK_SAMPLES, exception_on_overflow=False)
            except OSError as e:
                stream = _Reopen_Mic(pa, stream)
                detector.reset()
                hits = 0
                continue
 
            frame  = np.frombuffer(data, dtype=np.int16)
            scores = detector.predict(frame)
            score  = max(scores.values()) if scores else 0.0
 
            if WAKE_DEBUG and score > 0.10:
                print(f"[Wake] score = {score:.2f}")
 
            hits = hits + 1 if score >= WAKE_THRESHOLD else 0
 
            if hits >= WAKE_PATIENCE and (time.time() - last_trigger) >= WAKE_COOLDOWN:
                print(f"[Wake] Triggered at {score:.2f}")
                hits = 0
 
                stream.stop_stream()          # mic off, Nyra cannot hear herself
                try:
                    print("Activated")
                    _Handle_Command()
                except Exception:
                    traceback.print_exc()     # one bad command must not kill the loop
                finally:
                    detector.reset()          # clear streaming buffers, no residual score
                    stream.start_stream()
                    try:
                        stream.read(CHUNK_SAMPLES, exception_on_overflow=False)
                    except OSError:
                        pass
                    last_trigger = time.time()   # cooldown runs from the end of the interaction
    finally:
        try:
            stream.stop_stream()
            stream.close()
        except Exception:
            pass
        pa.terminate()
        
def Main_System():
    Reminder.Quick_Start()
    threading.Thread(target=Update_Playlists, daemon=True).start()
    Core.say(f"Welcome {Core.User}")
 
    try:
        Wake_Loop(Build_Detector())
    except (KeyboardInterrupt, EOFError):
        pass
    except Exception as e:
        traceback.print_exc()
        print(f"Main loop error: {e}")
    finally:
        Core.say("Goodbye")
 
 
if __name__ == "__main__":
    Main_System()

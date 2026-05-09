#Library
import os
import asyncio
import edge_tts
import time
import json
import pygame
import datetime
import wave
import tempfile
import pyaudio
import numpy as np
from faster_whisper import WhisperModel

model = WhisperModel("medium.en", device="cuda", compute_type="float16")
from pycaw.utils import AudioUtilities
from pycaw.pycaw import IAudioEndpointVolume

Porcupine_Access_Key = os.getenv("Porcupine_Access_Key")
Voice_Macros_File = "./Files/Voice_Macros.json"

Core_File =  "./Files/Core.json"

Nyra_Hotword_File = "./Hey-Naira_en_windows_v4_0_0/Hey-Naira_en_windows_v4_0_0.ppn"

Commands_File = "./Files/Commands.json"
Permissions_File = "./Files/Permissions.json"
Filter_File = "./Files/Filter_Set.json"

# Listening Files
Voice = "en-GB-SoniaNeural"
Speech_File = "Audio.mp3"
Bubbles_File = "./Files/Speech_Bubble.json"

User = "Titan"

p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=4096)

Run = True

# Media Control
speakers = AudioUtilities.GetSpeakers()
volume = speakers.EndpointVolume.QueryInterface(IAudioEndpointVolume)

pygame.mixer.pre_init(frequency=22050, size=-16, channels=1, buffer=512)
pygame.mixer.init()

_tts_loop = asyncio.new_event_loop()

def say(text: str):
    if not text:
        return
    try:
        async def _tts(t: str):
            communicate = edge_tts.Communicate(t, Voice)
            await communicate.save(Speech_File)
            
        def _get_mp3_duration(file_path):
            sound = pygame.mixer.Sound(file_path)
            return float(sound.get_length())

        _tts_loop.run_until_complete(_tts(text))

        duration = _get_mp3_duration(Speech_File)
        speech_sound = pygame.mixer.Sound(Speech_File)
        speech_sound.play()
        time.sleep(duration)

    except Exception as e:
        print(f"say() error: {e}")


# --- Voice input with silence detection instead of a fixed 5-second window ---
_SAMPLE_RATE    = 16000
_CHUNK          = 4096
_SILENCE_THRESH = 500    # RMS amplitude below this = silence; tune to your mic
_SILENCE_SECS   = 1.2    # Stop after this many consecutive seconds of silence
_MAX_SECS       = 8      # Hard cap to avoid infinite waits

def _rms(chunk_bytes: bytes) -> float:
    samples = np.frombuffer(chunk_bytes, dtype=np.int16).astype(np.float32)
    return float(np.sqrt(np.mean(samples ** 2))) if len(samples) else 0.0

def Voice_Input():
    frames = []
    silent_chunks = 0
    chunks_per_sec = _SAMPLE_RATE / _CHUNK
    silence_limit  = int(_SILENCE_SECS * chunks_per_sec)
    max_chunks     = int(_MAX_SECS * chunks_per_sec)
    speaking_started = False

    for _ in range(max_chunks):
        data = stream.read(_CHUNK, exception_on_overflow=False)
        frames.append(data)
        rms = _rms(data)

        if rms > _SILENCE_THRESH:
            speaking_started = True
            silent_chunks = 0
        elif speaking_started:
            silent_chunks += 1
            if silent_chunks >= silence_limit:
                break  

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        with wave.open(tmp.name, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(_SAMPLE_RATE)
            wf.writeframes(b"".join(frames))
        tmp_path = tmp.name

    segments, _ = model.transcribe(tmp_path)
    text = "".join(seg.text for seg in segments).strip().lower()

    os.remove(tmp_path)
    print(text)
    return text if text else None


def Initialise(File):
    with open(File, "r") as f:
        return json.load(f)

def TheTime():
    now = datetime.datetime.now()
    say(f"The time is {now.hour} {now.minute}")
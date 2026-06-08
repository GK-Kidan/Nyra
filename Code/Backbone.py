import os
import json
import time
import asyncio
import datetime
import edge_tts
import pygame
import wave
import pyaudio
import tempfile

import numpy as np

from faster_whisper import WhisperModel

# File Directories
File_Directory       = "./Files"
Audio_Directory       = "./Audio"
MUSIC_CACHE_DIR = os.path.join(Audio_Directory, "Music_Cache")

# Main Files
Commands_File = os.path.join(File_Directory, "Commands.json")
Core_File = os.path.join(File_Directory, "Core.json")
Permissions_File = os.path.join(File_Directory, "Permissions.json")
Filter_File = os.path.join(File_Directory, "Filter_Set.json")
Voice_Macros_File = os.path.join(File_Directory, "Voice_Macros.json")
Reminders_File = os.path.join(File_Directory, "Reminders_Data.json")
Notes_File = os.path.join(File_Directory, "Notes.json")
Playlist_File = os.path.join(File_Directory, "Music_Playlist.json")
Calc_History_File = os.path.join(File_Directory, "Calc_History.txt")

# Porcupine [Hotword Detection]
Porcupine_API_Key = os.getenv("Porcupine_Access_Key")
Nyra_Hotword_File = "./Nyra_Hotword/Nyra_Call.ppn"

# Text to Speech
User = "Titan"
Voice = "en-GB-SoniaNeural"
Speech_File = os.path.join(Audio_Directory, "Speech.mp3")

pygame.mixer.pre_init(frequency=48000, size=-16, channels=2, buffer=1024)
pygame.mixer.init()

TTS_Loop = asyncio.new_event_loop()

def say(text):
    if not text:
        return
    try:
        async def _synth(x):
            await edge_tts.Communicate(x, Voice).save(Speech_File)

        TTS_Loop.run_until_complete(_synth(text))

        Speech = pygame.mixer.Sound(Speech_File)
        Speech.play()
        time.sleep(Speech.get_length())

    except Exception as e:
        print(f"[say] error: {e}")

# Speech to Text
Whisper = None
Microphone = None

Sample_Rate = 16000
Chunk = 4096
Silence_Thresh = 500
Silence_Time = 1.2
Max_Time = 8

def Get_Whisper():
    global Whisper
    if Whisper is None:
        Whisper = WhisperModel("medium.en", device="cuda", compute_type="float16")
    return Whisper

def Get_Mic():
    global Microphone
    if Microphone is None:
        pa = pyaudio.PyAudio()
        Microphone = pa.open(format=pyaudio.paInt16, channels=1,
                              rate=Sample_Rate, input=True, frames_per_buffer=Chunk)
    return Microphone

def RMS(chunk_bytes):
    s = np.frombuffer(chunk_bytes, dtype=np.int16).astype(np.float32)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0

def Voice_Input():
    stream = Get_Mic()
    frames = []
    chunks_per_sec = Sample_Rate / Chunk
    silence_limit = int(Silence_Time * chunks_per_sec)
    max_chunks = int(Max_Time * chunks_per_sec)
    silent = 0
    started = False

    for _ in range(max_chunks):
        data = stream.read(Chunk, exception_on_overflow=False)
        frames.append(data)
        if RMS(data) > Silence_Thresh:
            started = True
            silent = 0
        elif started:
            silent += 1
            if silent >= silence_limit:
                break

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        with wave.open(tmp.name, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(Sample_Rate)
            wf.writeframes(b"".join(frames))
        path = tmp.name

    segments, _ = Get_Whisper().transcribe(path)
    text = "".join(seg.text for seg in segments).strip().lower()
    os.remove(path)
    print(text)
    return text or None

# Load on any json files
def Initialise(File):
    with open(File, "r+") as f:
        return json.load(f)

# Return the current time relative to the computer's internal clock
def TheTime():
    now = datetime.datetime.now()
    say(f"The time is {now.strftime('%I:%M %p').lstrip('0')}")
    
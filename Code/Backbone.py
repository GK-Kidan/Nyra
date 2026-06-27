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
File_Directory = "./Files"
Audio_Directory = "./Audio"
Music_Cache_Directory = os.path.join(Audio_Directory, "Music_Cache")

# Main Files
Commands_File = os.path.join(File_Directory, "Commands.json")
Core_File = os.path.join(File_Directory, "Core.json")
Permissions_File = os.path.join(File_Directory, "Permissions.json")
Filter_File = os.path.join(File_Directory, "Filter_Set.json")
Reminders_File = os.path.join(File_Directory, "Reminders_Data.json")
Notes_File = os.path.join(File_Directory, "Notes.json")
Playlist_File = os.path.join(File_Directory, "Music_Playlist.json")
Calc_History_File = os.path.join(File_Directory, "Calc_History.txt")

# Porcupine [Hotword Detection]
Porcupine_API_Key = os.getenv("Porcupine_Access_Key")
Nyra_Hotword_File = "./Nyra_Hotword/Nyra_Call.ppn"

# Chimes
Time_Chime = "./Audio/Sound_Effects/Chime.mp3"
Wake_Chime = "./Audio/Sound_Effects/Wake_Chime.mp3"

#Filter
def Filter(Key, Code, One_Off=False, Custom_Set = None, Swap = None):
    with open(Filter_File, "r+") as f:
        JSON_Data = json.load(f)
        Filter_List = JSON_Data[Key]

        if Custom_Set != None and Key == None:
            Filter_List = Custom_Set

        if Swap != None:
            for words in Custom_Set:
                Code = Code.replace(words, Swap)
            return Code

        if One_Off == True:
            for words in Filter_List:
                Code = Code.replace(words, "", 1)
        else:
            for words in Filter_List:
                Code = Code.replace(words, "")

        return Code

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
    Stream = Get_Mic()
    Frames = []
    Chunks_per_sec = Sample_Rate / Chunk
    Silence_limit = int(Silence_Time * Chunks_per_sec)
    Max_chunks = int(Max_Time * Chunks_per_sec)
    Silent = 0
    Started = False

    for _ in range(Max_chunks):
        data = Stream.read(Chunk, exception_on_overflow=False)
        Frames.append(data)
        if RMS(data) > Silence_Thresh:
            Started = True
            Silent = 0
        elif Started:
            Silent += 1
            if Silent >= Silence_limit:
                break

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        with wave.open(tmp.name, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(Sample_Rate)
            wf.writeframes(b"".join(Frames))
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

def Play_Chime(Key):

    match Key:
        case "_Time":
            pygame.mixer.music.load(Time_Chime)
            pygame.mixer.music.play()
        
        case "_WakeUp":
            pygame.mixer.music.load(Wake_Chime)
            pygame.mixer.music.play()

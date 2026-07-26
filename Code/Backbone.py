import os
import io
import re
import json
import time
import hashlib
import datetime
import threading

import numpy as np
import pygame
import pyaudio

File_Directory = "./Files"
Audio_Directory = "./Audio"
Music_Cache_Directory = os.path.join(Audio_Directory, "Music_Cache")
TTS_Cache_Directory = os.path.join(Audio_Directory, "TTS_Cache")

for _d in (File_Directory, Audio_Directory, Music_Cache_Directory, TTS_Cache_Directory):
    os.makedirs(_d, exist_ok=True)

# Main Files
Commands_File = os.path.join(File_Directory, "Commands.json")
Core_File = os.path.join(File_Directory, "Core.json")
Permissions_File = os.path.join(File_Directory, "Permissions.json")
Filter_File = os.path.join(File_Directory, "Filter_Set.json")
Reminders_File = os.path.join(File_Directory, "Reminders_Data.json")
Notes_File = os.path.join(File_Directory, "Notes.json")
Playlist_File = os.path.join(File_Directory, "Music_Playlist.json")
Calc_History_File = os.path.join(File_Directory, "Calc_History.txt")

Porcupine_API_Key = os.getenv("Porcupine_Access_Key")
Nyra_Hotword_File = "./Nyra_Hotword/Nyra_Call.ppn"

# Chimes
Time_Chime = "./Audio/Sound_Effects/Chime.mp3"
Wake_Chime = "./Audio/Sound_Effects/Wake_Chime.mp3"

_Filter_Cache = None
_Filter_Mtime = None

def _Load_Filters():
    global _Filter_Cache, _Filter_Mtime
    try:
        mtime = os.path.getmtime(Filter_File)
    except OSError:
        return {}
    if _Filter_Cache is None or mtime != _Filter_Mtime:
        try:
            with open(Filter_File, "r") as f:
                _Filter_Cache = json.load(f)
            _Filter_Mtime = mtime
        except Exception:
            return _Filter_Cache or {}
    return _Filter_Cache

def Filter(Key, Code, One_Off=False, Custom_Set=None, Swap=None):
    # Swap mode: replace every Custom_Set word with Swap
    if Swap is not None and Custom_Set:
        for words in Custom_Set:
            Code = Code.replace(words, Swap)
        return Code

    # Custom_Set is checked BEFORE touching the file, so Key=None no longer crashes
    Filter_List = Custom_Set if Custom_Set is not None else _Load_Filters().get(Key, [])
    count = 1 if One_Off else -1
    for words in Filter_List:
        Code = Code.replace(words, "", count)
    return Code

User = "Titan"
Voice = "en-GB-SoniaNeural"
Speech_File = os.path.join(Audio_Directory, "Speech.mp3")   # legacy path, no longer written to

try:
    pygame.mixer.pre_init(frequency=48000, size=-16, channels=2, buffer=1024)
    pygame.mixer.init()
    _Mixer_Ready = True
except Exception as _e:
    print(f"[Audio] mixer init failed: {_e}")
    _Mixer_Ready = False

_Say_Lock = threading.Lock()

def _Synth(text):
    key = hashlib.md5(f"{Voice}|{text}".encode("utf-8")).hexdigest()
    path = os.path.join(TTS_Cache_Directory, f"{key}.mp3")

    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()

    import asyncio
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, Voice).save(path))

    try:
        files = [os.path.join(TTS_Cache_Directory, f) for f in os.listdir(TTS_Cache_Directory)]
        if len(files) > 300:
            files.sort(key=os.path.getmtime)
            for old in files[:100]:
                os.remove(old)
    except Exception:
        pass

    with open(path, "rb") as f:
        return f.read()

def say(text):
    if not text:
        return
    with _Say_Lock:
        try:
            data = _Synth(str(text))
            if not _Mixer_Ready:
                print(f"[Nyra] {text}")
                return
            Speech = pygame.mixer.Sound(file=io.BytesIO(data))
            Channel = Speech.play()
            while Channel is not None and Channel.get_busy():
                time.sleep(0.05)
        except Exception as e:
            print(f"[Nyra] {text}")
            print(f"[say] error: {e}")

Whisper = None
Microphone = None
_PyAudio = None
_Whisper_Lock = threading.Lock()

Sample_Rate = 16000
Chunk = 4096
Silence_Thresh = 500
Silence_Time = 1.2      # seconds of silence that ends a capture
Wait_Time = 5           # max seconds to wait for speech to start
Max_Time = 8            # max seconds of recording once speech has started

def Get_Whisper():
    global Whisper
    if Whisper is None:
        with _Whisper_Lock:
            if Whisper is None:
                from faster_whisper import WhisperModel
                try:
                    Whisper = WhisperModel("medium.en", device="cuda", compute_type="float16")
                except Exception as e:
                    print(f"[Whisper] CUDA unavailable ({e}), falling back to CPU")
                    Whisper = WhisperModel("small.en", device="cpu", compute_type="int8")
    return Whisper

def Get_Mic():
    global Microphone, _PyAudio
    if _PyAudio is None:
        _PyAudio = pyaudio.PyAudio()
    if Microphone is None:
        Microphone = _PyAudio.open(format=pyaudio.paInt16, channels=1,
                                   rate=Sample_Rate, input=True,
                                   frames_per_buffer=Chunk, start=False)
    return Microphone

def _Reset_Mic():
    global Microphone
    try:
        if Microphone is not None:
            Microphone.close()
    except Exception:
        pass
    Microphone = None
    return Get_Mic()

def RMS(chunk_bytes):
    s = np.frombuffer(chunk_bytes, dtype=np.int16).astype(np.float32)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0

def Voice_Input():
    Stream = Get_Mic()
    try:
        if Stream.is_stopped():
            Stream.start_stream()
    except OSError:
        Stream = _Reset_Mic()
        Stream.start_stream()

    Frames = []
    Chunks_per_sec = Sample_Rate / Chunk
    Silence_limit = int(Silence_Time * Chunks_per_sec)
    Wait_chunks = int(Wait_Time * Chunks_per_sec)
    Max_chunks = int(Max_Time * Chunks_per_sec)
    Silent = 0
    Started = False
    Waited = 0
    Recorded = 0

    try:
        while True:
            try:
                data = Stream.read(Chunk, exception_on_overflow=False)
            except OSError:
                Stream = _Reset_Mic()
                Stream.start_stream()
                continue

            Loud = RMS(data) > Silence_Thresh

            if not Started:
                Frames.append(data)
                if len(Frames) > 3:          # keep only a short pre-speech buffer
                    Frames.pop(0)
                if Loud:
                    Started = True
                    continue
                Waited += 1
                if Waited >= Wait_chunks:    # nothing was said at all
                    return None
                continue

            Frames.append(data)
            Recorded += 1
            if Loud:
                Silent = 0
            else:
                Silent += 1
                if Silent >= Silence_limit:
                    break
            if Recorded >= Max_chunks:
                break
    finally:
        try:
            Stream.stop_stream()
        except Exception:
            pass

    audio = np.frombuffer(b"".join(Frames), dtype=np.int16).astype(np.float32) / 32768.0

    try:
        segments, _ = Get_Whisper().transcribe(
            audio,
            language="en",
            beam_size=1,                      # greedy decode: much faster, fine for commands
            condition_on_previous_text=False,
        )
        text = "".join(seg.text for seg in segments).strip().lower()
    except Exception as e:
        print(f"[Whisper] transcription error: {e}")
        return None

    text = re.sub(r"[.!?,;:]+$", "", text).strip()
    print(text)
    return text or None

def Initialise(File):
    with open(File, "r") as f:
        return json.load(f)

def TheTime():
    now = datetime.datetime.now()
    say(f"The time is {now.strftime('%I:%M %p').lstrip('0')}")

def Is_Yes(response):
    if not response:
        return False
    return response.split()[0] in ("yes", "yeah", "yep", "yup", "sure", "correct", "affirmative")

_Chime_Files = {"_Time": Time_Chime, "_WakeUp": Wake_Chime}
_Chimes = {}

def Play_Chime(Key):
    path = _Chime_Files.get(Key)
    if not path or not _Mixer_Ready:
        return
    Sound = _Chimes.get(Key)
    if Sound is None:
        try:
            Sound = pygame.mixer.Sound(path)
            _Chimes[Key] = Sound
        except Exception as e:
            print(f"[Chime] {e}")
            return
    Sound.play()
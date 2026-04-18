#Library
import os
import vosk
import pyaudio
import asyncio
import edge_tts
import time
import json
import librosa
import pygame
import datetime

from pycaw.utils import AudioUtilities
from pycaw.pycaw import IAudioEndpointVolume

import Media_Control as Media

Porcupine_Access_Key = os.getenv("Porcupine_Access_Key")
Voice_Macros_File = "../Files/Voice_Macros.json"

Core_File =  "../Files/Core.json"

Nyra_Hotword_File = "C:/Users/GKTit/Documents/Nyra/data/Hey_Nyra/Hey-Naira_en_windows_v4_0_0.ppn"

Commands_File = "../Files/Commands.json"
Permissions_File = "../Files/Permissions.json"
Filter_File = "../Files/Filter_Set.json"

# Listening Files
model_path = "C:/Users/GKTit/Documents/Nyra/Vosk_Model/Model"
model = vosk.Model(model_path)

rec = vosk.KaldiRecognizer(model, 16000)

Voice = "en-GB-SoniaNeural"
Speech_File = "Audio.mp3"
Bubbles_File = "../Files/Speech_Bubble.json"

def Get_User():
    with open(Core_File, "r+") as f:
        file = json.load(f)
        return (file["User"])

User = Get_User()

p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=4096)

Run = True

#Permissions
Location = False
File = False
Mic = False

#Media Control
speakers = AudioUtilities.GetSpeakers()
volume = speakers.EndpointVolume.QueryInterface(IAudioEndpointVolume)

with open(Permissions_File, "r+") as f:
    f = json.load(f)
    Location = f["Location_Permission"]
    File = f["File_Usage_Permission"]
    Mic = f["Mic_Usage_Permission"]

# Text to Speech Function/Cecilia Speaking
def say(i):
    try:
        async def amain(j) -> None:
            communicate = edge_tts.Communicate(j, Voice)
            await communicate.save(Speech_File)

        def get_duration_librosa(file_path):
            k, l = librosa.load(file_path)
            secs = librosa.get_duration(y=k, sr=l)
            return secs

        asyncio.run(amain(i))

        a = get_duration_librosa(Speech_File)

        pygame.mixer.init()
        speech_sound = pygame.mixer.Sound(Speech_File)
        speech_sound.play()
        time.sleep(a)
        pygame.mixer.quit()
    except:
        print("None to say")
        return

# Cecillia Listening 
def Voice_Input():
    while True:
        try:
            data = stream.read(4096, exception_on_overflow=False)
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                recognized_text = result['text']

                if bool(recognized_text):
                    return (recognized_text.lower())

        except OSError as e:
            print(f"Audio stream error: {e}")
            continue



def Initialise(File):
    with open(File, "r") as f:
        File = json.load(f)
        return File

def TheTime():
    now = datetime.datetime.now()
    hr = now.time().hour
    min = now.time().minute
    T = (f"{hr} {min}")
    say(f"The time is {T}")

Commands = Initialise(Commands_File)

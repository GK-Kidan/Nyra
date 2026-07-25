import os
import time
import glob
import json
import shutil
import random
import threading
import subprocess
import ctypes
import pygame
import yt_dlp

from collections import deque
from Backbone import say, Playlist_File, Music_Cache_Directory

Cache_Limt = 5

Saved_Profiles = {
    "Indie/ Malcolm Todd Playlist/ Yearner Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2WUZCnsagZwkK9E53FWlluy&si=A8Yi2y0jVeSvdywP",
    "White Girl Music": "https://www.youtube.com/playlist?list=PLPWllAhlkW2U29GK1Bo0u1Py-tgRbhFrl",
    "Fighting Demons/ Gym Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2X3mU7BrtU3BMfQLUeCDtCw&si=hN6BmaIlY2gHgtcM",
    "Japan/ Eve Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2UN1yhi4PeI5mWSI9Yp5JBx&si=hhQRqPzm9EDqxUZg",
}

Condition = threading.Condition()   
Queue = deque()                 
History = []                       
Next_Song = threading.Event()
Stop_Playing = threading.Event()
Song_Paused = False
Current_Backend = None
FF_Play_Proc = None
Current_Song_Title = None
Current_Song_File = None
Player_Thread = None

Back_FF_Play = shutil.which("ffplay") is not None
try:
    Back_Pygame = True
except Exception:
    Back_Pygame = False

def Clean_Plate():
    for f in glob.glob(os.path.join(Music_Cache_Directory, "song_*.*")):
        if os.path.abspath(f) != os.path.abspath(Current_Song_File or ""):
            try:
                os.remove(f)
            except Exception as e:
                pass

def Download(search):
    cached = glob.glob(os.path.join(Music_Cache_Directory, "song_*.*"))
    if len(cached) >= Cache_Limt:
        Clean_Plate()

    uid = str(int(time.time() * 1000))
    out = os.path.join(Music_Cache_Directory, f"song_{uid}.%(ext)s")
    opts = {
        "format": "bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio",
        "outtmpl": out,
        "quiet": True,
        "noplaylist": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{search}", download=True)
            if "entries" in info:
                entries = [e for e in info["entries"] if e]
                if not entries:
                    return None, None
                info = entries[0]
            ext   = info.get("ext", "m4a")
            title = info.get("title", search)
        return title, os.path.join(Music_Cache_Directory, f"song_{uid}.{ext}")
    except Exception as e:
        return None, None

def Stop(Process):
    h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, Process.pid)
    ctypes.windll.ntdll.NtSuspendProcess(h)
    ctypes.windll.kernel32.CloseHandle(h)

def Continue(Process):
    h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, Process.pid)
    ctypes.windll.ntdll.NtResumeProcess(h)
    ctypes.windll.kernel32.CloseHandle(h)

def FF_Play(path):
    global FF_Play_Proc, Current_Backend
    try:
        Current_Backend = "ffplay"
        FF_Play_Proc = subprocess.Popen(
            ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        while FF_Play_Proc.poll() is None:
            if Stop_Playing.is_set() or Next_Song.is_set():
                try:
                    FF_Play_Proc.terminate()
                except Exception:
                    pass
                break
            time.sleep(0.15)           
        return True
    except Exception as e:
        Current_Backend = None
        return False
    finally:
        FF_Play_Proc = None

def Pygame_Play(path):
    global Current_Backend
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        Current_Backend = "pygame"
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        clock = pygame.time.Clock()
        while True:
            if Stop_Playing.is_set() or Next_Song.is_set():
                pygame.mixer.music.stop()
                return True
            if not pygame.mixer.music.get_busy() and not Song_Paused:
                return True
            clock.tick(10)
    except Exception as e:
        Current_Backend = None
        return False

def Play_Music_File(path):
    if Back_FF_Play and FF_Play(path):
        return
    if Back_Pygame and Pygame_Play(path):
        return
    say("Sorry, I can't play audio right now")

def Play_File():
    global Current_Song_Title, Current_Song_File
    while not Stop_Playing.is_set():
        with Condition:
            while not Queue and not Stop_Playing.is_set():
                Condition.wait(timeout=0.5)
            if Stop_Playing.is_set():
                break
            search = Queue.popleft()
            History.append(search)

        Next_Song.clear()
        title, path = Download(search)
        if not path:
            continue

        Current_Song_Title, Current_Song_File = title, path
        say(f"Playing {title}")
        Play_Music_File(path)

    Current_Song_Title = Current_Song_File = None

def Enable_Player():
    global Player_Thread
    Stop_Playing.clear()
    if Player_Thread is None or not Player_Thread.is_alive():
        Player_Thread = threading.Thread(target=Play_File, daemon=True)
        Player_Thread.start()

def Play_Song(search):
    global Song_Paused
    Song_Paused = False
    with Condition:
        Queue.clear()
        Queue.append(search)
        Condition.notify()
    Next_Song.set()
    Enable_Player()

def Queue_Song(search):
    with Condition:
        Queue.append(search)
        Condition.notify()
    Enable_Player()

def Play_Playlist(searches):
    global Song_Paused
    Song_Paused = False
    with Condition:
        Queue.clear()
        Queue.extend(searches)
        Condition.notify()
    Next_Song.set()
    Enable_Player()

def Next():
    global Song_Paused
    Song_Paused = False
    Next_Song.set()
    say("Skipping")

def Previous():
    global Song_Paused
    Song_Paused = False
    with Condition:
        if len(History) < 2:
            say("No Song before this")
            return
        current = History.pop()
        previous = History.pop()
        Queue.appendleft(current)
        Queue.appendleft(previous)
        Condition.notify()
    Next_Song.set()
    say("Going back")


def Repeat():
    global Song_Paused
    Song_Paused = False
    with Condition:
        if not History:
            say("Nothing is playing")
            return
        Queue.appendleft(History[-1])
        Condition.notify()
    Next_Song.set()
    say("Repeating")


def Pause():
    global Song_Paused
    if Song_Paused:
        return
    if Current_Backend == "ffplay" and FF_Play_Proc:
        Stop(FF_Play_Proc)
    elif Current_Backend == "pygame" and Back_Pygame:
        pygame.mixer.music.pause()
    Song_Paused = True


def Resume():
    global Song_Paused
    if not Song_Paused:
        return
    if Current_Backend == "ffplay" and FF_Play_Proc:
        Resume(FF_Play_Proc)
    elif Current_Backend == "pygame" and Back_Pygame:
        pygame.mixer.music.unpause()
    Song_Paused = False


def Stop():
    global Song_Paused
    Song_Paused = False
    with Condition:
        Queue.clear()
    Next_Song.set()
    say("Stopping music")


def Stop_App():
    Stop_Playing.set()
    Next_Song.set()
    with Condition:
        Queue.clear()
        Condition.notify_all()
    if Back_Pygame and pygame.mixer.get_init():
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

def Now_Playing():
    return Current_Song_Title

def ShowQueue():
    with Condition:
        return list(Queue)

def Extract_Data(playlist_url):
    opts = {"quiet": True, "extract_flat": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        result = ydl.extract_info(playlist_url, download=False)
        songs = [f"Song-{e['title']}" for e in result.get("entries", [])
                 if e and e.get("title")]
    random.shuffle(songs)
    return songs


def Load_Playlists():
    if not os.path.exists(Playlist_File):
        return {}
    try:
        with open(Playlist_File) as f:
            return json.load(f)
    except Exception:
        return {}


def Live_Update_Playlist(force=False):
    data = Load_Playlists()
    for name, url in Saved_Profiles.items():
        if force or not data.get(name):
            try:
                data[name] = Extract_Data(url)
            except Exception as e:
                print(f"[Playlist] Failed to refresh {name}: {e}")
                data.setdefault(name, [])
    with open(Playlist_File, "w") as f:
        json.dump(data, f, indent=2)
    return data

def Play_Named_Playlist(playlist_name):
    playlists = Load_Playlists() or Live_Update_Playlist()

    if playlist_name in playlists:
        key = playlist_name
    else:
        name = (playlist_name or "").lower().strip()
        key, best = None, 0
        for k in Saved_Profiles:
            kl = k.lower()
            score = sum(2 for w in name.split() if w in kl)
            if name and name in kl:
                score += 5
            if score > best:
                best, key = score, k
        if not key or best == 0:
            key = next(iter(Saved_Profiles))
            say("Couldn't find that playlist, playing the default one.")

    songs = playlists.get(key) or []
    searches = [s.replace("Song-", "", 1).replace(" /music", "") for s in songs]
    if not searches:
        say("That playlist is empty")
        return

    say(f"Playing {key}")
    Play_Playlist(searches)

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

from collections import deque
from Backbone import say, Playlist_File, Music_Cache_Directory

# yt_dlp is imported lazily inside Download/Extract_Data — it is one of the
# heaviest imports in the whole project and was slowing boot down.

Cache_Limit = 5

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

# Prefetch: while a song plays, the next one in the queue downloads in the
# background, so playlist transitions are gapless instead of waiting 3-10s.
Prefetch_Lock = threading.Lock()
Prefetched = {}      # search -> (title, path)
Prefetching = set()  # searches currently downloading

Back_FF_Play = shutil.which("ffplay") is not None
Back_Pygame = True

def Clean_Plate():
    with Prefetch_Lock:
        protected = {os.path.abspath(p) for _, p in Prefetched.values()}
    if Current_Song_File:
        protected.add(os.path.abspath(Current_Song_File))
    for f in glob.glob(os.path.join(Music_Cache_Directory, "song_*.*")):
        if os.path.abspath(f) not in protected:
            try:
                os.remove(f)
            except Exception:
                pass

def Download(search):
    import yt_dlp

    cached = glob.glob(os.path.join(Music_Cache_Directory, "song_*.*"))
    if len(cached) >= Cache_Limit:
        Clean_Plate()

    uid = str(int(time.time() * 1000))
    out = os.path.join(Music_Cache_Directory, f"song_{uid}.%(ext)s")
    opts = {
        "format": "bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio",
        "outtmpl": out,
        "quiet": True,
        "noprogress": True,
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
    except Exception:
        return None, None

def _Prefetch_Worker(search):
    title, path = Download(search)
    with Prefetch_Lock:
        Prefetching.discard(search)
        if path:
            Prefetched[search] = (title, path)

def _Start_Prefetch(search):
    with Prefetch_Lock:
        if search in Prefetched or search in Prefetching:
            return
        Prefetching.add(search)
    threading.Thread(target=_Prefetch_Worker, args=(search,), daemon=True).start()

# Renamed from Stop/Continue: the old Stop(process) was silently overwritten by
# the public Stop() below, which made Pause/Resume crash with a TypeError.
def _Suspend_Process(Process):
    h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, Process.pid)
    ctypes.windll.ntdll.NtSuspendProcess(h)
    ctypes.windll.kernel32.CloseHandle(h)

def _Resume_Process(Process):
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
    except Exception:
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
    except Exception:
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
            if len(History) > 60:      # keep Previous() working without
                del History[:30]       # growing forever in long sessions
            upcoming = Queue[0] if Queue else None

        Next_Song.clear()

        with Prefetch_Lock:
            ready = Prefetched.pop(search, None)
        title, path = ready if ready else Download(search)
        if not path:
            continue

        if upcoming:
            _Start_Prefetch(upcoming)

        Current_Song_Title, Current_Song_File = title, path
        say(f"Playing {title}")
        Play_Music_File(path)

    Current_Song_Title = Current_Song_File = None

def Enable_Player():
    global Player_Thread
    Stop_Playing.clear()
    with Condition:                    # two callers can no longer both spawn a player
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
        ok = len(History) >= 2
        if ok:
            current = History.pop()
            previous = History.pop()
            Queue.appendleft(current)
            Queue.appendleft(previous)
            Condition.notify()
    # say() is slow (TTS) — never hold the player lock through it
    if not ok:
        say("No Song before this")
        return
    Next_Song.set()
    say("Going back")

def Repeat():
    global Song_Paused
    Song_Paused = False
    with Condition:
        ok = bool(History)
        if ok:
            Queue.appendleft(History[-1])
            Condition.notify()
    if not ok:
        say("Nothing is playing")
        return
    Next_Song.set()
    say("Repeating")

def Pause():
    global Song_Paused
    if Song_Paused:
        return
    if Current_Backend == "ffplay" and FF_Play_Proc:
        _Suspend_Process(FF_Play_Proc)
    elif Current_Backend == "pygame" and Back_Pygame:
        pygame.mixer.music.pause()
    Song_Paused = True

def Resume():
    global Song_Paused
    if not Song_Paused:
        return
    if Current_Backend == "ffplay" and FF_Play_Proc:
        _Resume_Process(FF_Play_Proc)      # was Resume(FF_Play_Proc): a self-call crash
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
    import yt_dlp

    opts = {"quiet": True, "noprogress": True, "extract_flat": True}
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

    # atomic write: a crash mid-save can no longer corrupt the playlist file
    tmp = Playlist_File + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, Playlist_File)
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
import yt_dlp
import pygame
import threading
import glob
import json
import os
import subprocess
import ctypes
import time
import numpy

from Backbone import say

# ── Cache folder ──────────────────────────────────────────────────────────────
CACHE_DIR      = "./Audio/Music_Cache"    # all song files land here
CACHE_MAX_SIZE = 5                  # clear folder when it reaches this many files
os.makedirs(CACHE_DIR, exist_ok=True)
# ─────────────────────────────────────────────────────────────────────────────

Saved_Profiles = {
    "White Girl Music": "https://www.youtube.com/playlist?list=PLPWllAhlkW2U29GK1Bo0u1Py-tgRbhFrl",
    "Fighting Demons/ Gym Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2X3mU7BrtU3BMfQLUeCDtCw&si=hN6BmaIlY2gHgtcM",
    "Japan/ Eve Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2UN1yhi4PeI5mWSI9Yp5JBx&si=hhQRqPzm9EDqxUZg",
    "Indie/ Malcolm Todd Playlist/ Yearner Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2WUZCnsagZwkK9E53FWlluy&si=A8Yi2y0jVeSvdywP",
}

Queue               = []
Played              = []
_current_file       = None
_current_title      = None
_paused             = False
_stop_flag          = threading.Event()
_skip_flag          = threading.Event()
Queue_lock          = threading.Lock()
Music_Player        = None
_ffplay_proc        = None
_active_backend     = None


File = "./Files/Music_Playlist.json"
Playlists = None

with open(File, "r+") as f:
    x = f.read()
    Playlists = json.loads(x)


# ── Cleanup ───────────────────────────────────────────────────────────────────
def Clean_Plate():
    """Remove all cached song files except the one currently playing."""
    for f in glob.glob(os.path.join(CACHE_DIR, "song_*.*")):
        if os.path.abspath(f) != os.path.abspath(_current_file or ""):
            try:
                os.remove(f)
                print(f"[Cache] Removed {f}")
            except Exception as e:
                print(f"[Cache] Could not remove {f}: {e}")
# ─────────────────────────────────────────────────────────────────────────────


def Download(search):
    # Clear old files if the cache folder has hit the limit
    cached = glob.glob(os.path.join(CACHE_DIR, "song_*.*"))
    if len(cached) >= CACHE_MAX_SIZE:
        print(f"[Cache] {len(cached)} files in folder — clearing before next download")
        Clean_Plate()

    unique_id    = str(int(time.time() * 1000))          # millisecond timestamp
    out_template = os.path.join(CACHE_DIR, f"song_{unique_id}.%(ext)s")

    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio',
        'outtmpl': out_template,
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{search}", download=True)
            if 'entries' in info:
                info = info['entries'][0]
            ext   = info.get('ext', 'm4a')
            title = info.get('title', search)
        return title, os.path.join(CACHE_DIR, f"song_{unique_id}.{ext}")
    except Exception as e:
        print(f"[Music] Download error: {e}")
        return None, None


def _suspend_process(proc):
    handle = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, proc.pid)
    ctypes.windll.ntdll.NtSuspendProcess(handle)
    ctypes.windll.kernel32.CloseHandle(handle)

def _resume_process(proc):
    handle = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, proc.pid)
    ctypes.windll.ntdll.NtResumeProcess(handle)
    ctypes.windll.kernel32.CloseHandle(handle)


def _play_file(filepath):
    global _ffplay_proc, _active_backend

    _active_backend = None

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.pre_init(48000, -16, 2, 4096)
            pygame.mixer.init()
            print(f"[DEBUG] pygame init: {pygame.mixer.get_init()}")

        pygame.mixer.music.load(filepath)
        print(f"[DEBUG] pygame load succeeded")
        pygame.mixer.music.play()
        print(f"[DEBUG] pygame play succeeded")
        _active_backend = "pygame"

        while True:
            if _stop_flag.is_set() or _skip_flag.is_set():
                pygame.mixer.music.stop()
                return
            if not pygame.mixer.music.get_busy() and not _paused:
                return
            pygame.time.Clock().tick(10)

    except:
        pass

    # pygame failed — fall back to ffplay
    _active_backend = "ffplay"
    _ffplay_proc = subprocess.Popen(
        ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', filepath],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    while _ffplay_proc.poll() is None:
        if _stop_flag.is_set() or _skip_flag.is_set():
            _ffplay_proc.terminate()
            _ffplay_proc = None
            return
        threading.Event().wait(0.2)

    _ffplay_proc = None


def Player_Loop():
    global _current_title, _current_file

    while not _stop_flag.is_set():
        with Queue_lock:
            if not Queue:
                # Wait for something to appear in the queue
                while not _stop_flag.is_set():
                    with Queue_lock:
                        if Queue:
                            search = Queue.pop(0)
                            break
                    threading.Event().wait(0.3)
                else:
                    break       # _stop_flag fired while waiting
            else:
                search = Queue.pop(0)

        title, filepath = Download(search)
        if not filepath:
            continue

        _current_title = title
        _current_file  = filepath

        with Queue_lock:
            Played.append(search)

        _skip_flag.clear()
        say(f"Playing {title}")
        _play_file(filepath)

    _current_title = None
    _current_file  = None
    if pygame.mixer.get_init():
        pygame.mixer.quit()


def MusicPlayer_Loop():
    global Music_Player
    if Music_Player is None or not Music_Player.is_alive():
        _stop_flag.clear()
        Music_Player = threading.Thread(target=Player_Loop, daemon=True)
        Music_Player.start()


def Play_Song(search):
    global _paused
    _paused = False
    _stop_flag.set()
    if Music_Player and Music_Player.is_alive():
        Music_Player.join(timeout=3)
    with Queue_lock:
        Queue.clear()
        Queue.append(search)
    MusicPlayer_Loop()

def Queue_Song(search):
    with Queue_lock:
        Queue.append(search)

def Play_Playlist(searches: list):
    global _paused
    _paused = False
    _stop_flag.set()
    if Music_Player and Music_Player.is_alive():
        Music_Player.join(timeout=3)
    with Queue_lock:
        Queue.clear()
        Queue.extend(searches)
    MusicPlayer_Loop()


def Pause():
    global _paused
    if not _paused:
        if _active_backend == "pygame":
            pygame.mixer.music.pause()
        elif _active_backend == "ffplay" and _ffplay_proc:
            _suspend_process(_ffplay_proc)
        _paused = True

def Resume():
    global _paused
    if _paused:
        if _active_backend == "pygame":
            pygame.mixer.music.unpause()
        elif _active_backend == "ffplay" and _ffplay_proc:
            _resume_process(_ffplay_proc)
        _paused = False


def Skip():
    global _paused
    _paused = False
    print("[DEBUG] Skip() called")
    print(f"[DEBUG] Queue before skip: {Queue}")
    print(f"[DEBUG] Played before skip: {Played}")
    _skip_flag.set()
    say("Skipping")

def Previous():
    global _paused
    _paused = False
    print("[DEBUG] Previous() called")
    print(f"[DEBUG] Queue before: {Queue}")
    print(f"[DEBUG] Played before: {Played}")
    with Queue_lock:
        if len(Played) < 2:
            say("Nothing before this")
            return
        current  = Played[-1]
        previous = Played[-2]
        Played.pop()
        Played.pop()
        Queue.insert(0, current)
        Queue.insert(0, previous)
    print(f"[DEBUG] Queue after: {Queue}")
    print(f"[DEBUG] Played after: {Played}")
    _skip_flag.set()
    say("Going back")

def Stop():
    global _paused
    _paused = False
    _stop_flag.set()
    _skip_flag.set()
    with Queue_lock:
        Queue.clear()
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()
    say("Stopping music")

def Now_Playing():
    return _current_title

def ShowQueue():
    with Queue_lock:
        if not Queue:
            say("Queue is empty")
            return []
        return list(Queue)


def Extract_Data(playlist_url):
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(playlist_url, download=False)
        Songs = numpy.array([f"Song-{entry['title']}" for entry in result['entries']])
        numpy.random.shuffle(Songs)
        return numpy.array(Songs).tolist()

def Live_Update_Playlist():
    with open(File, "r+") as f:
        x = f.read()
        Playlists = json.loads(x)
        for i in Playlists.keys():
            Playlists[i] = Extract_Data(Saved_Profiles[i])
        with open(File, "w+") as f:
            json.dump(Playlists, f, indent=2)

def Play_Named_Playlist(playlist_name):
    """Play a playlist by its exact name as returned by the LLM."""
    with open(File, "r") as f:
        Playlists = json.load(f)

    if playlist_name in Playlists:
        matched_key = playlist_name
    else:
        playlist_name_lower = playlist_name.lower().strip()
        matched_key = None
        best_score  = 0

        for key in Saved_Profiles:
            key_lower = key.lower()
            score = sum(2 for word in playlist_name_lower.split() if word in key_lower)
            if playlist_name_lower in key_lower:
                score += 5
            if score > best_score:
                best_score  = score
                matched_key = key

        if not matched_key or best_score == 0:
            matched_key = next(iter(Saved_Profiles))
            say("Couldn't find that playlist, playing the default one.")

    songs = Playlists[matched_key]
    searches = [s.replace(" /music", "").replace("Song-", "", 1) for s in songs]

    say(f"Playing {matched_key}")
    Play_Playlist(searches)
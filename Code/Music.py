import yt_dlp
import pygame
import threading
import glob
import time
import os
import subprocess
import ctypes

from Backbone import say

Queue          = []
Played        = []
_current_file   = None
_current_title  = None
_paused         = False
_stop_flag      = threading.Event()
_skip_flag      = threading.Event()
Queue_lock     = threading.Lock()
Music_Player  = None
_ffplay_proc    = None


Main_Playlist = [
    "Mac by malcolm todd",
    "Aiaia",
    "roommates by malcolm todd",
    "Art house by malcolm todd",
    "lovebird by malcolm todd",
    "Accutane by malcolm todd",
    "Bounce by rema",
    "kilby girl by backseat lovers"
]

def Clean_Plate():
    for f in glob.glob("current_song.*"):
        try:
            os.remove(f)
        except:
            pass

def Download(search):
    Clean_Plate()

    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio[ext=opus]/bestaudio[ext=webm]/bestaudio',
        'outtmpl': 'current_song.%(ext)s',
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch1:{search}", download=True)
            if 'entries' in info:
                info = info['entries'][0]
            ext   = info.get('ext', 'm4a')
            title = info.get('title', search)
        return title, f"current_song.{ext}"
    except Exception as e:
        print(f"[Music] Download error: {e}")
        return None, None

def _suspend_process(proc):
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(0x1F0FFF, False, proc.pid)
    kernel32.SuspendThread(handle)
    kernel32.CloseHandle(handle)

def _resume_process(proc):
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(0x1F0FFF, False, proc.pid)
    kernel32.ResumeThread(handle)
    kernel32.CloseHandle(handle)

def _play_file(filepath):
    global _ffplay_proc

    _skip_flag.clear()

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.pre_init(48000, -16, 2, 4096)
            pygame.mixer.init()

        pygame.mixer.music.load(filepath)
        pygame.mixer.music.play()

        while True:
            if _stop_flag.is_set() or _skip_flag.is_set():
                pygame.mixer.music.stop()
                return
            if not pygame.mixer.music.get_busy() and not _paused:
                return
            pygame.time.Clock().tick(10)

    except :
        pass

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
                break   
            search = Queue.pop(0)

        title, filepath = Download(search)
        if not filepath:
            continue

        _current_title = title
        _current_file  = filepath

        with Queue_lock:
            Played.append(search)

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
        if pygame.mixer.get_init():
            pygame.mixer.music.pause()
        elif _ffplay_proc:
            _suspend_process(_ffplay_proc)
        _paused = True
        say("Paused")


def Resume():
    global _paused
    if _paused:
        if pygame.mixer.get_init():
            pygame.mixer.music.unpause()
        elif _ffplay_proc:
            _resume_process(_ffplay_proc)
        _paused = False
        say("Resuming")

def Skip():
    global _paused
    _paused = False
    _skip_flag.set()
    say("Skipping")


def Previous():
    global _paused
    _paused = False
    with Queue_lock:
        if len(Played) < 2:
            say("Nothing before this")
            return
        previous = Played[-2]
        Played.pop()
        Queue.insert(0, previous)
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

def Deafult_Playlist():
    Play_Playlist(Main_Playlist)

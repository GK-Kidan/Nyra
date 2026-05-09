import yt_dlp
import pygame
import threading

from Backbone import say

Playback_Thread = None

def Playback_Loop():
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)

def Play_Song(Search):
    print(Search)
    t = threading.Thread(target=Play, args=(Search,), daemon=True)
    t.start()

def Play(Search):
    ydl_opts = {
    'format': 'bestaudio/best',
    'outtmpl': 'current_song.%(ext)s',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
    }],
    'quiet': True,
    'extractor_args': {'youtube': {'js_runtimes': ['nodejs']}},
}

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([f"ytsearch1:{Search}"])

    say(f"Playing {Search}")

    pygame.mixer.init()
    pygame.mixer.music.load("current_song.mp3")
    pygame.mixer.music.play()

    Playback_Thread = threading.Thread(target=Playback_Loop, daemon=True)
    Playback_Thread.start()
    Playback_Thread.join()


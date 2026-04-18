import spotipy
import pyautogui
import time
import webbrowser
import os

Name_Spot = "Nyra"
ID_Spot = os.getenv("Spotify_ID")
Secret_Spot = os.getenv("Spotify_Secret")
URL_Spot = "https://google.com/callback/"

obj = spotipy.SpotifyOAuth(ID_Spot, Secret_Spot, URL_Spot)
token_dict = obj.get_access_token()
token = token_dict['access_token']
spotifyObj = spotipy.Spotify(auth=token)
user_name = spotifyObj.current_user()

#Playing Music
def Play_Song(Search):
    results = spotifyObj.search(Search, 1, 0, "track")
    songs_dict = results['tracks']
    song_items = songs_dict['items']
    song = song_items[0]['external_urls']['spotify']

    pyautogui.press("pause")
    time.sleep(1)
    webbrowser.open(song, new=2)
    pyautogui.press("play")

    return (f"Playing {Search}")

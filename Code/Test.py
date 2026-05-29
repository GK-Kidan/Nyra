import json
import yt_dlp
import numpy

Saved_Profiles = {
    "White Girl Music": "https://www.youtube.com/playlist?list=PLPWllAhlkW2U29GK1Bo0u1Py-tgRbhFrl",
    "Fighting Demons/ Gym Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2X3mU7BrtU3BMfQLUeCDtCw&si=hN6BmaIlY2gHgtcM",
    "Japan/ Eve Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2UN1yhi4PeI5mWSI9Yp5JBx&si=hhQRqPzm9EDqxUZg",
    "Indie/ Malcolm Todd Playlist/ Yearner Playlist": "https://youtube.com/playlist?list=PLPWllAhlkW2WUZCnsagZwkK9E53FWlluy&si=A8Yi2y0jVeSvdywP",
}
        
def Extract_Data(playlist_url):
    ydl_opts = {
        'quiet': True,
        'extract_flat': True, 
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(playlist_url, download=False)
        Songs = numpy.array([f"Song-{entry['title']} /music" for entry in result['entries']])
        numpy.random.shuffle(Songs)
        return numpy.array(Songs).tolist()

def Live_Update_Playlist():
    File = "./Files/Music_Playlist.json"

    with open(File, "r+") as f:
        x = f.read()
        Playlists = json.loads(x)   
        print(Playlists)
        Playlists_Keys = Playlists.keys()
        print(Playlists_Keys)

        for i in Playlists_Keys:
            Playlists[i] = Extract_Data(Saved_Profiles[i])

        with open(File, "w+") as f:
            json.dump(Playlists, f, indent=2)

Live_Update_Playlist()
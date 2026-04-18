import json
import os
from Backbone import say, Voice_Input

Storage = "C:/Users/GKTit/Documents/Nyra/Prototype_3/Files/Notes.json"

def New_Note(Data):
    # New Packet Note
    Packet = {
        Data[0]: {
            "_Note": Data[1]
        }
    }

    # Load existing notes
    if os.path.exists(Storage):
        with open(Storage, "r") as f:
            content = f.read().strip()
            Notes = json.loads(content) if content else {}
    else:
        Notes = {}

    # Update note
    Notes.update(Packet)

    # Rewrite JSON
    with open(Storage, "w") as f:
        json.dump(Notes, f, indent=2)

def Delete_Note(Heading):
    #Opens existing notes
    with open(Storage, "w+") as f:
        f = json.load(f)

        #Checks if note already exists
        if Heading in f.keys():
            try:
                Data = (f[Heading])["_Note"]
                say(f"is {Data} your intended note")

                #Checks if this is the correct note
                if Voice_Input() == "yes":
                    #Deletes note
                    f = f.pop(Heading)
                else:
                    return
            except:
                return("File not found")
        else:
            return ("File not found")

def Read_Note(Heading):
    #Opens the file
    with open(Storage, "r+") as f:
        f = json.load(f)

        #Tries to find existing
        if Heading in f.keys():
            try:
                Data = (f[Heading])["_Note"]
                return (Data)
            except:
                return ("File not found")
        else:
             return ("File not found")

#Sends a compilation of every note
def All_Notes():
    with open(Storage, "r+") as f:
        f = json.load(f)
        return f

        #(f[i]["_Note"]) returns the primary note

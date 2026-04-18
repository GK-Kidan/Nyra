import json
import os

Commands_File = "../Files/Commands.json"
Core_File =  "../Files/Core.json"
Permissions_File = "../Files/Permissions.json"
Voice_Macros_File = "../Files/Voice_Macros.json"

def Commands():
    with open(Commands_File, "w+") as F:
        File = {
            "Admin": ["admin", "settings", "modifications"],
            "Note_R": ["read me a note", "give me a note"],
            "Note_W": ["write me a note", "take this note"],
            "Note_D": ["delete a note", "remove a note"],
            "Calculate": ["calculate", "calculator"],
            "Calc_Basic": ["subtract", "minus", "add", "plus", "multiply", "times", "divide",
                           "divided", "x", "+", "-", "/"],
            "Calc_Single": ["root", "cube", "square"],
            "Calc_To": ["power"],
            "Calc_Perc": ["percent"],
            "Next_Song": ["next song"],
            "Prev_Song": ["last song", "previous song"],
            "Repeat_Song": ["repeat song", "restart song", "replay song"],
            "Volume_Up": ["raise volume", "increase volume"],
            "Volume_Down": ["reduce volume", "decrease volume"],
            "Volume_Up(OBS)": ["pump it up"],
            "Volume_Down(OBS)": ["turn it down", "tone it down"],
            "Mute": ["mute", "silence", "quiet"],
            "Timer": ["what timers are running"],
            "Power_Off": ["turn off computer", "activate shutdown", "system shutdown"],
            "Query": ["google", "query"],
            "Ask_Time": ["tell time", "tell the time", "what is the time",
                         "what's the time", "time"],
            "Weather": ["what's the weather like", "weather"],
            "Reminder_A": ["add a reminder"],
            "Reminder_C": ["check a reminder"],
            "Reminder_D": ["delete a reminder"]
        }
        json.dump(File, F)

def Core_Data():
    with open(Core_File, "w+") as F:
        File = {
            "User": "User"
        }
        json.dump(File, F)

def Voice_Macros(Macro,Command):
    with open(Voice_Macros_File, "a+") as F:
        Packet = {
            Macro: Command
        }

    # Load existing notes
    if os.path.exists(Voice_Macros_File):
        with open(Voice_Macros_File, "r") as f:
            content = f.read().strip()
            Content = json.loads(content) if content else {}
    else:
        Content = {}

    # Update note
    Content.update(Packet)

    # Rewrite JSON
    with open(Voice_Macros_File, "w") as f:
        json.dump(Content, f, indent=2)

def Permissions():
    with open(Permissions_File, "w+") as F:
        Json_Dump = {
            "Start_Up": False,
            "Location_Permission": True,
            "File_Usage_Permission": True,
            "Mic_Usage_Permission": True
        }
        json.dump(Json_Dump, F)


def Data_Initilise():
    Commands()
    Core_Data()
    Permissions()

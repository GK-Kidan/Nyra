from Backbone import *
from Filter_Set import _filter
from Google_Search import Google_query

import Timer
import Notes
import Reminder
import pyautogui
import AppOpener
import Power_Control
import Media_Control

from Calculator import Calculator

def Speech(Phrase):
    P = Phrase.split()

    # Google Query
    if "google" in P:
        print("Works")
        return "Google"

    # Timer
    elif "timer" in Phrase:
        return "Timer"

    elif Phrase == "Timers":
        return "Get_Timers"

    # Volume Control
    elif Phrase == "mute":
        return "Mute"

    elif "volume" in P:
        return "Volume_Control"

    elif Phrase in Commands["Volume_Up(OBS)"] or Commands["Volume_Down(OBS)"]:
        return "Volume_Control"

    # Note Taking
    elif Phrase in Commands["Note_R"] or Commands["Note_D"] or Commands["Note_W"]:
        return "Notes"

    # Media Control
    elif Phrase == "music":
        return "Pause"

    elif Phrase in Commands["Next_Song"]:
        return "Next_Song"

    elif Phrase in Commands["Prev_Song"]:
        return "Prev_Song"

    elif Phrase in Commands["Repeat_Song"]:
        return "Repeat_Song"

    # Playing Music
    elif P[0] == "play":
        return "Music_Playing"

    # Turning PC off
    elif Phrase in Commands["Power_Off"]:
        return "PC_Off"

    # Telling Time
    elif Phrase in Commands["Ask_Time"]:
        return "Time"

    # Weather
    elif Phrase in Commands["Weather"]:
        return "Weather"

    # Calculator
    elif P[0] in Commands["Calculate"]:
        return "Calculator"

    #Checking Reminders
    elif Phrase in Commands["Reminder_C"] or "check reminder" in Phrase:
        return "Reminder_Check"

    #Adding Reminders
    elif Phrase in Commands["Reminder_A"]:
        return "Reminder_Add"

    #Deleting Reminders
    elif Phrase in Commands["Reminder_D"]:
        return "Reminder_Delete"

    else:
        say("Please, could you say that again?")

def Extract_Macros(Name=None):
    if Name == None:
       with open(Voice_Macros_File, "r+") as f:
           File = json.load(f)
           return File.keys()
    else:
        with open(Voice_Macros_File, "r+") as f:
            File = json.load(f)
            if Name in File.keys():
                return File[Name]
            else:
                say("No Such Macro")
                return

def Nyra():
    say(f"Hey {User}")

    Macros = Extract_Macros()

    Phrase = None

    if Mic == True:
        Phrase = Voice_Input()
    else:
        say("Missing permission, Can not use microphone")
        Phrase = input("Input: ")

    P = Phrase.split()
    if Phrase in Macros:
        Phrase = Extract_Macros(Phrase)

    Token = Speech(Phrase)

    match Token:
        # Web Scrapping
        case "Google":
            say(Google_query(Phrase))
            return

        #Power Control
        case "PC_Off":
            Power_Control.Power_Control(Phrase)
            return

        # Timer
        case "Timer":
            Timer.add_timer(Phrase)
            return

        # Notes
        case "Notes":
            if File:
                Notes.Noting(Voice_Input())
                return
            else:
                say("Missing permission, Can not use files")
                return

        # Media Control
        case "Mute":
            volume.SetMasterVolumeLevelScalar(0, None)
            return

        case "Volume_Control":
            Media_Control.Volume_Control(Phrase)
            return

        case "Pause":
            pyautogui.press("playpause")
            return

        case "Next_Song":
            pyautogui.press("nexttrack")
            return

        case "Prev_Song":
            pyautogui.press("prevtrack")
            pyautogui.press("prevtrack")
            return

        case "Repeat_Song":
            pyautogui.press("prevtrack")
            return

        # Time Telling
        case "Time":
            TheTime()
            return

        # Calculator
        case "Calculator":
            say(Calculator(Phrase))
            return

        case "Get_Timers":
            Timer.check_timers(Phrase)
            return

        case "Reminder_Check":
            if File:
                Reminder.check_reminder(Phrase)
                return
            else:
                say("Missing permission, Can not use files")
                return

        case "Reminder_Add":
            if File:
                Reminder.add_reminder(Phrase)
                return
            else:
                say("Missing permission, Can not use files")
                return

        case "Reminder_Delete":
            if File:
                Reminder.delete_reminder(Phrase)
                return
            else:
                say("Missing permission, Can not use files")
                return

        # UI Navigation
        # Reminder
        case "UI_Navigation":
            App = (_filter(Key="_UI", Code=(Phrase.lower()))).split
            if App[0] == "open":
                AppOpener.open(App[1],match_closest=True)
            elif App[0] == "close":
                AppOpener.close(App[1],match_closest=True)
            return

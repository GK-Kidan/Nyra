from Backbone import *
from Filter_Set import _filter
from Google_Search import Google_query

import Timer
import Notes
import Reminder
import Language_Model as LLM
import pyautogui
import AppOpener
import Power_Control
import Media_Control
import Music
import Weather

from Calculator import Calculator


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
    Macros = Extract_Macros()

    Phrase = Voice_Input()

    if Phrase in Macros:
        Phrase = Extract_Macros(Phrase)

    # Language Model Classifies relative to current tokens
    Token = LLM.Classify(Phrase)
    
    if Token == "LLM":
        Reevaluate = LLM.Chat(Phrase)
        Token = LLM.Classify(Reevaluate)

    print(Token)

    # Match the token the function
    match Token:
        # Web Scraping
        case "Google":
            Google_query(LLM.Extract("google", Phrase))
            return

        # Power Control
        case "Power_Off":
            Power_Control.Power_Control(LLM.Extract("power_control", Phrase))
            return

        # Timer
        case "Timer":
            Timer.add_timer(LLM.Extract("timer", Phrase))
            return

        # Notes
        case "Notes_Add":
            Notes.Noting(Voice_Input())
            
        case "Notes_Check":
            Notes.Noting(Voice_Input())
            
        case "Notes_Delete":
            Notes.Noting(Voice_Input())

        # Media Control
        case "Mute":
            volume.SetMasterVolumeLevelScalar(0, None)
            return

        case "Volume_Control":
            Media_Control.Volume_Control(LLM.Extract("volume", Phrase))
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

        # Playing Music
        case "Music_Playing":
            Music.Play_Song(_filter("_music",Phrase))
            return
        
        case "Playlist":
            descriptor = LLM.Extract("playlist", Phrase)
            Music.Play_Named_Playlist(descriptor)
            return

        # Time Telling
        case "Ask_Time":
            TheTime()
            return

        # Weather
        case "Weather":
            Weather._Run(LLM.Extract("weather", Phrase))
            return

        # Calculator
        case "Calculator":
            say(Calculator(LLM.Extract("calculator", Phrase)))
            return

        case "Get_Timers":
            Timer.check_timers(Phrase)
            return

        case "Reminder_Check":
            Reminder._Run("Check",Phrase)

        case "Reminder_Add":
            Reminder._Run("Add")

        case "Reminder_Delete":
            Reminder._Run("Delete")

        # UI Navigation
        case "UI_Navigation":
            App = LLM.Extract("UI_Nav", Phrase)
            AppOpener.open(App, match_closest=True)
            return

        # LLM Fallback
        case "LLM":
            say(LLM.Chat(Phrase))
            return

        # Clear LLM history
        case "LLM_Clear":
            LLM.Clear_History()
            say("Got it, starting fresh")
            return

        # Safety net
        case _:
            say(LLM.Chat(Phrase))
            return
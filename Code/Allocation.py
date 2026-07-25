import Timer
import Notes
import Reminder
import pyautogui
import AppOpener
import Power_Control
import Music
import Weather
import Calculator

import Language_Model as LLM
import Backbone as Core
import Google_Search as Google
import Media_Control as Media

# Works on identifying the function requested from the data
def Nyra():
    # Extract Input
    Phrase = Core.Voice_Input()

    # Language Model assigns a token
    Token = LLM.Classify(Phrase)
    print(Token)
    
    # Deploys a program relative to the given token and phrase
    Dispatch(Token, Phrase)

# Dispatches a function given the token and phrase
def Dispatch(Token, Phrase):
    # Match the token the function
    match Token:
        # Web Scraping
        case "Google":
            Google.Google_query(LLM.Extract("google", Phrase))
            return

        # Power Control
        case "Power_Off":
            Power_Control.Power_Control(LLM.Extract("power_control", Phrase))
            return

        # Timer
        case "Timer":
            Data = LLM.Extract("timer", Phrase)
            Timer.add_timer(Data)
            return
        
        case "Get_Timers":
            Timer.check_timers(Phrase)
            return

        # Notes
        case "Notes_Add":
            Notes.Noting(Core.Voice_Input())
            
        case "Notes_Check":
            Notes.Noting(Core.Voice_Input())
            
        case "Notes_Delete":
            Notes.Noting(Core.Voice_Input())

        # Media Control
        case "Mute":
            Core.volume.SetMasterVolumeLevelScalar(0, None)
            return

        case "Volume_Control":
            Media.Volume_Control(LLM.Extract("volume", Phrase))
            return

        case "Pause":
            Music.Pause()
            pyautogui.press("playpause")
            return
        
        case "Resume":
            Music.Resume()
            pyautogui.press("playpause")
            return

        case "Next_Song":
            Music.Next()
            pyautogui.press("nexttrack")
            return

        case "Prev_Song":
            Music.Previous()
            pyautogui.press("prevtrack")
            pyautogui.press("prevtrack")
            return

        case "Repeat_Song":
            Music.Repeat()
            pyautogui.press("prevtrack")
            return

        # Playing Music
        case "Music_Playing":
            Music.Play_Song(Core.Filter("_music",Phrase))
            return
        
        case "Playlist":
            descriptor = LLM.Extract("playlist", Phrase)
            Music.Play_Named_Playlist(descriptor)
            return

        # Time Telling
        case "Ask_Time":
            Core.TheTime()
            return

        # Weather
        case "Weather":
            Weather._Run(LLM.Extract("weather", Phrase))
            return

        # Calculator
        case "Calculator":
            Core.say(Calculator(LLM.Extract("calculator", Phrase)))
            return

        # Reminders
        case "Reminder_Check":
            Reminder.Process("Check",Phrase)

        case "Reminder_Add":
            Reminder.Process("Add")

        case "Reminder_Delete":
            Reminder.Process("Delete")

        # UI Navigation
        case "UI_Navigation":
            App = LLM.Extract("UI_Nav", Phrase)
            AppOpener.open(App, match_closest=True)
            return

        # LLM Fallback
        case "LLM":
            Core.say(LLM.Chat(Phrase))
            return

        # Clear LLM history
        case "LLM_Clear":
            LLM.Clear_History()
            Core.say("Got it, starting fresh")
            return

        # Safety net
        case _:
            Core.say(LLM.Chat(Phrase))
            return

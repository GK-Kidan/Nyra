import AppOpener

import Timer
import Notes
import Reminder
import Power_Control
import Music
import Weather
import Calculator

import Language_Model as LLM
import Backbone as Core
import Google_Search as Google
import Media_Control as Media

# pyautogui is imported lazily on first media-key press — it's a slow import
# and most sessions never need it before the first command.
def _Press(key, times=1):
    import pyautogui
    for _ in range(times):
        pyautogui.press(key)

# Works on identifying the function requested from the data
def Nyra():
    # Extract Input
    Phrase = Core.Voice_Input()
    if not Phrase:                      # silence / failed transcription no longer
        Core.say("I didn't catch that") # crashes Classify with a None phrase
        return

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

        case "Power_Abort":
            Power_Control.Abort()
            return

        # Timer
        case "Timer":
            Timer.add_timer(LLM.Extract("timer", Phrase))
            return

        case "Get_Timers":
            Core.say(Timer.check_timers(Phrase))   # result was computed but never spoken
            return

        # Notes — now passes the required mode key, and reuses the spoken phrase
        case "Notes_Add":
            Notes.Noting(Phrase, "_Add")
            return

        case "Notes_Check":
            Notes.Noting(Phrase, "_Check")
            return

        case "Notes_Delete":
            Notes.Noting(Phrase, "_Delete")
            return

        # Media Control
        case "Mute":
            Media.Mute()                # Core.volume never existed — this crashed
            return

        case "Volume_Control":
            Media.Volume_Control(LLM.Extract("volume", Phrase))
            return

        case "Pause":
            Music.Pause()
            _Press("playpause")
            return

        case "Resume":
            Music.Resume()
            _Press("playpause")
            return

        case "Next_Song":
            Music.Next()
            _Press("nexttrack")
            return

        case "Prev_Song":
            Music.Previous()
            _Press("prevtrack", 2)
            return

        case "Repeat_Song":
            Music.Repeat()
            _Press("prevtrack")
            return

        # Playing Music
        case "Music_Playing":
            Music.Play_Song(Core.Filter("_music", Phrase))
            return

        case "Music_Stop":
            Music.Stop()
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

        # Calculator — Calculator is the module; the function inside it must be called
        case "Calculator":
            Core.say(Calculator.Calculator(LLM.Extract("calculator", Phrase)))
            return

        # Reminders — the phrase is passed through, so a fully-specified command
        # ("remind me in 5 minutes to check the oven") skips the question flow
        case "Reminder_Check":
            Reminder.Process("Check", Phrase)
            return

        case "Reminder_Add":
            Reminder.Process("Add", Phrase)
            return

        case "Reminder_Delete":
            Reminder.Process("Delete", Phrase)
            return

        # UI Navigation
        case "UI_Navigation":
            App = LLM.Extract("UI_Nav", Phrase)
            if not App:
                Core.say("Which application?")
                return
            try:
                if "close" in Phrase:
                    AppOpener.close(App, match_closest=True, output=False)
                else:
                    AppOpener.open(App, match_closest=True, output=False)
            except Exception as e:
                print(f"[UI_Nav] {e}")
                Core.say(f"I couldn't manage {App}")
            return

        # Clear LLM history
        case "LLM_Clear":
            LLM.Clear_History()
            Core.say("Got it, starting fresh")
            return

        # LLM Fallback
        case "LLM":
            Core.say(LLM.Chat(Phrase))
            return

        # Safety net
        case _:
            Core.say(LLM.Chat(Phrase))
            return
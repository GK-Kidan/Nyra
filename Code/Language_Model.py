import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"

_history = []
MAX_HISTORY = 100

SYSTEM_PROMPT = """You are Nyra, a personal AI assistant. You are helpful, concise, warm and conversational.
You are running on a Windows PC and integrated with the user's system.
You can control timers, reminders, music, volume, notes and the weather among other things.
Keep responses short and inviting — you are being converted to speech, so avoid bullet points,
markdown, or long lists. Respond in plain conversational sentences."""

INTENT_PROMPT = """You are classifying a voice command into one of these intents:
    Google, Timer, Get_Timers, Mute, Volume_Control, Notes_Add, Notes_Check, Notes_Delete, Pause, Next_Song,
    Prev_Song, Repeat_Song, Music_Playing, PC_Off, Time, Weather, Calculator,
    Reminder_Check, Reminder_Add, Reminder_Delete, UI_Navigation

    Reply with ONLY the intent label, nothing else.
    If unsure or it is a general question, reply: LLM

    Command: """

EXTRACT_PROMPTS = {
    "notes_header":     "Extract only the header or name or title  of the note. Reply with nothing else. Phrase:",
    "notes_content":    "Extract only the content of the note. Reply with nothing else. Phrase:",
    "UI_Nav":           "Extract only the application name. Reply with nothing else. Phrase: ",
    "power_control":    "Extract only the time duration from this phrase, for example 10 minutes or 2 hours 30 seconds, if none is present return an empty string. Reply with nothing else. Phrase: ",
    "google":           "Extract only the user specified question. Reply with nothing else. Phrase: ",
    "calculator":       "Extract only the mathematical expression from this phrase as plain numbers and operators, spacing between numbers and operators by a single space. Reply with nothing else. Phrase: ",
    "timer":            "Extract only the time duration from this phrase, for example 10 minutes or 2 hours 30 seconds. Reply with nothing else. Phrase: ",
    "reminder":         "Extract the time and reminder content from this phrase as JSON with keys time and note. Reply with nothing else. Phrase: ",
    "volume":           "Extract only the volume percentage or direction up or down from this phrase. Reply with nothing else. Phrase: ",
    "weather":          "Extract only the city or location from this phrase, if none return an empty string. Reply with nothing else. Phrase: ",
    "music":            "Extract only the song or/and artist name from this phrase. Reply with nothing else. Phrase: ",
}

def _call(messages, max_tokens=300):
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": 0.7
            }
        })
        return response.json()["message"]["content"].strip()
    except requests.exceptions.ConnectionError:
        return "Sorry, I can not reach my brain right now. Make sure Ollama is running."
    except Exception as e:
        return f"Something went wrong: {str(e)}"

def Chat(Phrase):
    global _history

    _history.append({"role": "user", "content": Phrase})

    if len(_history) > MAX_HISTORY:
        _history = _history[-MAX_HISTORY:]

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + _history

    Reply = _call(messages, max_tokens=300)

    _history.append({"role": "assistant", "content": Reply})

    return Reply

def Classify(Phrase):
    messages = [{"role": "user", "content": INTENT_PROMPT + Phrase}]
    return _call(messages, max_tokens=10)

def Extract(Task, Phrase):
    if Task not in EXTRACT_PROMPTS:
        return Phrase
    messages = [{"role": "user", "content": EXTRACT_PROMPTS[Task] + Phrase}]
    return _call(messages, max_tokens=50)

def Clear_History():
    global _history
    _history = []



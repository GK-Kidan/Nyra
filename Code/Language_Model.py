import requests

OLLAMA_URL  = "http://localhost:11434/api/chat"
MODEL       = "llama3.2"
KEEP_ALIVE  = "30m"       # keep the model loaded between commands — kills the
                          # multi-second reload Ollama does after 5 idle minutes

# One session = connection reuse on every call instead of a new TCP handshake
_Session    = requests.Session()

_history    = []
MAX_HISTORY = 10          # long-term context is handled elsewhere; keep this small

SYSTEM_PROMPT = """You are Nyra, a personal AI assistant. You are helpful, concise, warm and conversational.
You are running on a Windows PC and integrated with the user's system.
You can control timers, reminders, music, volume, notes, the weather, serve as a calculator, google stuff, Turn off the system.
Keep responses short — you are being converted to speech, so avoid bullet points,
markdown, or long lists. Respond in plain conversational sentences.

Keep away from following a reply with additional offers to help"""

INTENT_PROMPT = """You are classifying a voice command into exactly one of these intents:
    Google, Timer, Get_Timers, Mute, Volume_Control, Notes_Add, Notes_Check, Notes_Delete,
    Pause, Resume, Next_Song, Prev_Song, Repeat_Song, Music_Playing, Music_Stop, Playlist,
    Power_Off, Power_Abort, Ask_Time, Weather, Calculator, Reminder_Check, Reminder_Add,
    Reminder_Delete, UI_Navigation, LLM_Clear

Guidance (examples, not an exhaustive list):
    Notes_Add      : "write me a note", "take this note"
    Notes_Check    : "read me a note", "give me a note"
    Notes_Delete   : "delete a note", "remove a note"
    Calculator     : "calculate", "what's 12 times 7", "square root of 81"
    Next_Song      : "next song", "skip"
    Prev_Song      : "last song", "previous song"
    Repeat_Song    : "repeat song", "restart song", "replay song"
    Volume_Control : "raise volume", "turn it down", "set volume to 40", "pump it up"
    Mute           : "mute", "silence", "quiet"
    Get_Timers     : "what timers are running"
    Timer          : "set a timer for 5 minutes"
    Power_Off      : "turn off computer", "shut down", "system shutdown"
    Power_Abort    : "cancel the shutdown", "abort the shutdown", "don't turn off"
    Google         : "google", "search for"
    Ask_Time       : "what's the time", "tell me the time"
    Weather        : "what's the weather like"
    Reminder_Add   : "add a reminder", "remind me to"
    Reminder_Check : "check my reminders"
    Reminder_Delete: "delete a reminder"
    Music_Playing  : "play", "put on"
    Music_Stop     : "stop the music", "stop playing"
    Playlist       : "play my", "put on a playlist", "shuffle", "play the ... playlist"
    UI_Navigation  : "open", "launch", "close" (an application)
    LLM_Clear      : "clear history", "start over", "forget this conversation"

Reply with ONLY the intent label, nothing else.
If it is a general question or none of the above fit, reply: LLM

Command: """

EXTRACT_PROMPTS = {
    "reminder_name":    "Extract only the reminder name or label from this phrase, or return an empty string if none. Reply with nothing else. Phrase: ",
    "notes_header":     "Extract only the header or name or title  of the note. Reply with nothing else. Phrase:",
    "notes_content":    "Extract only the content of the note. Reply with nothing else. Phrase:",
    "UI_Nav":           "Extract only the application name. Reply with nothing else. Phrase: ",
    "power_control":    "Extract only the time duration from this phrase, for example 10 minutes or 2 hours 30 seconds, if none is present return an empty string. Reply with nothing else. Phrase: ",
    "google":           "Extract only the user specified question. Reply with nothing else. Phrase: ",
    "calculator":       "Extract the mathematical expression from this phrase and write it using only numbers and symbols (use * for multiply, / for divide, + for add, - for subtract, ** for power, sqrt() for square root). Reply with nothing else. Phrase: ",
    "timer":            "Extract only the time duration from this phrase, for example 10 minutes or 2 hours 30 seconds. Reply with nothing else. Phrase: ",
    "reminder":         (
                        "You are extracting structured data from a voice command. "
                        "Return ONLY a JSON object with exactly these four keys:\n"
                        "  time     : the time or duration string (e.g. 'in 5 minutes', 'at 3pm tomorrow'), or null\n"
                        "  note     : ONLY the core task or thing to be reminded about (e.g. 'meeting', 'take medication'), or null\n"
                        "  name     : a label for the reminder if the user explicitly names it (e.g. 'call it potatoes'), or null\n"
                        "  interval : how often to repeat if the user says so (e.g. 'every hour'), or null\n\n"
                        "Rules:\n"
                        "  - note must be SHORT — the task only, not the full sentence\n"
                        "  - Do NOT put the whole phrase in note\n"
                        "  - Do NOT include time, name, or interval wording inside note\n"
                        "  - If the user says 'no intervals' or 'no name', set those fields to null\n"
                        "  - Reply with ONLY the JSON, no explanation, no markdown\n\n"
                        "Phrase: "
                        ),
    "volume":           "Extract only the volume percentage or direction up or down from this phrase. Reply with nothing else. Phrase: ",
    "weather":          "Extract only the city or location from this phrase, if none return an empty string. Reply with nothing else. Phrase: ",
    "music":            "Extract only the song and artist name from this phrase. Reply with nothing else. Phrase: ",
    "playlist":         (
                        "The user wants to play one of these playlists:\n"
                        "  - White Girl Music\n"
                        "  - Fighting Demons/ Gym Playlist\n"
                        "  - Japan/ Eve Playlist\n"
                        "  - Indie/ Malcolm Todd Playlist/ Yearner Playlist\n\n"
                        "Based on what the user says, reply with ONLY the exact playlist name from the list above that best matches. "
                        "Nothing else, no explanation. Phrase: "
                        ),
}

# Valid Tokens that can be returned
_VALID_INTENTS = {
    "Google", "Timer", "Get_Timers", "Mute", "Volume_Control", "Notes_Add",
    "Notes_Check", "Notes_Delete", "Pause", "Resume", "Next_Song", "Prev_Song",
    "Repeat_Song", "Music_Playing", "Music_Stop", "Playlist", "Power_Off",
    "Power_Abort", "Ask_Time", "Weather", "Calculator", "Reminder_Check",
    "Reminder_Add", "Reminder_Delete", "UI_Navigation", "LLM_Clear", "LLM",
}

# Longest labels first, so the substring pass can never return "Timer" for
# "Get_Timers" or "LLM" for "LLM_Clear" (set order used to make this random).
_INTENTS_BY_LENGTH = sorted(_VALID_INTENTS, key=len, reverse=True)

# Returns the response relative to the action, or None if Ollama is unreachable
def Call(messages, max_tokens=300, temperature=0.7):
    try:
        r = _Session.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": messages,
                "stream": False,
                "options": {"num_predict": max_tokens, "temperature": temperature},
                "keep_alive": KEEP_ALIVE,
            },
            timeout=60,
        )
        return r.json()["message"]["content"].strip()
    except Exception as e:
        print(f"[LLM] {e}")
        return None

# Fire a tiny request in the background at boot so the model is already loaded
# when the first real command arrives.
def Warm_Up():
    try:
        _Session.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [{"role": "user", "content": "ping"}],
                "stream": False,
                "options": {"num_predict": 1},
                "keep_alive": KEEP_ALIVE,
            },
            timeout=120,
        )
    except Exception:
        pass

# Returns a response
def Chat(Phrase):
    global _history
    _history.append({"role": "user", "content": Phrase})
    if len(_history) > MAX_HISTORY:
        _history = _history[-MAX_HISTORY:]

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + _history
    reply = Call(messages, max_tokens=300, temperature=0.7)
    if reply is None:
        reply = "Sorry, I can not reach my brain right now."

    _history.append({"role": "assistant", "content": reply})
    return reply

# Extract the appropriate token given the user's request
def Classify(Phrase):
    raw = Call([{"role": "user", "content": INTENT_PROMPT + Phrase}],
               max_tokens=10, temperature=0)
    if not raw:
        return "LLM"
    raw = raw.strip().strip(".").replace("`", "").lower()

    # exact match first, then "contained" as a tolerance for chatty models
    for label in _INTENTS_BY_LENGTH:
        if label.lower() == raw:
            return label
    for label in _INTENTS_BY_LENGTH:
        if label.lower() in raw:
            return label
    return "LLM"

# Extract Processing data from a phrase
def Extract(Task, Phrase):
    Phrase = Phrase or ""
    if Task not in EXTRACT_PROMPTS:
        return Phrase
    messages = [{"role": "user", "content": EXTRACT_PROMPTS[Task] + Phrase}]
    Value = Call(messages, max_tokens=80, temperature=0)
    if Value is None:
        return ""       # an Ollama error message must never be parsed as data
    print(Value)
    return Value

# Wipe all History with the user
def Clear_History():
    global _history
    _history = []
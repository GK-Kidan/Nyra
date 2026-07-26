import os
import json

import Language_Model as LLM
import Backbone as Core

Storage = Core.Notes_File

def Load():
    if not os.path.exists(Storage):
        return {}
    try:
        with open(Storage) as f:
            content = f.read().strip()
            return json.loads(content) if content else {}
    except json.JSONDecodeError:
        return {}


def Save(notes):
    # atomic write: a crash mid-save can't corrupt the notes file
    tmp = Storage + ".tmp"
    with open(tmp, "w") as f:
        json.dump(notes, f, indent=2)
    os.replace(tmp, Storage)


def _Find(notes, header):
    """Case-insensitive header lookup — the LLM capitalises unpredictably."""
    if header in notes:
        return header
    hl = (header or "").lower()
    for k in notes:
        if k.lower() == hl:
            return k
    return None


def New_Note(header, content):
    notes = Load()
    notes[header] = {"_Note": content}
    Save(notes)
    Core.say(f"Saved note {header}")


def Read_Note(header):
    notes = Load()
    key = _Find(notes, header)

    if key:
        Core.say(f"{key}: {notes[key]['_Note']}")
    else:
        Core.say(f"I couldn't find a note called {header}")


def Delete_Note(header):
    notes = Load()
    key = _Find(notes, header)

    if key:
        Core.say(f"Is {notes[key]['_Note']} the note you want to delete?")

        if Core.Is_Yes(Core.Voice_Input()):
            notes.pop(key)
            Save(notes)
            Core.say("Note deleted")
        else:
            Core.say("Leaving it as is")

    else:
        Core.say(f"I couldn't find a note called {header}")

def Noting(Input, Key):
    match Key:
        case "_Add":
            Core.say("Go ahead")
            dictation = Core.Voice_Input()
            if not dictation:
                Core.say("I didn't catch that")
                return
            header  = LLM.Extract("notes_header", dictation)
            content = LLM.Extract("notes_content", dictation)
            if not header:
                header = f"Note {len(Load()) + 1}"
            New_Note(header, content or dictation)

        case "_Check" | "_Delete":
            # try the original phrase first ("read my shopping note"),
            # only ask a follow-up question if no header was found in it
            header = LLM.Extract("notes_header", Input) if Input else ""
            if not header:
                Core.say("Which note?")
                header = Core.Voice_Input()
                if not header:
                    Core.say("I didn't catch that")
                    return

            if Key == "_Check":
                Read_Note(header)
            else:
                Delete_Note(header)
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
    with open(Storage, "w") as f:
        json.dump(notes, f, indent=2)


def New_Note(header, content):
    notes = Load()
    notes[header] = {"_Note": content}
    Save(notes)
    Core.say(f"Saved note {header}")


def Read_Note(header):
    notes = Load()

    if header in notes:
        Core.say(f"{header}: {notes[header]['_Note']}")

    else:
        Core.say(f"I couldn't find a note called {header}")


def Delete_Note(header):
    notes = Load()
    if header in notes:
        Core.say(f"Is {notes[header]['_Note']} the note you want to delete?")

        if Core.Voice_Input() in ("yes", "yeah", "yep"):
            notes.pop(header)
            Save(notes)
            Core.say("Note deleted")
        else:
            Core.say("Leaving it as is")

    else:
        Core.say(f"I couldn't find a note called {header}")

def Noting(Input, Key):
    match Key:
        case "_Add":
            header  = LLM.Extract("notes_header", Input)
            content = LLM.Extract("notes_content", Input)
            New_Note(header, content)
        case "_Check":
            Read_Note(LLM.Extract("notes_header", Input))
        case "_Delete":
            Delete_Note(LLM.Extract("notes_header", Input))

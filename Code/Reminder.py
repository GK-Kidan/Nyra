import json
import os
import calendar
import datetime
import time
import re

import Language_Model as LLM

from Backbone import say, Voice_Input
from threading import Thread

Reminders_JSON = "./Files/Reminders_Data.json"

def Load_Reminders():
    if not os.path.exists(Reminders_JSON):
        return {}
    with open(Reminders_JSON, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def Save_Reminders(data):
    with open(Reminders_JSON, "w") as f:
        json.dump(data, f, indent=4)

def Declined(response):
    return response in (None, "", "no", "nah", "nope", "none", "number it")

def Translate(data):
    day   = str(data[2])
    month = calendar.month_name[data[1]]
    year  = str(data[0])
    hour  = str(data[3]).zfill(2)
    mins  = str(data[4]).zfill(2)
    return f"{day} {month} {year} at {hour} {mins}"


def Reminder_Extract(phrase):
    if not phrase:
        return None

    I     = phrase.lower().strip()
    today = datetime.datetime.now()

    # Absolute or Relative
    absolute_signal = re.search(
        r'\bat\b|\bon\b|\d{1,2}\s*(am|pm)|\d{1,2}:\d{2}', I
    )

    # Absolute
    if absolute_signal:
        result = [today.year, today.month, today.day, today.hour, today.minute]

        # Day of month: "on the 20th", "on 5"
        d = re.search(r'\bon\s+(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)?', I)
        if d:
            result[2] = int(d.group(1))

        # Month by name: "in January", "on March 5th"
        month_map = {
            "january": 1, "february": 2, "march": 3,    "april": 4,
            "may": 5,     "june": 6,     "july": 7,     "august": 8,
            "september": 9, "october": 10, "november": 11, "december": 12
        }
        mo = re.search(
            r'(january|february|march|april|may|june|july|august|'
            r'september|october|november|december)', I
        )
        if mo:
            result[1] = month_map[mo.group(1)]

        # Explicit year: "in 2027"
        yr = re.search(r'\b(20\d{2})\b', I)
        if yr:
            result[0] = int(yr.group(1))

        # Clock time: "at 3pm", "at 14:30", "at 9 30"
        clock = re.search(r'at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', I)
        if clock:
            hour   = int(clock.group(1))
            minute = int(clock.group(2)) if clock.group(2) else 0
            period = clock.group(3)
            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0
            result[3] = hour
            result[4] = minute

        # If the resolved time is already in the past and no explicit date was
        # given, push it to the same time tomorrow
        target = datetime.datetime(result[0], result[1], result[2], result[3], result[4])
        if target <= today and not d and not mo:
            target   += datetime.timedelta(days=1)
            result[0]  = target.year
            result[1]  = target.month
            result[2]  = target.day

        return result

    else:
        # Relative
        delta_years   = 0
        delta_months  = 0
        delta_days    = 0
        delta_hours   = 0
        delta_minutes = 0

        yr = re.search(r'(\d+)\s*(year|years)', I)
        if yr:
            delta_years = int(yr.group(1))

        mo = re.search(r'(\d+)\s*(month|months)', I)
        if mo:
            delta_months = int(mo.group(1))

        d = re.search(r'(\d+)\s*(day|days)', I)
        if d:
            delta_days = int(d.group(1))

        h = re.search(r'(\d+)\s*(hour|hours|hr|hrs)', I)
        if h:
            delta_hours = int(h.group(1))

        m = re.search(r'(\d+)\s*(minute|minutes|mins|min)', I)
        if m:
            delta_minutes = int(m.group(1))

        target = today + datetime.timedelta(
            days    = delta_days + delta_months * 30 + delta_years * 365,
            hours   = delta_hours,
            minutes = delta_minutes
        )

        return [target.year, target.month, target.day, target.hour, target.minute]

def Parse_Reminder(Raw_Data):
    try:
        clean = re.sub(r"```json|```", "", Raw_Data).strip()
        data  = json.loads(clean)
        return {
            "time":     data.get("time"),
            "note":     data.get("note"),
            "name":     data.get("name"),
            "interval": data.get("interval")
        }
    except (json.JSONDecodeError, AttributeError):
        return {"time": None, "note": None, "name": None, "interval": None}

def _Run(Key, Phrase=""):
    match Key:

        # Add
        case "Add":
            fields = {"time": None, "note": None, "name": None, "interval": None}

            if Phrase.strip():
                raw    = LLM.Extract("reminder", Phrase)
                print(raw)
                fields = Parse_Reminder(raw)

            if not fields["time"]:
                say("Sure, at what time?")
                fields["time"] = Voice_Input()

            if not fields["note"]:
                say("What should I remind you about?")
                fields["note"] = Voice_Input()

            if not fields["name"]:
                say("Would you like to give it a name, or should I just number it?")
                response = Voice_Input()
                fields["name"] = None if Declined(response) else response

            if not fields["interval"]:
                say("Should I repeat this at any interval, for example every hour?")
                response = Voice_Input()
                fields["interval"] = None if Declined(response) else response

            parsed_time     = Reminder_Extract(fields["time"])
            parsed_interval = Reminder_Extract(fields["interval"]) if fields["interval"] else None

            add_reminder(parsed_time, fields["note"], parsed_interval, fields["name"])
            say(f"Got it, I'll remind you to {fields['note']}")

        # Check
        case "Check":
            # Try to pull a name directly from the phrase first
            name_hint = LLM.Extract("reminder_name", Phrase).strip() if Phrase.strip() else ""

            if name_hint and not Declined(name_hint):
                check_reminder(name_hint)
            else:
                say("Do you have the reminder's name?")
                response = Voice_Input()
                if Declined(response):
                    say("No worries, here are all your reminders.")
                    check_reminder()
                else:
                    check_reminder(response)

        # Delete
        case "Delete":
            say("How would you like to find it — by name, content, or time?")
            method = Voice_Input()

            if not method:
                say("Sorry, I didn't catch that.")
                return

            method = method.lower().strip()
            say("Sure, what is it?")
            data = Voice_Input()

            match method:
                case "name":
                    delete_reminder(name=data)
                case "content":
                    delete_reminder(note=data)
                case "time":
                    parsed = Reminder_Extract(data)
                    delete_reminder(time=parsed)
                case _:
                    say("Sorry, I can only search by name, content, or time.")


# Add
def add_reminder(end_time, note, intervals, custom_name):
    reminders = Load_Reminders()

    # Default end time: tomorrow at noon
    if end_time is None:
        tomorrow  = datetime.datetime.now() + datetime.timedelta(days=1)
        end_time  = [tomorrow.year, tomorrow.month, tomorrow.day, 12, 0]

    # Default interval: no repeat (0s means fire once)
    if intervals is None:
        intervals = [0, 0, 0, 0, 0]

    existing = [
        int(k.replace("Number", ""))
        for k in reminders if k.startswith("Number") and k[6:].isdigit()
    ]
    key  = f"Number{max(existing, default=0) + 1}"
    name = custom_name if custom_name else key

    reminders[key] = {
        "_name":      name,
        "_time":      end_time,   # [year, month, day, hour, minute]
        "_note":      note,
        "_intervals": intervals  
    }

    Save_Reminders(reminders)
    _start_countdown(intervals, end_time, key, note)

def delete_reminder(time=None, note=None, name=None, Pass=False):
    reminders = Load_Reminders()
    if not reminders:
        say("You have no reminders saved.")
        return

    if Pass:
        if name and name in reminders:
            reminders.pop(name)
            Save_Reminders(reminders)
        return

    def confirm_and_delete(key):
        say(f"Is this it? {reminders[key]['_note']}")
        if Voice_Input() in ("yes", "yeah", "yep"):
            reminders.pop(key)
            Save_Reminders(reminders)
            say("Done, reminder deleted.")
        else:
            say("No problem, leaving it as is.")

    if name:
        if name in reminders:
            confirm_and_delete(name)
            return
        for k, v in reminders.items():
            if v.get("_name", "").lower() == name.lower():
                confirm_and_delete(k)
                return
        say("I couldn't find a reminder with that name.")

    elif time:
        for k, v in reminders.items():
            if v["_time"] == time:
                confirm_and_delete(k)
                return
        say("I couldn't find a reminder at that time.")

    elif note:
        best_key   = None
        best_score = 0
        note_words = set(note.lower().split())
        for k, v in reminders.items():
            stored_words = set(v["_note"].lower().split())
            score        = len(note_words & stored_words)
            if score > best_score:
                best_score = score
                best_key   = k
        if best_key:
            confirm_and_delete(best_key)
        else:
            say("I couldn't find a reminder matching that description.")

    else:
        say("Please give me a name, time, or some content to search by.")


def check_reminder(name=None):
    reminders = Load_Reminders()

    if not reminders:
        say("You have no reminders saved.")
        return None

    if name is None:
        say(f"You have {len(reminders)} reminder{'s' if len(reminders) != 1 else ''}.")
        for k, v in reminders.items():
            spoken_time = Translate(v["_time"])
            say(f"On {spoken_time}, {v['_note']}")
        return

    # Search by storage key or by _name field
    match = None
    for k, v in reminders.items():
        if k.lower() == name.lower() or v.get("_name", "").lower() == name.lower():
            match = v
            break

    if match:
        spoken_time = Translate(match["_time"])
        say(f"On {spoken_time}, {match['_note']}")
        return match["_note"]
    else:
        say(f"I couldn't find a reminder called {name}.")
        return None

def _alert(name, final):
    reminders = Load_Reminders()
    note      = reminders.get(name, {}).get("_note", "something")
    if final:
        say(f"Reminder: {note}")
    else:
        say(f"Don't forget: {note}")

def _countdown(interval_seconds, total_seconds, name):
    if total_seconds <= 0:
        _alert(name, True)
        delete_reminder(name=name, Pass=True)
        return

    if interval_seconds <= 0:
        time.sleep(max(total_seconds, 0))
        _alert(name, True)
        delete_reminder(name=name, Pass=True)
        return

    remaining = total_seconds
    while remaining > 0:
        wait = min(interval_seconds, remaining)
        time.sleep(wait)
        remaining -= wait

        if remaining > 0:
            _alert(name, False)
        else:
            for _ in range(3):
                _alert(name, True)
            delete_reminder(name=name, Pass=True)


def _start_countdown(intervals, end_time, name, note):
    now    = datetime.datetime.now().replace(second=0, microsecond=0)
    target = datetime.datetime(
        int(end_time[0]), int(end_time[1]), int(end_time[2]),
        int(end_time[3]), int(end_time[4])
    )

    total_seconds = max((target - now).total_seconds(), 0)

    interval_seconds = (
        int(intervals[0]) * 31536000 +  
        int(intervals[1]) * 2592000  +   
        int(intervals[2]) * 86400    +   
        int(intervals[3]) * 3600     +   
        int(intervals[4]) * 60           
    )

    t = Thread(target=_countdown, args=(interval_seconds, total_seconds, name), daemon=True)
    t.start()

def quick_start():
    reminders = Load_Reminders()

    if not reminders:
        return
    
    for key, v in reminders.items():
        _start_countdown(v["_intervals"], v["_time"], key, v["_note"])

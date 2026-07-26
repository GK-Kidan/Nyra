import os
import re
import time
import json
import calendar
import datetime
from threading import Thread, Lock

import Language_Model as LLM
import Backbone as Core

Reminders_JSON = Core.Reminders_File

# One lock around every load-modify-save, so countdown threads and the main
# flow can no longer interleave writes and lose reminders.
_File_Lock = Lock()

def Load_Reminders():
    if not os.path.exists(Reminders_JSON):
        return {}
    with open(Reminders_JSON, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def Save_Reminders(data):
    # atomic write: a crash mid-save can't corrupt the file anymore
    tmp = Reminders_JSON + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=4)
    os.replace(tmp, Reminders_JSON)

def Declined(response):
    return response in (None, "", "no", "nah", "nope", "none", "number it")

def Translate(data):
    day   = int(data[2])
    month = calendar.month_name[int(data[1])]
    year  = int(data[0])
    clock = datetime.time(int(data[3]), int(data[4])).strftime("%I:%M %p").lstrip("0")
    return f"{day} {month} {year} at {clock}"

# Parses a phrase into an absolute point in time: [year, month, day, hour, minute]
def Reminder_Extract(phrase):
    if not phrase:
        return None

    I     = phrase.lower().strip()
    today = datetime.datetime.now()

    absolute_signal = re.search(r'\bat\b|\bon\b|\d{1,2}\s*(am|pm)|\d{1,2}:\d{2}', I)

    if absolute_signal:
        result = [today.year, today.month, today.day, today.hour, today.minute]

        d = re.search(r'\bon\s+(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)?', I)
        if d:
            result[2] = int(d.group(1))

        # Month by name
        month_map = {
            "january": 1,
            "february": 2,
            "march": 3,
            "april": 4,
            "may": 5,
            "june": 6,
            "july": 7,
            "august": 8,
            "september": 9,
            "october": 10,
            "november": 11,
            "december": 12
        }
        mo = re.search(
            r'(january|february|march|april|may|june|july|august|'
            r'september|october|november|december)', I
        )
        if mo:
            result[1] = month_map[mo.group(1)]

        yr = re.search(r'\b(20\d{2})\b', I)
        if yr:
            result[0] = int(yr.group(1))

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

        # "on the 31st" of a 30-day month used to crash — clamp to month length
        last_day  = calendar.monthrange(result[0], result[1])[1]
        result[2] = min(result[2], last_day)

        try:
            target = datetime.datetime(result[0], result[1], result[2], result[3], result[4])
        except ValueError:
            return None

        if target <= today and not d and not mo:
            target    += datetime.timedelta(days=1)
            result[0]  = target.year
            result[1]  = target.month
            result[2]  = target.day

        return result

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

# Parses "every hour" / "every 30 minutes" into a DELTA list [y, mo, d, h, min].
# The old code ran interval phrases through Reminder_Extract, which returned an
# absolute date — so intervals[0] became e.g. 2026 and the maths exploded.
def Interval_Extract(phrase):
    if not phrase:
        return None
    I = phrase.lower().strip()

    def _count(unit_pat):
        m = re.search(r'(\d+)\s*' + unit_pat, I)
        if m:
            return int(m.group(1))
        # "every hour" with no number means 1
        return 1 if re.search(r'\b(?:every|each)\s+(?:' + unit_pat + r')', I) else 0

    values = [
        _count(r'(?:year|years)'),
        _count(r'(?:month|months)'),
        _count(r'(?:day|days)'),
        _count(r'(?:hour|hours|hr|hrs)'),
        _count(r'(?:minute|minutes|mins|min)'),
    ]
    return values if any(values) else None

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
    except (json.JSONDecodeError, AttributeError, TypeError):
        return {"time": None, "note": None, "name": None, "interval": None}

def Process(Key, Phrase=""):
    Phrase = Phrase or ""
    match Key:

        case "Add":
            fields = {"time": None, "note": None, "name": None, "interval": None}

            if Phrase.strip():
                raw = LLM.Extract("reminder", Phrase)
                fields = Parse_Reminder(raw)

            if not fields["time"]:
                Core.say("Sure, at what time?")
                fields["time"] = Core.Voice_Input()

            if not fields["note"]:
                Core.say("What should I remind you about?")
                fields["note"] = Core.Voice_Input()

            if not fields["name"]:
                Core.say("Would you like to give it a name, or should I just number it?")
                response = Core.Voice_Input()
                fields["name"] = None if Declined(response) else response

            if not fields["interval"]:
                Core.say("Should I repeat this at any interval, for example every hour?")
                response = Core.Voice_Input()
                fields["interval"] = None if Declined(response) else response

            parsed_time     = Reminder_Extract(fields["time"])
            parsed_interval = Interval_Extract(fields["interval"]) if fields["interval"] else None

            Add_Reminders(parsed_time, fields["note"], parsed_interval, fields["name"])
            if fields["note"]:
                Core.say(f"Got it, I'll remind you to {fields['note']}")
            else:
                Core.say("Got it")

        case "Check":
            name_hint = (LLM.Extract("reminder_name", Phrase) or "").strip() if Phrase.strip() else ""

            if name_hint and not Declined(name_hint):
                Check_Reminder(name_hint)
            else:
                Core.say("Do you have the reminder's name?")
                response = Core.Voice_Input()
                if Declined(response):
                    Core.say("No worries, here are all your reminders.")
                    Check_Reminder()
                else:
                    Check_Reminder(response)

        case "Delete":
            Core.say("How would you like to find it — by name, content, or time?")
            method = Core.Voice_Input()

            if not method:
                Core.say("Sorry, I didn't catch that.")
                return

            method = method.lower().strip()
            Core.say("Sure, what is it?")
            data = Core.Voice_Input()

            # contains-matching: "by name" or "the name" now works, not just "name"
            if "name" in method:
                Delete_Reminder(name=data)
            elif "content" in method or "note" in method:
                Delete_Reminder(note=data)
            elif "time" in method:
                Delete_Reminder(time=Reminder_Extract(data))
            else:
                Core.say("Sorry, I can only search by name, content, or time.")

def Add_Reminders(end_time, note, intervals, custom_name):
    if end_time is None:
        tomorrow = datetime.datetime.now() + datetime.timedelta(days=1)
        end_time = [tomorrow.year, tomorrow.month, tomorrow.day, 12, 0]

    # Default interval: fire once
    if intervals is None:
        intervals = [0, 0, 0, 0, 0]

    with _File_Lock:
        reminders = Load_Reminders()

        existing = [
            int(k.replace("Number", ""))
            for k in reminders if k.startswith("Number") and k[6:].isdigit()
        ]
        key  = f"Number{max(existing, default=0) + 1}"
        name = custom_name if custom_name else key

        reminders[key] = {
            "_name":      name,
            "_time":      end_time,    # [year, month, day, hour, minute]
            "_note":      note,
            "_intervals": intervals    # delta [years, months, days, hours, minutes]
        }

        Save_Reminders(reminders)

    CountdownInitiate(intervals, end_time, key, note)

def Delete_Reminder(time=None, note=None, name=None, Pass=False):
    if Pass:
        with _File_Lock:
            reminders = Load_Reminders()
            if name and name in reminders:
                reminders.pop(name)
                Save_Reminders(reminders)
        return

    reminders = Load_Reminders()
    if not reminders:
        Core.say("You have no reminders saved.")
        return

    def confirm_and_delete(key):
        Core.say(f"Is this it? {reminders[key]['_note']}")
        if Core.Is_Yes(Core.Voice_Input()):
            with _File_Lock:
                current = Load_Reminders()   # re-read: don't clobber changes made
                current.pop(key, None)       # while we were waiting on the voice reply
                Save_Reminders(current)
            Core.say("Done, reminder deleted.")
        else:
            Core.say("No problem, leaving it as is.")

    if name:
        if name in reminders:
            confirm_and_delete(name)
            return
        for k, v in reminders.items():
            if v.get("_name", "").lower() == name.lower():
                confirm_and_delete(k)
                return
        Core.say("I couldn't find a reminder with that name.")

    elif time:
        for k, v in reminders.items():
            if v["_time"] == time:
                confirm_and_delete(k)
                return
        Core.say("I couldn't find a reminder at that time.")

    elif note:
        best_key   = None
        best_score = 0
        note_words = set(note.lower().split())
        for k, v in reminders.items():
            stored_words = set((v.get("_note") or "").lower().split())
            score        = len(note_words & stored_words)
            if score > best_score:
                best_score = score
                best_key   = k
        if best_key:
            confirm_and_delete(best_key)
        else:
            Core.say("I couldn't find a reminder matching that description.")

    else:
        Core.say("Please give me a name, time, or some content to search by.")

def Check_Reminder(name=None):
    reminders = Load_Reminders()

    if not reminders:
        Core.say("You have no reminders saved.")
        return None

    if name is None:
        Core.say(f"You have {len(reminders)} reminder{'s' if len(reminders) != 1 else ''}.")
        for k, v in reminders.items():
            spoken_time = Translate(v["_time"])
            Core.say(f"On {spoken_time}, {v['_note']}")
        return

    match = None
    for k, v in reminders.items():
        if k.lower() == name.lower() or v.get("_name", "").lower() == name.lower():
            match = v
            break

    if match:
        spoken_time = Translate(match["_time"])
        Core.say(f"On {spoken_time}, {match['_note']}")
        return match["_note"]

    Core.say(f"I couldn't find a reminder called {name}.")
    return None

def Alert(name, final, fallback_note=None):
    # Returns False if the reminder was deleted — the countdown thread uses
    # this to shut itself down instead of announcing ghost reminders.
    reminders = Load_Reminders()
    if name not in reminders:
        return False

    Core.Play_Chime("_Time")
    note = reminders[name].get("_note") or fallback_note or "something"
    if final:
        Core.say(f"Reminder: {note}")
    else:
        Core.say(f"Don't forget: {note}")
    return True

def Countdown(interval_seconds, total_seconds, name):
    if total_seconds <= 0:
        Alert(name, True)
        Delete_Reminder(name=name, Pass=True)
        return

    if interval_seconds <= 0:
        # One-shot: sleep in slices and check the file, so a reminder deleted
        # mid-countdown quietly kills its thread instead of firing anyway.
        remaining = total_seconds
        while remaining > 0:
            wait = min(60, remaining)
            time.sleep(wait)
            remaining -= wait
            if name not in Load_Reminders():
                return
        Alert(name, True)
        Delete_Reminder(name=name, Pass=True)
        return

    remaining = total_seconds
    while remaining > 0:
        wait = min(interval_seconds, remaining)
        time.sleep(wait)
        remaining -= wait

        if remaining > 0:
            if not Alert(name, False):
                return
        else:
            for _ in range(3):
                if not Alert(name, True):
                    return
            Delete_Reminder(name=name, Pass=True)

def CountdownInitiate(intervals, end_time, name, note):
    now = datetime.datetime.now().replace(second=0, microsecond=0)
    try:
        target = datetime.datetime(
            int(end_time[0]), int(end_time[1]), int(end_time[2]),
            int(end_time[3]), int(end_time[4])
        )
    except (ValueError, TypeError, IndexError) as e:
        print(f"[Reminder] bad stored time for {name}: {e}")
        return

    total_seconds = max((target - now).total_seconds(), 0)

    interval_seconds = (
        int(intervals[0]) * 31536000 +   # years
        int(intervals[1]) * 2592000 +    # months (30d)
        int(intervals[2]) * 86400 +      # days
        int(intervals[3]) * 3600 +       # hours
        int(intervals[4]) * 60
    )

    t = Thread(target=Countdown, args=(interval_seconds, total_seconds, name), daemon=True)
    t.start()

def Quick_Start():
    reminders = Load_Reminders()
    if not reminders:
        return
    for key, v in reminders.items():
        try:
            CountdownInitiate(v["_intervals"], v["_time"], key, v.get("_note"))
        except Exception as e:
            print(f"[Reminder] couldn't restart {key}: {e}")
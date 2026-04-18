import json
import os
import calendar
import datetime
import time
import re
import Filter_Set

from Backbone import say, Voice_Input
from threading import Thread

Reminders_JSON = "../Files/Reminders_Data.json"

#Reminder
##Using the data the user gave from the transcript, finds and extracts the user's time data
def Reminder_Extract(Data):
    today = datetime.datetime.now()
    Extract = [today.day,today.month,today.year,0,0]
    I = Data

    #Checks for seconds
    s = re.search(r'(\d+)\s*(day|days)',I)
    if s:
        Extract[0] = int(s.group(1))

    #Checks for seconds
    s = re.search(r'(\d+)\s*(month|months)',I)
    if s:
        Extract[1] = int(s.group(1))

    #Checks for seconds
    s = re.search(r'(\d+)\s*(year|years)',I)
    if s:
        Extract[2] = int(s.group(1))

    #Checks for hours
    h = re.search(r'(\d+)\s*(hour|hours|hr|hrs|h)',I)
    if h:
        Extract[3] = int(h.group(1))

    #Checks for minutes
    m = re.search(r'(\d+)\s*(minute|minutes|mins|min|m)',I)
    if m:
        Extract[4] = int(m.group(1))

    return Extract

##This is the initial stage the user is sent to
def Reminder_Process(Data, Key):
    #Using the token from the tokenised data the user would be sent to add a reminder and then further asked for more data.
    if Key == "Add":
        say("Sure, at what time")
        Time = Reminder_Extract(Filter_Set._filter("_reminder",Voice_Input()))
        say("What do you want me to remind you")
        Note = Voice_Input()
        say("Would you like it at certain intervals?")
        Intervals = Voice_Input()
        if Intervals is (None or "no" or "nah"):
            Intervals = None
        else:
            Intervals = Reminder_Extract(Filter_Set._filter("_reminder",(Intervals)))
        say("Would you like to name it?")
        Name = Voice_Input()
        if Name is (None or "no" or "nah"):
            Name = None

        add_reminder(Time,Note,Intervals,Name)

    #Using the token from the tokenised data the user would be sent to check a reminder and asked for more data
    elif Key == "Check":
        say("Sure, do you have the reminder's name?")
        Validation = Voice_Input()
        if Validation is ("no" or "nah" or None):
            say("No worries, I can show you all your current reminders")
            check_reminder()
        else:
            say("Great, what is the name")
            check_reminder(Voice_Input())

    #Using the token from the tokenised data the user would be sent to delete a reminder and asked for more data
    elif Key == "Delete":
        Data = None
        say("Sure, how would you like to identify the reminder, Content, Time or Name?")
        Info = Filter_Set._filter("_reminder",(Voice_Input().lower()))

        #Using the data from user content it then checks the user chose a valid option
        if Info != None:
            say("Sure, what is it")
            Data = Voice_Input()
        else:
            say("sorry, but that is not a valid option")
            return

        #if they did choose a valid option they are then sent to this next stage
        match Info:
            case "content":
                delete_reminder(note=Data)
            case "time":
                Data = Reminder_Extract(Filter_Set._filter("_reminder",(Data)))
                delete_reminder(note=Data)
            case "name":
                delete_reminder(note=Data)

##Converts the time data into a human understandable format.
def Translate(Code, Data):
    if Code == "_time":
        Day = str(Data[0])
        Month = calendar.month_name[Data[1]]
        Year = str(Data[2])
        Hour = str(Data[3])
        Minute = str(Data[4])
        return f"{Day} {Month} {Year} at {Hour} {Minute}"
    return ""

##Adds a reminder in json form to the json file
def add_reminder(time, note, intervals,_name):
    #Checks if there is an existing file and if so uses it
    tomorrow = datetime.datetime.now() + datetime.timedelta(1)
    if os.path.exists(Reminders_JSON):
        with open(Reminders_JSON, "r") as f:
            try:
                reminders = json.load(f)
            except json.JSONDecodeError:
                reminders = {}
    else:
        reminders = {}

    #Default time and intervals settings
    if time is None:
        time = [tomorrow.day, tomorrow.month, tomorrow.year, 12, 0]
    if intervals is None:
        intervals = [0, 0, 0, 1, 0]

    #Auto generate new name
    existing_numbers = [
        int(k.replace("Number", "")) for k in reminders.keys() if k.startswith("Number")
    ]
    next_number = max(existing_numbers, default=0) + 1
    name = f"Number{next_number}"

    if _name is None:
        _name = name

    reminders[name] = {
        "_name": _name,
        "_time": time,
        "_note": note,
        "_intervals": intervals
    }

    with open(Reminders_JSON, "w") as f:
        json.dump(reminders, f, indent=4)

    updating(intervals, time, name, note)

##Adds a reminder in json form to the json file
def delete_reminder(time=None, note=None, name=None, Pass=False):
    #Checks if the file still exists and if so it proceeds.
    if not os.path.exists(Reminders_JSON):
        say("No reminders found.")
        return

    with open(Reminders_JSON, "r") as f:
        File = json.load(f)

    deleted = False

    #An autopass that without further verification auto deletes a verified file
    if Pass == False:
        pass
    else:
        File.pop(name)
        with open(Reminders_JSON, "w") as f:
            json.dump(File, f, indent=4)
        return

    #Function used when deleting a file and goes through user verification to ensure the correct file is deleted.
    def try_delete(key):
        say(f"Is this your reminder? '{File[key]['_note']}'")
        user_input = input("Input: ").lower()
        if user_input == "yes":
            File.pop(key)
            say(f"Deleted reminder {key}.")
            return True

        else:
            say("Deletion canceled.")
            return False

    #Checks if a name is given and if so it then tries to find it
    if name is not None and name in File:
        deleted = try_delete(name)

    #Iterates through json for any reminders with the same time
    elif time is not None:
        found_key = None
        for k, v in File.items():
            if v["_time"] == time:
                found_key = k
                break
        if found_key:
            deleted = try_delete(found_key)
        else:
            say("No reminder found with that time.")

    #Iterates through json for any reminders with similar content
    elif note is not None:
        max_match = 0
        best_key = None
        #Closest match algorithm that finds the note with the closest word match
        for k, v in File.items():
            match_count = sum(c in v["_note"].lower() for c in note.lower())
            if match_count > max_match:
                max_match = match_count
                best_key = k
        if best_key:
            deleted = try_delete(best_key)
        else:
            say("No reminder found with that note.")

    else:
        say("Specify at least one parameter to delete a reminder.")

    #Once deleted it saves the file.
    if deleted:
        with open(Reminders_JSON, "w") as f:
            json.dump(File, f, indent=4)

##Alerts user at the specified interval or at the final reminder time
def Alert(name, Final):
    Data = check_reminder(name)
    if Final:
        say(f"Final Reminder: {Data}")
    else:
        say(f"Don't Forget: {Data}")

##A function that using data the user has given them finds a specified file and brings it up.
def check_reminder(Name=None):
    if not os.path.exists(Reminders_JSON):
        return None

    with open(Reminders_JSON, "r") as f:
        File = json.load(f)

    #The code that goes onto check and say all reminders if the user hasn't specified a name
    if Name is None:
        say("You have the following reminders:")
        for i in File:
            Data = File[i]["_time"]
            Time = Translate("_time", Data)
            Note = File[i]["_note"]
            say(f"for {Time}, you have to {Note}")
    #The code if given a name then tries to find the reminder and then returns the reminder or an error
    else:
        try:
            for i in File:
                if i == Name:
                    Time = File[i]["_time"]
                    Data = File[i]["_data"]
                    say(f"for {Time}, you have the reminder {Name}, to {Data}")
                    File.close()
                    return
            return
        except:
            say(f"Sorry, but the reminder {Name} has not been found.")
            return File.get(Name, {}).get("_note", None)

#The code checks at a set amount of time and alerts the user accordingly
def countdown(interval_seconds, total_seconds, name):
    #Checks if the time is surpassed or is 0 and alerts the user accordingly then deletes the reminder automatically
    if total_seconds <= 0:
        Alert(name, True)
        delete_reminder(name=name, Pass=True)
        return

    #Converts the interval into seconds
    if interval_seconds <= 0:
        interval_seconds = min(total_seconds, 60)

    #Checks how much time is remaining, and sets the reminder to sleep in a separate thread
    remaining = total_seconds
    while remaining > 0:
        wait_time = (interval_seconds)
        if remaining < interval_seconds:
            wait_time = remaining
        time.sleep(wait_time)
        remaining -= wait_time
        #Alerts as an interval alert instead of a final alert
        if remaining > 0:
            Alert(name, False)
        #Alerts as a final alert and auto deletes the program
        else:
            Alert(name, True)
            Alert(name, True)
            Alert(name, True)
            delete_reminder(name=name, Pass=True)

#This program works by initialising a reminder into a separate thread so it doesn't affect with the main thread
def updating(intervals, endtime, name, data):
    today = datetime.datetime.now()
    Today = datetime.datetime(today.year, today.month, today.day, today.hour, today.minute)
    Endday = datetime.datetime(int(endtime[2]), int(endtime[1]), int(endtime[0]), int(endtime[3]), int(endtime[4])) #[Year, Month, Day, Hour, Minute]

    #Sets the amount of time needed into a detetime format and calculates the total seconds needed
    total_seconds = (Endday - Today).total_seconds()
    interval_days = int(intervals[0])
    interval_months = int(intervals[1])
    interval_years = int(intervals[2])
    interval_hours = int(intervals[3])
    interval_minutes = int(intervals[4])

    interval_seconds = (
        interval_years * 31536000 +
        interval_months * 2419200 +
        interval_days * 86400 +
        interval_hours * 3600 +
        interval_minutes * 60
    )

    #Sets a reminder into a separate thread
    t = Thread(target=countdown, args=(interval_seconds, total_seconds, name))
    t.start()

#Start up every reminder removed from
def quick_start():
    if not os.path.exists(Reminders_JSON):
        say("No reminders found.")
        return

    with open(Reminders_JSON, "r") as f:
        File = json.load(f)

    print(File)
    #Iterates through the contents of each saved reminder within the json, and sends them to start updating
    for i in File:
        Data = File[i]["_intervals"]
        Time = File[i]["_time"]
        Note = File[i]["_note"]
        Name = i
        updating(Data,Time,Name,Note)

add_reminder([25,3,2026,14,1],"Jump",[0,0,0,0,0],"Jump")
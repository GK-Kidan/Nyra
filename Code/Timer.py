import threading
import time
import Filter_Set
import re
import Backbone

#Primary Timer Arrays
Time_Array = []
Pause_Array = {}
Stop_Array = {}
Remaining_Time = {}

#Extracts the time in seconds from a given command
def Time_Extract(I):
    I = I.lower()

    Hours = 0
    Minutes = 0
    Seconds = 0
    print(I)

    #Checks for hours
    h = re.search(r'(\d+)\s*(hour|hours|hr|hrs|h)',I)
    if h:
        Hours = int(h.group(1))

    #Checks for minutes
    m = re.search(r'(\d+)\s*(minute|minutes|mins|min|m)',I)
    if m:
        Minutes = int(m.group(1))

    #Checks for seconds
    s = re.search(r'(\d+)\s*(seconds|second|sec|secs|s)',I)
    if s:
        Seconds = int(s.group(1))


    #Converts the hours, minutes and seconds extracted into seconds
    secs = (Hours * 3600) + (Minutes * 60) + Seconds
    print(secs)
    return secs

#Converts the seconds into an Hours, Minutes and Seconds Format
def Time_Revert(s):
    hours = 0
    minutes = 0
    seconds = 0

    #Checks for Minutes
    if s >= 60:
        minutes = int(s / 60)
        seconds = s - (minutes * 60)
    else:
        seconds = s
    #Checks for Hours
    if minutes >= 60:
        hours = int(minutes / 60)
        minutes = minutes - (hours * 60)

    Time = [hours, minutes, seconds]

    Statement_ID = 0

    for i in reversed(Time):
        if i > 0:
            Statement_ID = Time.index(i)

    #Returns the formatted result
    Statement_Array = [f"{Time[0]} hour, {Time[1]} minute and {Time[2]} second",f"{Time[1]} minute and {Time[2]} second",f"{Time[2]} seconds"]


    return [Time, Statement_Array[Statement_ID]]

#A function that pauses a specific timer
def Timer_Pause(Position):
    Pause_Array[Position].clear()

#A function that resumes a given timer
def Timer_Resume(Position):
    Pause_Array[Position].set()

#A function that removes a given function
def Timer_Delete(Position):
    Stop_Array[Position].set()
    Pause_Array[Position].set()
    Time_Array.pop(Position)
    Remaining_Time.pop(Position)

#Displays and alerts the user that the timer has elapsed
def Alert(ID):
    #Deletes the timer after being alerts
    del Remaining_Time[ID]
    Time_Array.pop(ID)
    del Pause_Array[ID]
    del Stop_Array[ID]

    Backbone.say(f"Timer {ID+1} is up")

##Adds a reminder in json form to the json file
def countdown(Position, End_Time, Pause_Event, Stop_Event):
    #Iterates through the timer up till over
    for i in range(End_Time):
        #Stops the timer as needed
        if Stop_Event.is_set():
            return
        Pause_Event.wait()
        time.sleep(1)
        try:
            Remaining_Time[Position] -= 1
        except:
            return

        #Stops the timer as needed
    Alert(Position)

#Adds a new timer
def add_timer(Input):
    End_Time = int(Time_Extract((Input)))

    Time_Array.append(End_Time)
    Position = (Time_Array.index(End_Time))
    Remaining_Time[Position] = End_Time

    Initilise(Position, End_Time)

#Starts a new time and gives it its ID
def Initilise(Position, End_Time):

    Pause_Array[Position] = threading.Event()
    Stop_Array[Position] = threading.Event()

    Pause_Array[Position].set()

    t = threading.Thread(target=countdown, args=(Position, End_Time, Pause_Array[Position], Stop_Array[Position]))
    Time_Array[Position] = t

    t.start()

#With user input it looks for an ID, if there is an ID it would return the ID if else it returns all timers
def check_timers(Input="Void"):
    ID = Filter_Set._filter(Key="_timer",Code=Input)
    try:
        if int(ID):
            Time = Time_Revert(Remaining_Time[int(ID)-1])
            return (f"Timer {ID} finishes in {Time[1]}")

    except:
        Packet = ["You have timers for"]
        for i in Remaining_Time:
            Time = Time_Revert(Remaining_Time[i])[1]
            Packet.append(f"{Time} from now")
        return Packet.join(" ")
import threading
import os
import re
import Filter_Set
import time

from Backbone import say

#The core shutdown function
def Power_PC_Off():
    say("Turning Computer Off")
    os.system('shutdown -s')

# Extracts the time in seconds from a given command
def Time_Extract(I):
    I = I.lower()

    Hours = 0
    Minutes = 0
    Seconds = 0

    # Checks for hours
    h = re.search(r'(\d+)\s*(hour|hours|hr|hrs|h)', I)
    if h:
        Hours = int(h.group(1))

    # Checks for minutes
    m = re.search(r'(\d+)\s*(minute|minutes|mins|min|m)', I)
    if m:
        Minutes = int(m.group(1))

    # Checks for seconds
    s = re.search(r'(\d+)\s*(seconds|second|sec|secs|s)', I)
    if s:
        Seconds = int(s.group(1))

    # Converts the hours, minutes and seconds extracted into seconds
    secs = (Hours * 3600) + (Minutes * 60) + Seconds
    return secs

#Adds a reminder in json form to the json file
def countdown(End_Time):
    time.sleep(End_Time)
    Power_PC_Off()

# Adds a new timer
def add_timer(Input):
    End_Time = int(Time_Extract(Input))
    print(End_Time)
    Initilise(End_Time)
    print("Shutdown In Place")
    return(End_Time)

# Starts a new time and gives it its ID
def Initilise(End_Time):
    t = threading.Thread(target=countdown, args=(End_Time,), daemon=True)
    t.start()
    t.join()

#Processing Control, chooses between time and direct turn off
def Power_Control(Phrase=None):
    #Checks if there is a time request with the command
    try:
        print(Phrase)
        for i in ["hours", "hour", "minute", "minutes", "second", "seconds"]:
            if i in Phrase.lower().split():
                Time = add_timer(Phrase)
                say(f"added a power off function for {Time} seconds from now")
        #If none it will directly turn off the computer
    except:
            Power_PC_Off()


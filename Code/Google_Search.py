import os

from googleapiclient.discovery import build

import Backbone as Core

API_Key = os.getenv("Google_API")
CSE_ID  = os.getenv("Google_CSE_ID")
Service = build("customsearch", "v1", developerKey=API_Key) if API_Key else None

def Google_query(query):
    if not Service or not CSE_ID:
        Core.say("Search isn't configured right now")
        return
    
    try:
        res   = Service.cse().list(q=query, cx=CSE_ID, start=1).execute()
        items = res.get("items", [])

        if not items:
            Core.say("I couldn't find anything on that")
            return
        
        Core.say(items[0].get("snippet"))

    except Exception as e:
        Core.say("Something went wrong with the search")
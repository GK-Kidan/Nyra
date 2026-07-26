import os
import re

import Backbone as Core

API_Key = os.getenv("Google_API")
CSE_ID  = os.getenv("Google_CSE_ID")

# The client is built lazily on first search — googleapiclient is a heavy
# import and building the service at module load was slowing boot down.
_Service = None

def _Get_Service():
    global _Service
    if _Service is None and API_Key:
        from googleapiclient.discovery import build
        try:
            _Service = build("customsearch", "v1", developerKey=API_Key,
                             cache_discovery=False, static_discovery=True)
        except TypeError:   # older googleapiclient without static_discovery
            _Service = build("customsearch", "v1", developerKey=API_Key,
                             cache_discovery=False)
    return _Service

def Google_query(query):
    if not query:
        Core.say("What should I search for?")
        return

    Service = None
    try:
        Service = _Get_Service()
    except Exception as e:
        print(f"[Google] {e}")

    if not Service or not CSE_ID:
        Core.say("Search isn't configured right now")
        return

    try:
        res   = Service.cse().list(q=query, cx=CSE_ID, num=1).execute()
        items = res.get("items", [])

        if not items:
            Core.say("I couldn't find anything on that")
            return

        # tidy the snippet for speech: no non-breaking spaces or "..." read aloud
        snippet = items[0].get("snippet") or ""
        snippet = snippet.replace("\xa0", " ")
        snippet = re.sub(r"\s*\.\.\.\s*", ". ", snippet).strip()

        Core.say(snippet or "I couldn't find anything on that")

    except Exception as e:
        print(f"[Google] {e}")
        Core.say("Something went wrong with the search")
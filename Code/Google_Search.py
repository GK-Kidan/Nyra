import webbrowser
from googleapiclient.discovery import build
import os

api_key = os.getenv("Google_API")
cse_id = os.getenv("Google_CSE_ID")
service = build("customsearch", "v1", developerKey=api_key)

#Google Queries
def has_image(item):
    pagemap = item.get("pagemap", {})

    # Common image indicators:
    if "cse_thumbnail" or "cse_image" in pagemap:
        return True

def Google_query(query):
    res = service.cse().list(q=query, cx=cse_id, start=1).execute()
    items = res.get("items", [])

    if not has_image(items):
        return(items.get("snippet"))
    else:
        webbrowser.open(items.get("link"))
        return(items.get("snippet"))



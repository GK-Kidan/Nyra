from googleapiclient.discovery import build
import os
from Backbone import say

api_key = os.getenv("Google_API")
cse_id = os.getenv("Google_CSE_ID")
service = build("customsearch", "v1", developerKey=api_key)

#Google Queries
def Google_query(query):
    res = service.cse().list(q=query, cx=cse_id, start=1).execute()
    items = res.get("items", [])

    say(items.get("snippet"))



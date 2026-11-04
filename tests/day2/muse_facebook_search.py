"""Test: can Muse Spark's web search see Northampton Facebook memory groups?"""
import json, os
from openai import OpenAI

client = OpenAI(base_url="https://api.meta.ai/v1", api_key=os.environ["META_API_KEY"])
q = ("Find Facebook groups where people share memories of old Northampton, England, and of its shoe factories "
     "(for example Barratt's). For each group give its exact name, its link, its member count if you can see it, "
     "and whether it is public or private. Then quote one memory post from any of them if you can actually read "
     "one, or say plainly that you cannot read posts inside Facebook groups. Cite links.")
r = client.responses.create(model="muse-spark-1.3", input=q, tools=[{"type": "web_search"}])
print(r.output_text)
print("\n--- citations ---")
for item in r.output:
    for c in getattr(item, "content", []) or []:
        for a in getattr(c, "annotations", []) or []:
            print(getattr(a, "url", a))
print("\nusage:", r.usage)

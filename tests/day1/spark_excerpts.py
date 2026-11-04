"""Day-1 test: can Muse Spark pick quotable excerpts and places from one chapter, as strict JSON?"""
import json, os, sys, time
from openai import OpenAI

text = open("sources/williams-1915.txt", encoding="utf-8").read().splitlines()
chapter = "\n".join(text[4168:4649])  # Chapter IX

schema = {
    "type": "object",
    "properties": {
        "excerpts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "quote": {"type": "string", "description": "Exact words copied from the chapter, 20-60 words"},
                    "place": {"type": "string", "description": "The workshop or place in Swindon Works it describes"},
                    "why_it_works_on_film": {"type": "string"},
                    "picture_idea": {"type": "string", "description": "What an archive photo for this moment should show"},
                },
                "required": ["quote", "place", "why_it_works_on_film", "picture_idea"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["excerpts"],
    "additionalProperties": False,
}

client = OpenAI(base_url="https://api.meta.ai/v1", api_key=os.environ["META_API_KEY"])
t = time.time()
r = client.chat.completions.create(
    model="muse-spark-1.3",
    max_tokens=6000,
    messages=[
        {"role": "system", "content": "You help make short documentary films from historical first-person writing. Quote exactly; never paraphrase inside a quote."},
        {"role": "user", "content": "From this chapter of Alfred Williams, Life in a Railway Factory (1915), pick the 5 passages that would work best read aloud over archive pictures in a 90-second film.\n\n" + chapter},
    ],
    response_format={"type": "json_schema", "json_schema": {"name": "Excerpts", "strict": True, "schema": schema}},
)
out = json.loads(r.choices[0].message.content)
os.makedirs("out", exist_ok=True)
json.dump(out, open("out/day1-spark-excerpts.json", "w"), indent=2, ensure_ascii=False)

# Check every quote really appears in the book (whitespace-normalised).
flat = " ".join(chapter.split())
for e in out["excerpts"]:
    e["found_in_text"] = " ".join(e["quote"].split()) in flat
    print(("OK   " if e["found_in_text"] else "MISS ") + e["place"] + ": " + e["quote"][:90])
print(f"seconds={time.time()-t:.1f} usage={r.usage}")

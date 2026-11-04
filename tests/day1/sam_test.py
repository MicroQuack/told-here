"""Day-1 test: does SAM 3.1 find objects in a grainy 1900s photo, by text and by a tapped point?"""
import base64, os, sys, time
from openai import OpenAI

img = sys.argv[1]
prompt = sys.argv[2]
b64 = base64.b64encode(open(img, "rb").read()).decode()
client = OpenAI(base_url="https://api.meta.ai/v1", api_key=os.environ["META_API_KEY"])
t = time.time()
out = []
with client.responses.stream(model="sam-3.1", input=[{"type": "message", "role": "user", "content": [
        {"type": "input_text", "text": prompt},
        {"type": "input_image", "image_url": f"data:image/jpeg;base64,{b64}"}]}]) as s:
    for e in s:
        if e.type == "response.output_text.delta":
            out.append(e.delta)
text = "".join(out)
os.makedirs("out", exist_ok=True)
name = "out/sam-" + "".join(c if c.isalnum() else "_" for c in prompt)[:40] + ".txt"
open(name, "w").write(text)
print(f"seconds={time.time()-t:.1f} chars={len(text)} saved={name}")
print(text[:600])

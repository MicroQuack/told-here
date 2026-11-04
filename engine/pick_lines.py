"""Pick the lines for a short film from a voice-note transcript, then prove nothing was changed.

Usage: python engine/pick_lines.py <transcript.json> <corrections.json> <out.json> [--words 40-55]

1. The editor's corrections (heard by ear) are applied to the raw transcript.
2. Muse Spark Open (Baseten) picks lines in order. For each line it returns the exact span it came from
   ("source") and the line to be read aloud ("spoken"), with only ums and stutters taken out.
3. Code checks every line: the source is in the corrected transcript, lines are in order, and the spoken
   words are the source words with only fillers and repeated words removed. Nothing added or reordered.
"""
import json
import os
import re
import sys

from openai import OpenAI

FILLERS = {"um", "uh", "er", "erm", "ah", "like", "yeah", "so", "obviously", "just", "really"}
MODEL = "meta-models/muse-spark-open-1026"


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))


def apply_corrections(text, corrections):
    for c in corrections:
        if c["heard"] not in text:
            raise SystemExit(f"correction not found in transcript: {c['heard']!r}")
        text = text.replace(c["heard"], c["said"])
    return re.sub(r"\s+", " ", text).strip()


def check_spoken(source, spoken):
    """Spoken must be source with only fillers and immediate repeats removed. Returns the removed words."""
    src, out = words(source), words(spoken)
    dropped, i = [], 0
    for w in out:
        while i < len(src) and src[i] != w:
            dropped.append(i)
            i += 1
        if i == len(src):
            return None, f"word {w!r} is not in the source, or is out of order"
        i += 1
    dropped += range(i, len(src))
    for j in dropped:
        if src[j] in FILLERS or stumble(src, j):
            continue
        return None, f"removed {src[j]!r}, which is not a filler or a stumble"
    return [src[j] for j in dropped], None


def stumble(src, j):
    """True if src[j] is inside a run of 1-3 words said twice in a row ("he had he had")."""
    for n in (1, 2, 3):
        for start in range(j - 2 * n + 1, j + 1):
            if start >= 0 and src[start:start + n] == src[start + n:start + 2 * n] and start + 2 * n <= len(src):
                return True
    return False


def verify(plan, corrected):
    flat = " ".join(words(corrected))
    errors, pos = [], -1
    for n, line in enumerate(plan["lines"], 1):
        src = " ".join(words(line["source"]))
        at = flat.find(src, pos + 1)
        if not src or at < 0:
            errors.append(f"line {n}: source is not word for word in the transcript")
            continue
        pos = at
        removed, err = check_spoken(line["source"], line["spoken"])
        if err:
            errors.append(f"line {n}: {err}")
        line["removed_words"] = removed
    total = sum(len(words(l["spoken"])) for l in plan["lines"])
    return errors, total


SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["lines", "why", "place"],
    "properties": {
        "lines": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["source", "spoken", "beat"],
            "properties": {
                "source": {"type": "string"},
                "spoken": {"type": "string"},
                "beat": {"type": "string", "description": "what the picture should show, in a few words"},
            }}},
        "why": {"type": "string"},
        "place": {"type": "string", "description": "workplace named in the memory, or 'none'"},
    },
}


def prompt(corrected, lo, hi):
    return f"""You help make a short documentary film from someone's spoken memory.
Choose the lines that make the best {lo}-{hi} word film, in the order they were spoken.
Prefer specific, vivid details and a line that gives the film a point or a feeling to end on.
The film will be pinned on a map at the person's workplace, so if a workplace is named, include that line.

Rules, checked by code afterwards:
- "source" must be copied exactly, word for word, from the transcript: one continuous stretch.
- "spoken" is the same stretch made readable: you may ONLY delete filler words (um, uh, like, yeah, so,
  obviously, just, really) and words repeated by a stumble ("he had he had" -> "he had"). You may add
  punctuation and capital letters. Never add, change or reorder a word.
- Lines must be in the order they appear in the transcript.
- Total words across all "spoken" lines: {lo} to {hi}.
- "place": the workplace named in the memory, or "none". Do not guess.

Answer with JSON only, in this shape:
{json.dumps(SCHEMA)}

Transcript:
{corrected}"""


def main():
    src, corr, out = sys.argv[1:4]
    lo, hi = 40, 55
    if "--words" in sys.argv:
        lo, hi = map(int, sys.argv[sys.argv.index("--words") + 1].split("-"))
    raw = json.load(open(src))["transcript"]
    corrected = apply_corrections(raw, json.load(open(corr)))

    client = OpenAI(base_url="https://inference.baseten.co/v1", api_key=os.environ["BASETEN_API_KEY"])
    attempts = []
    messages = [{"role": "user", "content": prompt(corrected, lo, hi)}]
    for attempt in range(3):
        r = client.chat.completions.create(
            model=MODEL, messages=messages, max_tokens=16000, temperature=0.3,
            # Strict json_schema comes back empty on Muse Spark Open (27 Oct); json_object works, and code checks the shape.
            response_format={"type": "json_object"},
        )
        text = r.choices[0].message.content or ""
        try:
            plan = json.loads(text)
        except json.JSONDecodeError:
            attempts.append({"error": "not JSON", "finish": r.choices[0].finish_reason,
                             "usage": r.usage.model_dump() if r.usage else None, "text": text[:500]})
            continue
        if not isinstance(plan.get("lines"), list) or not all({"source", "spoken", "beat"} <= set(l) for l in plan["lines"]):
            attempts.append({"error": "wrong shape", "text": text[:500]})
            continue
        errors, total = verify(plan, corrected)
        if not (lo <= total <= hi):
            errors.append(f"{total} words, wanted {lo}-{hi}")
        attempts.append({"errors": errors, "words": total, "usage": r.usage.model_dump() if r.usage else None})
        if not errors:
            break
        # Tell the model what failed and let it try again.
        messages += [{"role": "assistant", "content": text},
                     {"role": "user", "content": "The checker refused this:\n- " + "\n- ".join(errors) + "\nFix it and answer again."}]

    result = {"model": MODEL, "corrected_transcript": corrected, "plan": plan if attempts and "errors" in attempts[-1] else None,
              "passed": bool(attempts and attempts[-1].get("errors") == []), "attempts": attempts}
    json.dump(result, open(out, "w"), indent=2, ensure_ascii=False)
    print("PASSED" if result["passed"] else "FAILED", json.dumps(attempts[-1])[:300])
    if result["plan"]:
        for l in result["plan"]["lines"]:
            print(f"  [{l['beat']}] {l['spoken']}")
        print("  place:", result["plan"]["place"], "| why:", result["plan"]["why"])


if __name__ == "__main__":
    main()

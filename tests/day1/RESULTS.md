# Day-1 tests (26 Oct 2026, evening)

Spend: about $0.03 of the Meta credit.

1. **Muse Spark picks quotes (pass).** Chapter IX of Williams (7,374 tokens in) -> 5 excerpts as strict JSON with
   place, film reason and picture idea. All 5 quotes matched the book word for word (checked in code). 9 s.
   Output: `out/day1-spark-excerpts.json`. Script: `spark_excerpts.py`.
2. **SAM 3.1 on a grainy 1905-12 photo (pass).** Prompt "locomotive" on Ahrons Fig 45 (Swindon testing plant):
   one tight, correct box (404,424)-(1221,764) plus a mask, 2.5 s. Mask is encoded; decode with `@meta-sam/parser`
   next. Script: `sam_test.py`.
3. **Muse Voice Transcribe (pass, with a flaw).** Synthetic 13 s voice note, made as OGG Opus like WhatsApp, then
   converted to 16 kHz mono WAV with ffmpeg: transcript correct, but it repeated some words ("Swindon Works Swindon
   works", "the the", "with men with men") in DIARIZATION mode. The review-and-correct step is needed; also try
   another mode and real human speech.

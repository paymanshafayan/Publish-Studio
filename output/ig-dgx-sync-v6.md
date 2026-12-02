# ig-dgx V6 — subtitle sync + loudness fix (2026-12-02)

## Deliverable
`C:\Jinus-Media\arena-ig-dgx-sync-v6-final.mp4`
1080x1920, 60 fps, 55.819 s, SHA256 `49269d5d689ee01a217810578e8337defeac047d9ecee008afad1fc1795ba732`, full decode OK.

Underlying clean (no burned subs): `C:\Jinus-Media\arena-ig-dgx-sync-v6-clean.mp4`
Audio mix: `C:\Jinus-Sandbox\ig-dgx-sync-v6.wav` (identical AAC stream in clean and final: md5 12baf5ef...)

## What was wrong before (measured, not guessed)
1. **Vocabulary timing drift** — the old subtitle was built from a transcript whose word times ran up to ~1.2 s early after 15 s. Reference: `bulduk` was 33.26-34.34 in the old file.
2. **Uneven loudness** — 5 of the 15 sentence clips were 12-19 dB quieter than the rest (TTS hiccup). That is the "volume goes up and down" the user heard.
3. **Sentences misplaced** — sentence blocks sat 0.1-1.5 s late against the Persian sentence boundaries; one sentence (Yöntem şöyle) was ~1.5 s late.
4. **Karaoke highlight broken** — the ASS colour was written in the wrong channel order (blue-instead-of-gold), so no word ever lit up.

## What changed in V6
- Speech re-laid sentence by sentence against the Persian source boundaries (measured with RMS onsets on `instagram_DgXqLayBsH1.mp4`):
  0.00 hook | 6.55 | 9.35 | 13.35 | 15.80 | 19.68 | 21.55 | 22.38 | 27.25 | 32.25 | 35.12 | 44.05 | 46.50 | 47.84 | 50.55 | 52.90
- Each clip normalised to the same speech RMS (target 0.075) with a soft limiter; measured result is **±2.5 dB across all sentences** (was up to 19 dB).
- Timing solved per clip with `atempo` so each sentence ends before the next Persian sentence starts (no overlap).
- Karaoke rebuilt **word by word from Groq Whisper `whisper-large-v3` timestamps taken on this exact audio** (74 words), gold FFD700 highlight, Anton 78 px, margin V 390.
- Verified highlights present in rendered frames at 1.0 / 8.0 / 17.0 / 47.5 / 54.2 s.

## Files
- `output/ig-dgx-v6-karaoke.ass` — final karaoke subtitle (74 events / 24 caption blocks)
- `C:\Jinus-Sandbox\ig-dgx-v6.ass` — same file on Windows
- `C:\Jinus-Sandbox\v6final2-groq.json` — word timings measured from the final render

## Method note
Groq's connector inside Jinus was used (endpoint `/api/studio/editor/transcribe`, model `whisper-large-v3`, `timestamp_granularities[]=word`). The direct Groq key in the local vault answers HTTP 403, but the app route works, so all timings come from there.

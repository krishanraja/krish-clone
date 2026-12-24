# Strategy: a clone people who know Krish cannot tell apart

Written 2026-10-29 from every folder Krish named, the code of the three repositories he pointed to, each platform's current guidance, and measured runs on real samples. Numbers are measured unless marked as an estimate.

## The gaps and where each stands

| Gap | Status |
|---|---|
| The episodes are finished edits with music beds; the clone would learn the music | **Handled in code.** Beds are detected in the pauses and rejected; separated audio is never promoted. The approved short measured 0 clean minutes. |
| Not enough clean voice (PVC: 30 min minimum, 1 to 3 hours best) | **Measured by `clone inventory`; closed by Krish's voice session.** Estimate before the first full run: 20 to 40 clean minutes. The reading script is built (`docs/CAPTURE.md`). |
| HeyGen's twin needs its own take, not old footage | **Smaller than first thought:** HeyGen now asks for about 30 seconds, one continuous take, plus a spoken consent code. `clone twincheck` pre-flights it. Closed by one short shoot. |
| No test for "indistinguishable" | **Closed.** Speaker similarity calibrated on real voices; blind A/B pack and scorer. |
| content-watcher's face code cannot pick training stills | **Closed.** ArcFace identity, pose, sharpness, exposure, cut-off, pose-spread selection. |
| insightface needs a compiler on Windows | **Closed.** The same models run on onnxruntime, with checked parity. |
| Tall and wide cuts would double count minutes | **Closed.** Repeats are found acoustically and skipped. |
| Identity needed photos from folders not yet approved | **Closed.** The gallery defaults to the dominant face in the approved source. |
| Thresholds were guesses | **Calibrated** on other voices and other faces (`docs/EVALUATION.md`). |
| Every clone take reached Krish's ear, good or bad | **Closed in code, 2026-12-04; not yet trusted.** `clone gate` scores each take for identity and delivery against his real clips and measures its agreement with his own pass or fail labels (`docs/GATE.md` says when it may be trusted). He labelled the round 5 to 7 takes on 2026-12-07, all fails; no run of the gate on them is recorded. It runs on his home computer and needs takes he passes. |
| Whether his voiceprint could tell him from his clone | **Harness built, 2026-12-04; not run.** `clone gate --phrases` against a bar declared in `config/gate.json` before any run. A weak factor only, whatever it reads (`docs/GATE.md`). |
| No test that a generated face is still him | **Closed in code, 2026-11-15.** `clone likeness` judges any generator's stills or video against his own photos: fidelity, drift within a clip, the face staying in shot (`docs/EVALUATION.md`). Tested on synthetic faces; his own baseline (an existing HeyGen video against his seed photos) runs at home. |

## A finding worth acting on

The workspace already holds a cloned voice called "Krish". Its free preview scores **0.41** against his real voice, where his own clips score 0.74 to 0.84 and ten other men -0.24 to 0.20. It is not him yet. The Professional Voice Clone from clean audio is the fix. Krish judges a clone on his own say-so (Ruling, Krish, 2026-11-15), with the A/B test as optional evidence; on 2026-11-15 he approved the ElevenLabs voice "Krish Remix", not this one (`docs/REGISTRY.md`).

## Outside repositories evaluated

| Repository | Verdict | Why |
|---|---|---|
| contentarchives | Its approach, reused | insightface buffalo_l (ArcFace) over his library with a 0.55 threshold measured on it. It never scored quality; this engine does. |
| cmusatyalab/openface | Replaced, two ideas kept | nn4.small2 (about 93% on LFW), no pose, dlib on Windows. Kept: the largest face is the subject; accept by distance to a gallery. |
| debpalash/VoiceStudio | Ideas only | AGPL. Its pipeline ideas informed this one; SpeechBrain ECAPA (Apache-2.0) does the speaker scoring here. |
| Anil-matcha/Open-Generative-AI (2026-11-15) | Not adopted | A studio over the MuAPI aggregator: the same model families Higgsfield already reaches, his face sent to a new processor for any identity work, and no local path that holds a face. It exposed the missing likeness test, now `clone likeness` (`docs/GENERATORS.md`). |

## Phases and gates

1. **Inventory** (no spend). `clone inventory` on 3 Posts. Gate: Krish reads `inventory.md`.
2. **Library** (no spend). `clone harvest` into Krish Clone - Assets.
3. **Capture** (no spend). The voice session from `reading-script.md`; the twin take, passed by `clone twincheck`.
4. **Train and judge** (spend, each step approved when it happens). Upload the exported MP3s to a Professional Voice Clone; upload the twin take to HeyGen. Pass: Krish approves the clone on his own say-so, and it goes in the registry (`docs/REGISTRY.md`); `clone evaluate` and the blind A/B, where at most 60% of listeners pick the clone, are optional evidence (Ruling, Krish, 2026-11-15). Approved on 2026-11-15: the ElevenLabs voice "Krish Remix", and the HeyGen avatar "Krish Raja" with its voice "Krish Voice"; since then the ElevenLabs voice "Krish v2" (2026-11-17) and six generated headshot stills (2026-11-18), the full list in `docs/REGISTRY.md`. Each finished piece made with them still comes to him before it goes out.

Every consumer of a `higgsfield` likeness entry checks the file it is about to use against the entry's sha256 (`clone registry verify`, `docs/REGISTRY.md`): the entry approves those exact bytes and nothing else, so an edited or re-encoded still waits for his approval of the new file.

## Still open, and why

- Only Krish can record the voice session and the twin take, and approve each upload.
- The first full run on 3 Posts happens on a home computer: Drive's connector cannot move videos over 10 MB into a cloud session.
- The North Star was set on 2026-11-29 (`docs/NORTH_STAR.md`) and has never been measured. The blind A/B takes "cannot tell" as an answer and prints the North Star share beside the pass rule (`docs/EVALUATION.md`), so the first judging can give the first reading.
- No voice passes his ear: the blind listen of 2026-12-07 failed all 16 Krish v2 takes (`docs/GENERATORS.md`), so phase 4 needs the Professional Voice Clone.

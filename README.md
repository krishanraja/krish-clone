# krish-clone

Builds Krish's voice and likeness training library from his own recordings and photos, on his own machine, then hands it to ElevenLabs and HeyGen in the shape each one asks for, and judges the clones that come back. It measures the gaps instead of guessing them.

**The outcome:** a clip of Krish that people who know them cannot tell is generated, at a fraction of the cost of filming it ([`docs/NORTH_STAR.md`](docs/NORTH_STAR.md)). It is judged by the share of blind judgements that cannot tell the two apart. Where that stands, and the one next step, are in [`NOW.md`](NOW.md).

In Krish's AI second brain it is an engine. It lets him appear in more pieces than he can record, with his consent bound to the exact file he approved, so it serves his first job: organising the mundane, here the recording he should not have to repeat for every piece.

Nothing here uploads or spends a credit. Every upload, clone or generation is a manual step Krish approves when it happens.

## Its job in the fleet

Three roles, and what each frees Krish to do:

1. **The identity and consent layer.** `config/synthetic-approvals.json` is the only place a synthetic Krish is authorised, each entry with his exact words and the sha256 of what he approved. content-engine's `ve lint` reads it live from main and refuses any piece that uses a synthetic voice or likeness without a matching entry. This is what lets him ship voiceover shorts without recording each one, and face-led covers from approved generated headshots, knowing nothing unapproved can slip in. The narration voice he approved failed his own ear on 2026-12-07 (`docs/REGISTRY.md`), so voiceover shorts wait for a better one.
2. **The likeness and voice judge for any generator.** `clone likeness` and `clone evaluate` measure a generator's stills, video or audio against his own photos and recordings, locally, uploading nothing. This is what lets him try a new generator safely: it is judged the same way as the routes he already uses before it joins them.
3. **The training library.** The voice and face material harvested from approved sources, in the shape each platform asks for, so a better clone can be trained when he chooses to spend on one.

## Commands

| Command | What it does |
|---|---|
| `clone doctor` | Checks ffmpeg, the extras, the face models, the approved source folders and the library folder. |
| `clone sources [approve\|reject ID --local-path P]` | Lists sources; Krish approves one at a time. |
| `clone inventory PATHS --source ID --out LIBRARY` | Measures everything; writes only `manifest.json` and `inventory.md`. |
| `clone harvest PATHS --source ID --out LIBRARY` | Also writes clean voice segments (48 kHz WAV) and chosen face stills. |
| `clone script PATHS --source ID --out FILE` | The reading script for the voice session, from his own scripts. |
| `clone export elevenlabs --library L --out DIR` | 30 minute MP3s at the PVC spec (192 kbps, about -20 LUFS, -3 dB peak). |
| `clone twincheck VIDEO --gallery PHOTOS` | Pre-flight for a HeyGen Digital Twin take: ready or reshoot, with reasons. |
| `clone evaluate --real ... --clone ...` | Speaker similarity of a clone against Krish's own spread. |
| `clone gate --real ... --takes ... [--labels L]` | The take gate: each clone take scored for identity and delivery (pitch range, speaking rate, pauses) against his real clips, one JSON report per take, and agreement with his own pass or fail labels. `docs/GATE.md` says when it may be trusted; it is not trusted today. |
| `clone label-sheet --takes ... --out FILE.csv` | The empty `take,label` sheet Krish fills with pass or fail for `clone gate --labels`: one row per take, the names the gate uses, never overwritten (`docs/GATE.md`, "Labelling takes"). |
| `clone gate --real ... --phrases ... --clone ... --stock ...` | Whether his voiceprint separates him from his clone and stock voices, against a bar declared before any run; a weak factor only. |
| `clone likeness --real ... --clone ...` | Face identity of generated stills or video against Krish's own spread: fidelity, drift within a clip, the face staying in shot. Any generator, judged the same way, uploading nothing. |
| `clone faceprofile PHOTOS --out DIR` | Everything measurable about his face across his own photos: landmark geometry, colour, expression and how each varies. Writes only outside this repository. |
| `clone abpack` / `clone abscore` | Blind A/B pack for people who know him, and its score. |
| `clone abpanel` / `clone abrecord` / `clone abscore --record` | Optional: one shuffled page of pairs per listener, their answers recorded back, and a scored record Krish may approve. His own say-so is enough without it. |
| `clone registry [list\|check\|add\|withdraw]` | The synthetic voices and likenesses Krish has approved, on his own say-so or a scored record (`docs/REGISTRY.md`), which content-engine reads live. `list` shows under each one how it did when he listened. |
| `clone registry verify FILE...` | Read only: recomputes each still's sha256 and says whether it is an approved Higgsfield still; exits 1 if any file is not. |
| `clone speech check --text FILE --receipt FILE` | Whether a synthetic voice may say these exact words: 0 only when their `check_voice` pass is bound to them by sha256 (`docs/REGISTRY.md`). |

## Install and first run (Windows home computer)

```powershell
git clone https://github.com/krishanraja/krish-clone "$env:USERPROFILE\dev\krish-clone"
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\dev\krish-clone\scripts\install-krish-clone.ps1"
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\dev\krish-clone\scripts\run-first-sources.ps1"
```

It lives with the rest of the Make Your Mind Up machinery: code in `%USERPROFILE%\dev\krish-clone`, runtime in `%LOCALAPPDATA%\makeyourmindup\krish-clone\` (`config/studio.json`).

Already installed, or no git on the computer? `scripts/bootstrap.ps1` is the same install in one paste: it updates the clone in that folder when there is one, and never makes a second.

## Read next

- `docs/NORTH_STAR.md`: the number everything here serves, its deadline and what counts.
- `docs/QUALITY_MANUAL.md`: before you change or judge any part, what good is, what checks it and its last real reading.
- `docs/STRATEGY.md`: the gaps, what closed them, and what only Krish can supply.
- `docs/RUNBOOK.md`: the exact home computer commands, from install to judging a clone.
- `docs/CAPTURE.md`: the voice session and the twin take, against each platform's current guidance.
- `docs/GATE.md`: the take gate, how it is trusted against Krish's own labels, and the voiceprint harness.
- `docs/EVALUATION.md`: how "indistinguishable" is measured, with the calibration numbers, and what Krish approves (his own say-so is enough).
- `docs/REGISTRY.md`: the registry of approved clones (ten: three voices, one avatar and six headshot stills, approved 2026-11-15 to 2026-11-18), which of them failed his ear, its format, and how other repositories read it.
- `docs/GENERATORS.md`: the bar a new image or video generator must clear, every narration voice tried and why each failed, and the headshot round log.
- `docs/ARCHITECTURE.md`: stages, rerun behaviour and the decisions behind them.
- `docs/HARNESS_CONTEXT.md`: generated by ai-harness, the sources and checks for administering this repository.
- `NOW.md`: where it stands and what is next; older status is in `docs/history/LOG.md`.

## Tests

```sh
python -m unittest discover -s tests -t . -v
```

With the CI extras installed (content-watcher, numpy, OpenCV and onnxruntime, as `.github/workflows/tests.yml` does), 116 tests ran on 2026-12-24, 2 of them skipped. The gate's tests use synthetic numpy voices and a stand-in for the speaker model. Without content-watcher 7 test modules cannot import, so a bare checkout is not a test run.

The quality manual has its own check, which needs only Node and also runs on every pull request:

```sh
node scripts/check-quality-manual.mjs --self-test && node scripts/check-quality-manual.mjs
```

Generated tones, noise and stub images only; no face or voice of Krish's enters this repository (it is public, and CI refuses media files).

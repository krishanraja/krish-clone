---
repo: krishanraja/krish-clone
product: krish-clone (voice and likeness training library)
as_of: 2026-12-10
head: 507670c
lifecycle: building
production_url: none (runs on Krish's own machines)
state_doc: README.md
history_log: docs/history/now-notes/
truth_files: [docs/NORTH_STAR.md, config/sources.json, docs/STRATEGY.md]
authority_order: [docs/NORTH_STAR.md, AGENTS.md, docs/STRATEGY.md, README.md]
steward: https://github.com/krishanraja/ai-harness/blob/main/docs/steward/RUNBOOK.md
---

# krish-clone: where it is right now

## What it is

The engine that builds Krish's voice and likeness training library from his own recordings and photos, on his own machine, exports it in each platform's format and judges the clones that come back. See `README.md`; the reasoning is in `docs/STRATEGY.md`.

## Where it is right now (as of 2026-12-10)

<!-- north-star-state {"week_of":"2026-11-30","week_target":null,"current":null,"current_as_of":null,"current_source":null,"urgency":4,"urgency_reason":"not measured yet; ladder pending its first reading"} --> **North Star number: U4, not measured.** Share of people who know Krish who cannot tell the generated clip from the real one: not measured yet, on the way to 90% by 22 February 2027. Measuring it comes first.

- krish-clone points to ai-harness krish-voice through live/krish-voice.json; clone script reads the kill list live at one pinned commit, reports every hit in a .voice.json beside the script and stops (exit 2, no script written) when it cannot read it; clone speech check lets a registered synthetic voice say only text whose check_voice pass is bound to it by sha256, and the registry's new speech field says so; the take gate's delivery targets record that voice-profile.md gives no acoustic delivery numbers to cite. (2026-12-10)
- Krish listened blind to 16 Krish v2 takes and marked all 16 "doesn't sound like me", the 17 November approved take included; take 12 was his nearest. Recorded in docs/GENERATORS.md with the labels in docs/labels/2026-12-07-rounds-5-7.csv; GATE.md and REGISTRY.md note what it means. The designed voice route is closed; the Professional Voice Clone from his own recordings is next. (2026-12-07)
- C:\Users\krish\dev was flattened to dev\<repo> (mirrors GitHub; worktrees in <repo>\.wt, non-repo material in dev\_workspace, tools in dev\_vendor); this repo's live paths, config roots and the tests that pin them now point there. (2026-12-06)
- `clone label-sheet --takes <folder> --out <file.csv>` writes the empty `take,label` sheet Krish fills for `clone gate --labels`: one row per take, the same file discovery and names as `clone gate --takes`, sorted, never overwritten, refused inside this repository. The label loader now skips a blank label (counted as `left_blank` in the gate summary, never read as a label) and reads a CSV Excel saved with a byte order mark. docs/GATE.md and docs/RUNBOOK.md carry the numbered "Labelling takes (Krish, about 5 minutes)" steps; README lists the command. 6 new tests on synthetic file names. No ElevenLabs or HeyGen call, no upload, no spend, no media committed (Ruling, Krish, 2026-12-04: he labels clone takes to calibrate the gate). (2026-12-05)
- each clone gate take report now carries `file` and `sha256`, so content-engine's ve refuses a take the gate failed, matched by its bytes. (2026-12-04)
- `clone gate` is built and tested on synthetic numpy voices only. It scores each clone take against Krish's real clips for identity (ECAPA, the `clone evaluate` rule) and delivery (pitch range, speaking rate, pause rhythm), writes one JSON report per take and a summary, and with `--labels` (his typed pass or fail per take) reports how often it agrees with him; it is trusted only at 80% agreement over at least 10 labelled takes. `clone gate --phrases` measures whether his voiceprint separates him from his clone and stock voices, against a pass bar declared in `config/gate.json` on 2026-12-04 before any run, and always reports the voiceprint as a weak factor only. Every threshold is in `config/gate.json`. 83 tests with the CI extras (16 new). Docs: `docs/GATE.md`, README, STRATEGY, ARCHITECTURE, RUNBOOK, EVALUATION. No ElevenLabs or HeyGen call, no upload, no spend, no media committed (Ruling, Krish, 2026-12-04: do all of the voice-fleet work and merge everything to main with updated docs). (2026-12-04)
- the North Star is set, with its number and a ladder pending its first reading (Krish asked Claude to set it on 2026-11-29). (2026-11-29)
- the North Star now names what it serves above it (the Serves line Krish approved on 2026-11-29), so the auditor's vision check can trace its number to the Ikigai or the priority ladder. (2026-11-29)
- `clone registry verify FILE...` recomputes each still's sha256 and says whether it is an approved Higgsfield still in config/synthetic-approvals.json, read only, exiting 1 if any file is not; every other registry action refuses an extra positional argument before it writes (docs/REGISTRY.md, "Checking a still before use"). The README now says the repository's job in the fleet: the identity and consent layer, the likeness and voice judge, and the training library. The test count: the CI suite (.github/workflows/tests.yml, which installs content-watcher, numpy, OpenCV and onnxruntime) runs 67 tests, 66 pass and 1 is skipped (insightface not installed); the older lines giving 28, 47 and 57 are dated history, not the current count. Without those extras the suite cannot import 8 test modules, so a bare checkout is not a test run. No ElevenLabs, HeyGen or Higgsfield call, no upload, no spend. (2026-11-29)
- documentation checked against the code and brought up to date. The README says the repository's place in Krish's AI second brain (an engine that serves organising the mundane), lists docs/GENERATORS.md and gives the current registry (ten approvals: four voices and six headshot stills) and test count (67 with the CI extras, 66 pass and 1 skipped). docs/ARCHITECTURE.md now covers faceprofile, speaker, panel, registry and runtime paths; STRATEGY, EVALUATION and GENERATORS name the approvals made after 2026-11-15. Every relative link and repository path in the docs resolves, apart from content-engine and ai-harness paths named as theirs. NOW.md still carries the older test counts (28, 47, 57) as dated history. No ElevenLabs, HeyGen or Higgsfield call, no upload, no spend. (2026-11-29)
- six generated headshots approved and in the registry by file hash (1 with broader shoulders, 3, 4, 5 loft window, 6, plus the original 1); all filed to his brand kit. (2026-11-18)
- Krish approved four generated headshots, now in the registry by file hash (Higgsfield stills are a new likeness platform); clone likeness against his 59 photos matched his verdict on all six; still 2's chin edit measures longer but stays below the pass line. (2026-11-18)
- round 2 of the stills loop measured the headshot bank against his face profile from 59 photos; geometry holds, skin redness was the shared fault and a free local colour pull fixes most of it. (2026-11-18)
- six generated headshots for face-led covers measured with clone likeness; all pass identity (0.734 to 0.787 against a real floor of 0.698), so the surgical loop for the last 10% is written into docs/GENERATORS.md. (2026-11-17)
- clone faceprofile measures and aggregates his face (landmark geometry, colour, expression, spread) across his own photos and writes only outside the repository; first run on the nine top-level photos counted all nine as him. (2026-11-17)
- docs/GENERATORS.md now logs, round by round, how the Krish v2 recipe (eleven_v3, tags, +15%) failed on a whole 90-second script on 17 Nov: every generation id, setting, length, cost and Krish's verdict, what is established, what is only suspected, and the fixes to try in order. Krish recorded that piece himself. (2026-11-17)
- Krish approved ElevenLabs "Krish v2" (EWMCMyM8o9ZcYCijk7nx), a Voice Remix of Krish Remix with softer T's, as his best narration voice so far: on eleven_v3 with audio tags, the chosen take sped up 15% (docs/GENERATORS.md). It is in config/synthetic-approvals.json as krish-voice-elevenlabs-v2 with his exact words; Krish Remix stays approved as the backup. Voices designed from a text description were rejected as different people. Spend on test takes: 1,356 ElevenLabs credits, plus one voice-design round and a 1-second sandbox run whose costs were not reported. (2026-11-17)
- Open Generative AI (Anil-matcha, commit fd7dd92) was evaluated and not adopted: it is a studio over the MuAPI aggregator reaching the same model families Higgsfield already does, any identity work would send his face to a new processor, and its local engines hold no identity (`docs/GENERATORS.md`). The gap it exposed is closed in code: `clone likeness` judges any generator's stills or video against his own photos for fidelity, drift within a clip and the face staying in shot, uploads nothing, and was tested on synthetic faces only. Nothing installed from it, no ElevenLabs or HeyGen call, no upload, no spend; 57 tests pass. (2026-11-15)
- `config/synthetic-approvals.json` is the registry of synthetic voices and likenesses Krish has approved, and it holds three, each approved on his own say-so on 2026-11-15 with his exact words: `krish-voice-elevenlabs` (the ElevenLabs voice "Krish Remix", not the older voice named "Krish"), `krish-avatar-heygen` (the HeyGen avatar group "Krish Raja") and `krish-voice-heygen` (its voice "Krish Voice"). Krish approves a synthetic voice or likeness of himself on his own say-so, so no listening panel is required (Ruling, Krish, 2026-11-15); each finished piece made with these still comes to him before it goes out. Each entry names its basis (`own_say_so`, or `scored_record` for the optional panel route), the platform's own name and its id in `platform_ref`, a reference and never a secret, held to the shape of that platform's ids; clone names still refuse an id shape. `approved_sha256` is the sha256 of a canonical description of exactly what he approved, which any reader can recompute (`docs/REGISTRY.md`). `clone registry add` takes either route. The listening panel (`clone abpanel`, `clone abrecord`, `clone abscore --record`) stays as an optional tool (`docs/EVALUATION.md`). No ElevenLabs or HeyGen call, nothing trained, uploaded, sent or spent; 47 tests pass. (2026-11-15)
- the branch sweep takes an approved list (branch@sha) on a hand run and deletes each named branch only at that exact commit, skipping and logging anything else; the weekly run is unchanged. Copied from ai-harness's canonical script and workflow. (2026-11-15)
- A weekly branch sweep (`.github/workflows/branch-sweep.yml`, Sunday 03:17 UTC, and by hand) deletes every remote branch whose work is already on main and lists each branch it keeps with why: unmerged work, an open pull request, protected (Ruling, Krish, 2026-11-15). The script is `.github/scripts/branch_sweep.py`, copied unchanged from ai-harness, which holds the canonical copy. (2026-11-15)
- `config/sources.json` holds a new approved source, `library`, the library folder's own recordings, with Krish's words of 2026-11-14 ("I approve 5.7, add the library source"). Inventory only: nothing uploaded, cloned or spent, no ElevenLabs or HeyGen call. No other source changed. (2026-11-14)
- closeout notes now fold into NOW.md on the default branch (.github/workflows/closeout-fold.yml runs the harness's own fold, after checking the hook is the ai-harness copy by sha256). (2026-11-14)
- **Built and merged to main:** sources gate, voice and face measurement with caching, auto identity gallery, acoustic repeat detection, library, inventory, reading script, ElevenLabs export, HeyGen twin pre-flight, evaluation and blind A/B, and the raw audio dump (`scripts/dump-raw-audio.ps1`). 28 tests pass; CI runs them.
- **Approved sources:** `episodes`, the 3 Posts folder (Krish, 2026-10-29), and `inbox`, the Video Engine Inbox of raw takes (Krish, 2026-10-31). Everything else is pending.
- **The recordings and photos exist.** The library folder on Drive (`Krish Clone - Assets`, read by name and count on 2026-11-14, no file opened) holds:
  - `Video`: two phone takes (2026-10-31).
  - `voice/uncompressed`: the two "Krish Voice Clone" recordings and 31 WAVs, one per raw Inbox take (2026-10-31; the dump has run, its `raw-dump.csv` is in `voice/Krish Voice Corpus`).
  - `voice/compressed`: 33 M4A copies of those (2026-11-07).
  - `voice/archive`: one long raw WAV, about 400 MB (2026-11-06), and one interview MP3.
  - `voice/Krish Voice Corpus`: his written corpus and manifests for the reading script.
  - `Photos`: six headshots made on 2026-11-13 at the top, with three older photos; everything else in `Photos/All other photos` (rubric: `docs/CAPTURE.md` section 3).
- **Proved in a cloud session on real samples** (two audio files, three photos, a test video built from them): numbers in `docs/EVALUATION.md` and `docs/STRATEGY.md`.
- **Reading script built** from 13 of his long scripts and transcripts: 7,057 unique words, about 47 minutes, plus free talk to 75.
- **No credits spent.** The existing "Krish" voice on ElevenLabs scores 0.41 against his real voice (his own clips: 0.74 to 0.84).

## What changed recently

- 2026-11-15 the likeness test is how any new image or video generator is now judged against the current HeyGen route before it joins it.
- 2026-11-14 Krish approved the library folder's own recordings as a source (decision 5.7), inventory only; the runbook gives the inventory command.
- 2026-11-14 Stranded work landed (the raw audio dump of 31 Oct, the photo-seed rubric of 13 Nov); NOW.md and the runbook say what the library holds and give the exact home-computer commands.
- 2026-11-13 Photo seeds for HeyGen looks: ten current, sharp, single-subject photos at the top of `Photos`, judged against HeyGen's photo guidance (`docs/CAPTURE.md` section 3).
- 2026-10-29 First build, and the first source (`episodes`, the 3 Posts folder) approved by Krish.
- The closeout notes behind these lines are kept verbatim in `docs/history/now-notes/`.

## What is next and what is waiting on Krish

- Next (2026-12-10): before the next ElevenLabs or HeyGen generation in his voice, the session runs check_voice on the exact words, writes the receipt and runs clone speech check, with Krish's yes for the call itself.
**Next action: the free local evaluation, on a home computer.** It reads face and voice media, so it runs only on Krish's machine; a cloud session never touches those files. The exact commands are in `docs/RUNBOOK.md`, "Next: the free local evaluation":

1. Install or update, then `clone doctor`.
2. Inventory, then harvest, the two approved sources (`episodes`, `inbox`).
3. `clone twincheck` on each of the two phone takes, against the headshots.
4. `clone evaluate`: his own spread from the harvested clips, and any clone audio judged against it.

The recordings that sit in the library itself (the two "Krish Voice Clone" recordings, the phone takes, the long raw WAV) are not inside an approved source, so inventory and harvest of them wait for that folder to be approved as a source, which only Krish does; `twincheck` and `evaluate` need no source.

Spend stays behind Krish's yes, asked for when it happens: the ElevenLabs Professional Voice Clone upload and the HeyGen likeness (twin or photo looks).

Also Krish's: the North Star.

- North Star check (2026-12-10): holds.

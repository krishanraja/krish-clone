# Quality manual

**What this repository makes.** The training library for Krish's synthetic voice and likeness, the checks that judge what other tools generate from it, and the register of what he has approved. It generates nothing itself.

**What 11 out of 10 means.** Take one fixed 90-second script of seven paragraphs, with numbers and formal words, and four takes of each paragraph. The take gate agrees with Krish on at least 80% of the takes he passes and 80% of those he fails. Then the best takes are shuffled with his own recordings: he cannot pick them out, and at least 10 people who know him, judging 10 pairs each, fail to tell in 90% of answers. The 80%, the 10 by 10 and the 90% are this repository's own numbers (`config/gate.json`, `docs/EVALUATION.md`, `docs/NORTH_STAR.md`). The four takes come from the fix list in `docs/GENERATORS.md`. Putting them together as one test is this manual's proposal.

**Where it stands, 24 December 2026.** The stills work: six headshots are approved. The voice does not: all 16 takes of the narration voice he approved failed his blind listen on 7 December. No one who knows him has judged a clip, so the [North Star](NORTH_STAR.md) of 90% by 22 February 2027 has never been read. How many clean minutes of his own voice exist is not recorded.

## How to use this

1. Pick a part and read its entry, then the document it links to. That document holds the rule.
2. Follow [The loop](#the-loop). Change one thing.
3. Prove it with the named check, then with the named judge.
4. Write the reading into **Last result** with its date. If something got through, add a row to the misses table.

"Blocks the merge" means `.github/workflows/tests.yml` runs it on every pull request, on invented voices and faces only. His real voice and face never enter this public repository or CI. The commands under "Run by hand" are the ones that meet his real recordings, on his home computer ([RUNBOOK.md](RUNBOOK.md)). `python -m krish_clone` is the installed command `clone` written out.

## The parts

### Narration voice

The generated voice that would read a script for him. [GENERATORS.md](GENERATORS.md) holds every voice, round and take tried.

- **Bar.** A whole 90-second script, heard blind, in which he passes every paragraph. The accent holds from the first line to the last. One good opening is not a pass.
- **Good.** None yet from a generator. The standard is his own recordings: their clean segments score 0.74 to 0.84 against his voice, where ten other men score -0.24 to 0.20 (`docs/EVALUATION.md`, 29 October 2026).
- **Bad.** "Krish v2". He approved one ten-second opening on 17 November 2026 (efbe6c4). The full script drifted to an accent he does not have the same day (958e3c1). That day's seven rounds, nearly all on this voice or the one it was made from, used about 16,000 credits and left nothing usable.
- **Check.** Run by hand: `python -m krish_clone evaluate --real <clips> --clone <takes>` for whether it is his voice at all, and `clone gate` for each take. None yet: accent. Pitch, rate and pauses are measured, and none of them is the thing that failed. It should compare each paragraph of a take with his own reading of the same paragraph.
- **Judge.** Krish, listening blind to shuffled takes. He passed one of these takes when he knew which it was and failed the same take when he did not.
- **Last result.** 7 December 2026: 0 of 16 takes passed (`docs/labels/2026-12-07-rounds-5-7.csv`). "finished the clips 12 sounds most like me but none really do" (Krish).
- **Raise it.** Train a voice on his own recordings (step 4 of "Phases and gates" in [STRATEGY.md](STRATEGY.md)). It costs an upload, a price nobody has quoted yet, and his yes. It also needs 30 clean minutes, so count those first. Then test it on the same seven paragraphs before he hears any of it.
- **Stop when.** He passes every paragraph blind. Leave a route after two full-script rounds with no take he passes. The two rounds are this manual's proposal, taken from the stills loop; the voice has never had a stop rule.

### Voice library and its clean minutes

The recordings that voice would learn from: `clone inventory` counts them, `clone harvest` cuts them, `clone export elevenlabs` packs them.

- **Bar.** At least 30 minutes of him alone with no music underneath, from sources he approved, each minute counted once. 30 is ElevenLabs' minimum for a trained voice; `krish_clone/report.py` calls 120 good.
- **Good.** The rule that finds music by listening in the pauses, so a bed under a whole file is still caught (`docs/ARCHITECTURE.md`).
- **Bad.** A finished episode short, measured in October 2026: 0 clean minutes, because of its music (`docs/STRATEGY.md`). Until 24 December the count itself was too high whenever two sources held different cuts of one recording, because each command compared only its own files.
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_voice.py`, `tests/test_library.py`, `tests/test_engine.py` and `tests/test_sources.py`: music, clipping, repeats, the export's format and refusal of any folder he has not approved. It misses how well the rules hold on his own recordings.
- **Judge.** A person listening to ten segments marked clean. No record says anybody has.
- **Last result.** Never recorded. The October estimate was 20 to 40 clean minutes.
- **Raise it.** Run step 2 of "Next: the free local evaluation" in [RUNBOOK.md](RUNBOOK.md) on the home computer. It is free, copies no media and is the one next step in [NOW.md](../NOW.md). Then listen to ten segments before trusting the total.
- **Stop when.** The inventory says 30 clean minutes. More of the same edits will not help; the recording session in [CAPTURE.md](CAPTURE.md) will.

### Take gate

`clone gate`: keeps a take that is not him from reaching his ear. [GATE.md](GATE.md) owns the rules, `config/gate.json` the numbers.

- **Bar.** Trusted when it agrees with him on at least 80% of at least 10 labelled takes, and on 80% of his passes and 80% of his fails counted separately.
- **Good.** It refuses a stranger's voice, a flat reading and a rushed one, each with its reason (`tests/test_gate.py`, invented voices).
- **Bad.** Until 24 December 2026 a gate that failed every take would have been trusted, because all 16 labels are fails. His sheet could not be read either: it says `take01`, and the gate looked for `take01.mp3`.
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_gate.py`, which holds an always-fail gate against his real sheet and expects it to be refused. Run by hand: `python -m krish_clone gate --real <clips> --takes <folder> --labels <sheet> --out <folder>`. Neither can show that it passes a take he would pass, because no such take exists.
- **Judge.** Krish's typed pass or fail. Nobody fills it in for him.
- **Last result.** No run on his takes is recorded, so it is not trusted. A verdict is advice and every take still reaches him.
- **Raise it.** Run it on the 16 labelled takes ([GATE.md](GATE.md), "Labelling takes"): free, and it shows whether it refuses what he refused. Next, add his passes as soon as a voice earns them.
- **Stop when.** `trusted` reads true. Do not tune the bands to 16 fails; that teaches it only to refuse.

### Blind test by people who know him

`clone abpack` and `clone abscore`, and the listening panel around them. This is the only way to read the North Star. [EVALUATION.md](EVALUATION.md) owns the method.

- **Bar.** At least 10 people who know him, 10 pairs each, and 90% of answers wrong or "cannot tell". The 90% is the [North Star](NORTH_STAR.md), set at Krish's request on 29 November 2026.
- **Good.** The score prints the North Star share and the older pass rule from the same answers, and leaves out rows nobody filled in (9cc26b5).
- **Bad.** Until 22 December 2026 the sheet took no "cannot tell", so against a perfect clone the reading would have stopped near 50%. An unfilled row counted as an answer.
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_panel.py` and `tests/test_engine.py`: the key stays apart from the pack, every listener has their own order, and an incomplete panel is refused. It cannot say whether the listeners know him well.
- **Judge.** The listeners. They did not make the clip and do not see the key.
- **Last result.** Never run.
- **Raise it.** Tell every listener that "cannot tell" is a real answer: people who only guess give about 50%. Then run it once, on the first voice Krish passes. It asks ten people for a few minutes each, and he approves the list and each message.
- **Stop when.** A reading of 90%. Do not run it on a voice he has already failed. Krish needs no panel to approve a voice (his ruling, 15 November 2026: "I am me so my say so goes here").

### Register of approvals

`config/synthetic-approvals.json`, read live by content-engine, whose `ve lint` refuses any synthetic Krish that is not in it. [REGISTRY.md](REGISTRY.md) owns the format.

- **Bar.** Every entry carries his exact words, the date and the hash of exactly what he approved. Nobody reads an approval without the later evidence.
- **Good.** The six stills: each entry is pinned to one file, so a cropped or re-saved copy is not approved.
- **Bad.** Krish v2 failed 16 of 16 on 7 December 2026, and until 24 December [REGISTRY.md](REGISTRY.md) still called it "his best narration voice so far".
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_registry.py`: each hash, each refusal, the table on the page against the register, and every sheet he marked tied to its entry (`config/listens.json`). Run by hand: `python -m krish_clone registry verify <still>` before a still is used, and `python -m krish_clone registry list`, which prints a failed listen under its approval. No check withdraws a failed voice, on purpose: only his words do.
- **Judge.** Krish alone.
- **Last result.** 24 December 2026: ten entries, all active, one marked as failing his ear.
- **Raise it.** Ask Krish whether to withdraw Krish v2 (`clone registry withdraw`). The cost: any piece whose spec carries that approval then fails `ve lint`, including a finished one if it is linted again. Next, agree that a failed listen puts that question to him the same day.
- **Stop when.** No active entry has failed a listen.

### Headshot stills

Generated headshots for covers. "The surgical loop" and "Round log" in [GENERATORS.md](GENERATORS.md) own the method; `clone likeness` and `clone faceprofile` measure.

- **Bar.** The still scores at or above the lowest 5% of his real photos against each other (0.711 on 18 November 2026), and he says it could pass for him.
- **Good.** `krish-still-higgsfield-1-shoulders`: one approved still, one change asked for in his words, approved on 18 November 2026.
- **Bad.** Still 5 of round 3, 18 November 2026: "Image 5 looks nothing like me" (Krish). It scored 0.637, under the line, and was dropped.
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_likeness.py`, `tests/test_face.py` and `tests/test_faceprofile.py` on invented faces. Run by hand: `python -m krish_clone likeness --real <photos> --clone <stills>`. It misses skin, hair, teeth, glasses and build.
- **Judge.** Krish, still by still, in his own words.
- **Last result.** 18 November 2026: on the six stills of round 3 the line agreed with him six times out of six. Six stills approved after five rounds.
- **Raise it.** Use the six on covers and note which one he picks each time. Make a new still only for a setting they do not cover, and edit the nearest one.
- **Stop when.** Now, unless a cover needs a look the six lack.

### Presenter avatar and the twin take

The approved avatar that presents to camera, its own approved voice ("Krish Voice"), and `clone twincheck`, which tests a phone recording before it is uploaded to make a better one. [CAPTURE.md](CAPTURE.md) has the shot list.

- **Bar.** A clip stays above his own likeness floor less 0.10 for its worst moments, with a face in 95% of frames. A twin take passes every check in `krish_clone/twin.py`: 30 seconds, 1080p, no cuts, his face to the lens, a quiet room.
- **Good.** None recorded here.
- **Bad.** An invented test, 15 November 2026: 2 of a clip's 10 seconds were swapped for a lookalike. Its middle score only moved from 0.877 to 0.873. Its worst moments fell to 0.627 and gave it away.
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_likeness.py` for drift and a lost face, and `tests/test_twin.py`, where a good invented take reads `ready` and a short, small, cut, silent one reads `reshoot` with each reason. Run by hand: `python -m krish_clone likeness` on a finished clip and `python -m krish_clone twincheck <take> --gallery <photos>`. Nothing measures lips, blinking or skin.
- **Judge.** Krish, on each finished piece before it goes out.
- **Last result.** Never recorded: no avatar clip has been scored against his photos, the avatar's voice has had no blind listen, and the two phone takes have not been checked.
- **Raise it.** Steps 3 and 5 of the free evaluation in [RUNBOOK.md](RUNBOOK.md): check the two takes and score one existing clip. Free, on the home computer. A take that passes then needs his yes for the upload.
- **Stop when.** One take reads `ready`. Do not reshoot for looks before it has been tried.

### Words he reads and words a voice says

`clone script` builds the reading script for the recording session. `clone speech check` lets a synthetic voice say only words that passed `check_voice`.

- **Bar.** Every generated sentence is tied by its hash to a pass on exactly those words. The reading script reports every banned phrase, read live from ai-harness.
- **Good.** One changed word and the pass no longer counts (`tests/test_voicerules.py`).
- **Bad.** The seven rounds of 17 November 2026 were generated before this repository asked for any check on the words. The guard came on 10 December (4753b94).
- **Check.** Blocks the merge: `python -m unittest discover -s tests -t . -v` runs `tests/test_voicerules.py`. Run by hand: `python -m krish_clone speech check --text <file> --receipt <file>`. It does not ask which voice will speak, so it does not notice a voice that is not registered.
- **Judge.** Krish, on the finished piece. `check_voice` belongs to Control Center and its rules to ai-harness.
- **Last result.** The script: 7,057 words from 13 of his long scripts, 29 October 2026 ([CAPTURE.md](CAPTURE.md)), before the banned-phrase check existed. No real use of the speech check is recorded.
- **Raise it.** Build the script again before the recording session, so its banned phrases are listed. Then have `clone speech check` take the voice's name and refuse one that is not active in the register.
- **Stop when.** The script reports no hits and he has read it once aloud.

## The loop

"The surgical loop" in [GENERATORS.md](GENERATORS.md) is the model: measure first, let him name the fault, change one thing, measure again, discard a drop, stop at his yes. It took the stills from 0 to 6 approved in five rounds. For any part here:

1. Write down the last real reading. If there is none, taking it is the change.
2. Change one thing. For a check, plant the fault first and see it caught, then keep that as a test.
3. Run `python -m unittest discover -s tests -t . -v` with the installs named in `.github/workflows/tests.yml`, and `node scripts/check-quality-manual.mjs`.
4. Anything that generates or uploads is spend. Quote it and get his yes for that one call (`AGENTS.md`, Rules).
5. Put takes to him blind and shuffled. Commit the sheet to `docs/labels/` with its row in `config/listens.json`.
6. Record the round in [GENERATORS.md](GENERATORS.md), failures included.

## Focus on

- Counting the clean minutes. It is free, it is the one next step in `NOW.md`, and the voice waits on it.
- A voice trained on his own recordings. Voices designed or remixed from a description are closed (`docs/GENERATORS.md`, 7 December 2026).
- The full script before he approves a voice (958e3c1).
- His passes as well as his fails. The gate cannot be trusted without them (`config/gate.json`).
- One panel, once a voice passes his ear. The North Star has had no reading since it was set on 29 November (`docs/NORTH_STAR.md`).

## Avoid

- Approving a voice on its opening. Approved and failed on the same day (efbe6c4, 958e3c1).
- Paying for more rounds with a voice that has failed. Seven rounds on 17 November, about 16,000 credits, nothing usable (`docs/GENERATORS.md`, failure log).
- Reading "approved" as "sounds like him" (`config/listens.json`).
- Generating a still again to fix one feature. Edit it; a new one loses what was right (`docs/GENERATORS.md`, "The surgical loop", step 3).
- Judging a generated face by the library's 0.55 floor. Five of six invented lookalikes cleared it (`docs/GENERATORS.md`, "The synthetic test").
- More tooling before a first reading. The blind test and the gate are built, and neither has met a real panel or a real take.

## Misses that became checks

| Date | What got through | What stops it now |
|---|---|---|
| 15 November 2026 | Lookalikes scored above the identity floor | Drift is judged against his own floor less 0.10; `tests/test_likeness.py` (6c84195) |
| 17 November 2026 | A voice approved on ten seconds drifted over the full script | no check yet here. content-engine defaults to his own recording until a voice passes a whole script |
| 17 November 2026 | The accent changed and no measure moved | no check yet |
| 17 November 2026 | Generated speech with unchecked words | `clone speech check`, by hand (4753b94) |
| 21 December 2026 | The blind test took no "cannot tell" and scored empty rows | `tests/test_engine.py`, `tests/test_panel.py` (9cc26b5) |
| 22 December 2026 | An old copy of a hash would have stopped `NOW.md` updating, and the installer made a second folder | `tests/test_layout.py` (9cc26b5) |
| 24 December 2026 | A gate that failed everything would have been trusted | `tests/test_gate.py`, on his real sheet |
| 24 December 2026 | His 16 labels matched no take file | `tests/test_gate.py` |
| 24 December 2026 | The register page called a failed voice his best | `tests/test_registry.py` holds the page's table to the register and the sheets |
| 24 December 2026 | Audio in two cuts, read by two commands, counted twice towards the 30 minutes | `tests/test_library.py` |

## Open

- **A session on the home computer:** the clean minutes, the two phone takes, one avatar clip and the gate on his 16 labels. All free.
- **Krish:** withdraw or keep the approval of Krish v2. Krish Remix, which it was made from, and the avatar's Krish Voice are approved too, and no blind listen of either is recorded.
- **Krish:** once the minutes are known, yes or no to the upload that trains a voice, or one recording session of about 75 minutes ([CAPTURE.md](CAPTURE.md)).
- **Krish:** how many takes he passes before the gate is trusted. The rule as written is met by one.
- **Any session here:** a measure of accent, and the voice's name in `clone speech check`.
- **ai-harness:** the generated North Star block in `AGENTS.md` still says the number is not set. It was set on 29 November.

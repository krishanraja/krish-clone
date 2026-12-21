---
repo: krishanraja/krish-clone
product: krish-clone (voice and likeness training library)
as_of: 2026-12-21
head: 507670c
lifecycle: building
production_url: none (runs on Krish's own machines)
state_doc: README.md
history_log: docs/history/LOG.md
truth_files: [docs/NORTH_STAR.md, config/sources.json, docs/STRATEGY.md]
authority_order: [docs/NORTH_STAR.md, AGENTS.md, docs/STRATEGY.md, README.md]
steward: https://github.com/krishanraja/ai-harness/blob/main/docs/steward/RUNBOOK.md
---

# krish-clone: where it is right now

## What it is

The engine that builds Krish's voice and likeness training library from his own recordings and photos, on his own machine, exports it in each platform's format and judges the clones that come back. See `README.md`; the reasoning is in `docs/STRATEGY.md`.

## Who it is for

Krish, so they can appear in more pieces than they can record; and content-engine, which reads the approvals registry before any piece uses a synthetic Krish.

## Where it is right now (as of 2026-12-21)

<!-- north-star-state {"week_of":"2026-12-21","week_target":null,"current":null,"current_as_of":null,"current_source":null,"urgency":4,"urgency_reason":"not measured yet; ladder pending its first reading"} --> **North Star number: U4, not measured.** Share of people who know Krish who cannot tell the generated clip from the real one: not measured yet, on the way to 90% by 22 February 2027. Measuring it comes first.

- **No voice here passes Krish's own ear.** They listened blind to 16 takes of "Krish v2" on 2026-12-07 and marked all 16 "doesn't sound like me", the take approved on 17 November included. The designed voice route is closed (`docs/GENERATORS.md`, "Blind listen"). The route left is the ElevenLabs Professional Voice Clone, trained on Krish's own recordings.
- **What that clone needs is not measured.** ElevenLabs asks for at least 30 minutes of clean speech. Krish's recordings are in the library folder and three sources may be inventoried, but no inventory result is recorded in this repository. That is the next step below.
- **Guard on every synthetic word** (2026-12-10): `clone speech check` lets a registered voice say only text whose `check_voice` pass is bound to it by sha256, and `clone script` reads the kill list live from ai-harness and stops when it cannot.
- **The take gate is built, not trusted.** `clone gate` scores identity and delivery; it needs 80% agreement with Krish over at least 10 labelled takes, passes among them. All 16 labels so far are fails (`docs/GATE.md`).
- **The registry holds ten approvals**: four voices and six headshot stills (`docs/REGISTRY.md`). content-engine reads it live.
- **100 tests ran in CI on `main` on 2026-12-20**, 2 skipped.

## What changed recently

- 2026-12-21 the documents were checked against the code. The blind test as built cannot take the North Star reading as written; see the hold and the check line below.
- 2026-12-10 the speech check and the live pointer to ai-harness `krish-voice` landed; no voice rules are copied here.
- 2026-12-07 Krish's blind listen failed all 16 Krish v2 takes, which closed the designed voice route.
- 2026-12-06 the local layout went flat: this clone's place is `dev\krish-clone` (`config/studio.json`).
- 2026-12-05 `clone label-sheet` writes the empty sheet Krish fills to calibrate the gate.
- 2026-12-04 `clone gate` was built, with every threshold in `config/gate.json` declared before any run.

Earlier changes are in `docs/history/LOG.md`.

## What is next and what is waiting on Krish

- Next (2026-12-21): a session on Krish's home computer runs `clone inventory` on the three approved sources (`docs/RUNBOOK.md`, "Next: the free local evaluation"; `run-first-sources.ps1 -Step inventory` for the episodes; free, no media copied); done when `inventory.md` states the clean voice minutes against the 30 minute minimum and this file carries the figure.
- Then: if there are 30 clean minutes, a session quotes the Professional Voice Clone and Krish says yes or no to that upload. If there are not, Krish records the voice session (`docs/CAPTURE.md`), which only they can do.
- Hold: the harvest of the library folder's own recordings. Krish approved inventory only; a yes naming the harvest clears it.
- Hold: the HeyGen twin. Run `clone twincheck` on the two phone takes; a take that passes goes to Krish for the upload yes, a fail means a reshoot.
- Hold: trusting the take gate. It needs labelled takes that Krish passes, which first exist once a voice sounds like them.
- Hold: the blind test has no "cannot tell" answer. A session adds it to `clone abpanel` and `clone abscore`, with tests, before the first judging.
- Standing rule (2026-12-10): before any ElevenLabs or HeyGen generation in Krish's voice, the session runs `check_voice` on the exact words, writes the receipt and runs `clone speech check`, with Krish's yes for the call itself.
- North Star check (2026-12-21): recalibration proposed. The number counts judges who "cannot tell", but the answer sheet takes only 1 or 2, and against a perfect clone a forced guess is wrong about half the time, so the target is out of reach as measured. Either the tool gains that answer (the hold above) or Krish restates the number.

## Read next

- `docs/NORTH_STAR.md`: the number, its deadline and what counts.
- `docs/STRATEGY.md`: the gaps, the phases and what only Krish can supply.
- `docs/RUNBOOK.md`: the exact home computer commands.
- `docs/GENERATORS.md`: what was tried, what failed and what is approved.
- `docs/GATE.md` and `docs/EVALUATION.md`: how a take and a clone are judged.

## Do not trust

- The `north-star` block in `AGENTS.md`: it says the North Star is not set. It was set on 2026-11-29. The block is generated, so ai-harness has to re-render it.
- `scripts/bootstrap.ps1` on a computer that already has the clone: it still installs into the old folder, `dev\makeyourmindup\krish-clone`, and would make a second copy. Update the clone in `dev\krish-clone` instead (`docs/RUNBOOK.md`). A session fixes the script's folder.
- "Approved" beside Krish v2 and Krish Remix read as "sounds like Krish". The approvals stand in the registry; the blind listen of 2026-12-07 is the later evidence.

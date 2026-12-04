# The take gate (`clone gate`)

Built 2026-12-04 (V02 and the V16 harness of the voice-fleet research). Krish asked for all of the voice-fleet work to be done and merged with updated docs (Ruling, Krish, 2026-12-04).

The gate stops a generated take that does not sound like Krish from reaching his ear. It reads only files already on his machine, writes only reports, and calls no platform: no ElevenLabs or HeyGen call, no upload, no spend.

**It runs on Krish's home computer.** His real clips and the clone takes live there and never leave it, and the reports name his clips, so `--out` must be a folder outside this repository. A cloud session cannot run it on real takes; the tests here run on synthetic numpy audio only.

Every threshold is in `config/gate.json`, never in code. Each report carries the sha256 of the config block it ran with, so a bar moved after a run shows.

## 1. Gating takes (V02)

```powershell
clone gate --real "<his real reference clips, 3 or more>" --takes "<a folder of clone takes>" --out "<a folder outside the repository>"
clone gate --real ... --takes ... --labels "<labels.json or labels.csv>" --out ...
```

Each take is judged against his real reference clips on two things:

| Check | Measure | Pass rule (config `takes`) |
|---|---|---|
| Identity | ECAPA speaker similarity to the centroid of his real clips (SpeechBrain, the model `clone evaluate` uses) | at or above the real floor: the 5th percentile of real Krish against real Krish, leave one out, minus `identity.margin` |
| Pitch range | semitones between the 10th and 90th percentile of the take's pitch | inside a band around the median of his real clips |
| Speaking rate | prominent peaks of the loudness envelope per second of speech, a stand-in for syllables | inside its band |
| Pause rhythm | share of the take spent in pauses of 0.15 s or more, and the median pause | each inside its band |

A band's half-width is the larger of `relative` times the real median and `absolute` (`takes.delivery.measures`). A take passes only when every check passes; each check in its report says its value, its band or threshold, and why it failed.

The output is one JSON report per take (`<out>\takes\<take file>.gate.json`) and a summary (`<out>\gate-report.json`) with the identity floor, the delivery bands, every verdict and the agreement. It never overwrites an earlier run. Each take report, and the summary's `gated` list, carries `file` and `sha256` (the sha256 of the take's bytes): content-engine's `ve ingest` and `ve file` match a take by those bytes, never by its name, and refuse one this gate marked fail (content-engine `scripts/velib/clone_gate.py`; copy `gate-report.json` to the piece's `clone-gate.json` or name it with `--gate-report`).

### Trusting the gate: Krish's labels

The gate is only to be trusted when it agrees with Krish's own ear. He listens to a set of takes and types pass or fail for each, by file name:

```json
{"take-01.mp3": "pass", "take-02.mp3": "fail"}
```

or a CSV with the columns `take,label`. With `--labels`, the summary reports how many labelled takes were scored, the share where the gate agreed with him, the takes it passed that he failed and the ones it failed that he passed, and `trusted`: true only at or over the bar, 80% agreement (`takes.agreement.bar`), over at least 10 labelled takes (`min_labels`). Without labels, `trusted` is false and the report says why. The labels are his typed words; nobody fills them in for him.

Until a run on his labels says `trusted: true`, a gate verdict is advice, and every take still reaches him.

### The first reading (not yet taken)

1. Download the existing round 5 to 7 clone takes (downloading spends no credits).
2. Krish labels about 16 of them pass or fail, about 5 minutes.
3. `clone gate --real <20 clean harvested clips> --takes <those takes> --labels <his file> --out <runtime>\gate\<date>`.
4. Wire the gate in front of his ear only if the summary says `trusted: true`. If it does not, read which takes disagreed before moving any bar in `config/gate.json`.

Whether ECAPA catches accent drift is a hypothesis, not a fact; the delivery measures are simple signal measures (autocorrelation pitch, an energy-peak rate, pause runs), not a forced aligner.

## 2. Does his voiceprint separate him from his clone? (V16)

```powershell
clone gate --real "<his real reference clips>" --phrases "<about 20 of his own spoken phrases>" `
  --clone "<Krish Remix and v2 takes saying them>" --stock "<stock voices>" --out "<a folder outside the repository>"
```

His phrases, the clone takes and the stock voices are each scored against the centroid of his real clips. The threshold is set to accept 95% of his own phrases; the report gives the share of clone takes and stock voices that also clear it, and the equal error rate of his phrases against each.

The pass bar was declared in `config/gate.json` (`phrases`, `declared_on: 2026-12-04`) before any run, and the run refuses when that date is missing:

| Verdict | Meaning |
|---|---|
| `separates` | at most 5% of clone takes and no stock voice clear the threshold, with at least 20 phrases, 5 clone takes and 3 stock voices |
| `does not separate` | the clone or a stock voice clears it more often than that |
| `not enough clips` | under those minimums; the scores are still reported |

**Whatever it reads, the voiceprint is a weak factor only.** An approved clone can say any word on demand, so a spoken approval would have to rest on the paired device and a read-back hash of the stored digest, with the voiceprint adding a little at most. The report says so every time. The 0.80% equal error rate often quoted for ECAPA is the model card's VoxCeleb figure, not a measurement here. Spoken approvals themselves are an Authority-wall change that only Krish can rule on; this harness only measures.

## What it needs and what it never does

- Needs the `speaker` extra (`pip install -e .[speaker]`) and ffmpeg, as `clone evaluate` does.
- Never generates a take, uploads a file or spends a credit. Making new takes is a generation and waits for Krish's yes.
- Never writes inside this repository: no media and no report naming his clips is committed.

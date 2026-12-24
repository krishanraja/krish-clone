"""The take gate: is a generated take of Krish good enough to reach his ear?

Two jobs, both local, both reading only files already on his machine:

1. Takes (V02). Each clone take is scored against his real reference clips for identity (ECAPA
   similarity, the rule `clone evaluate` uses) and for delivery (pitch range, speaking rate, pause
   rhythm), and gets its own JSON report with pass or fail. Krish's own typed labels, when given,
   measure how often the gate agrees with him; the gate is trusted only at the agreement bar, held on
   the takes he passed and on the takes he failed.
2. Phrases (V16). His real spoken phrases, clone takes and stock voices are scored against his
   voiceprint to see whether it separates him from his clone. The pass bar is declared in
   config/gate.json before any run. Whatever it reads, the voiceprint is a weak factor only.

Every threshold comes from config/gate.json. The speaker model is passed in as `embed`, so the
measures run without it in tests; the CLI hands in SpeechBrain's ECAPA (`speaker.Verifier`).
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Callable, Iterable

RATE = 16_000
DEFAULT = Path(__file__).resolve().parents[1] / "config" / "gate.json"
WHERE = ("Runs on Krish's home computer, where his real clips live; no clip, take or report leaves it, "
         "and no ElevenLabs or HeyGen call is made.")
WEAK_FACTOR = ("The voiceprint is a weak factor only. An approved clone can say any word on demand, so a spoken "
               "approval rests on the paired device and a read-back hash of the stored digest; this score can at "
               "most add a little to that. The 0.80% EER often quoted is the ECAPA model card's VoxCeleb figure, "
               "not a krish-clone measurement.")


class GateError(ValueError):
    """A run the gate refuses: too few clips, a missing label file, an output it would overwrite."""


def load_config(path: Path = DEFAULT) -> dict:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if config.get("format") != "krish-clone.gate/1":
        raise GateError(f"{path} is not a krish-clone.gate/1 file")
    return config


def block_sha256(block: dict) -> str:
    """The sha256 of one config block in canonical JSON, so a report names exactly the bar it ran with."""
    return hashlib.sha256(json.dumps(block, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


# Delivery: pitch range, speaking rate, pause rhythm, from 16 kHz mono samples.

def delivery(samples, settings: dict, rate: int = RATE) -> dict:
    """Pitch range (semitones, 10th to 90th percentile of f0), speaking rate (energy peaks per second of
    speech, a stand-in for syllables), pause share and median pause, measured on one clip."""
    import numpy

    x = numpy.asarray(samples, dtype=numpy.float64)
    frame = int(rate * settings["frame_ms"] / 1000)
    hop = int(rate * settings["hop_ms"] / 1000)
    hop_s = hop / rate
    empty = {"pitch_range_semitones": None, "speaking_rate_peaks_per_s": None, "pause_share": None,
             "median_pause_s": None, "median_f0_hz": None, "speech_s": 0.0}
    if len(x) < frame:
        return empty
    count = 1 + (len(x) - frame) // hop
    index = numpy.arange(frame)[None, :] + hop * numpy.arange(count)[:, None]
    frames = x[index] * numpy.hanning(frame)[None, :]
    rms = numpy.sqrt(numpy.mean(frames ** 2, axis=1)) + 1e-12
    db = 20 * numpy.log10(rms)
    voiced = (db >= db.max() - settings["voiced_below_peak_db"]) & (db >= settings["silence_floor_db"])
    if not voiced.any():
        return empty

    # Pauses: unvoiced runs of at least min_pause_s between the first and last voiced frame.
    first, last = int(numpy.argmax(voiced)), int(len(voiced) - 1 - numpy.argmax(voiced[::-1]))
    inner = voiced[first:last + 1]
    edges = numpy.flatnonzero(numpy.diff(numpy.concatenate(([1], inner.astype(numpy.int8), [1]))))
    gaps = (edges[1::2] - edges[::2]) * hop_s
    pauses = [float(g) for g in gaps if g >= settings["min_pause_s"]]
    span = (last - first + 1) * hop_s
    speech = max(span - sum(pauses), hop_s)

    # Pitch: autocorrelation per voiced frame, kept where the peak is clear enough to be a pitch.
    size = 1 << int(numpy.ceil(numpy.log2(2 * frame)))
    spectrum = numpy.fft.rfft(frames[voiced], size)
    ac = numpy.fft.irfft(numpy.abs(spectrum) ** 2, size)[:, :frame]
    low, high = int(rate / settings["pitch_max_hz"]), min(int(rate / settings["pitch_min_hz"]), frame - 1)
    lags = low + numpy.argmax(ac[:, low:high + 1], axis=1)
    clarity = ac[numpy.arange(len(lags)), lags] / numpy.maximum(ac[:, 0], 1e-12)
    f0 = rate / lags[clarity >= settings["pitch_min_clarity"]]
    if len(f0) >= 5:
        p10, p90 = numpy.percentile(f0, [10, 90])
        pitch_range = float(12 * numpy.log2(p90 / p10))
        median_f0 = float(numpy.median(f0))
    else:
        pitch_range = median_f0 = None

    # Speaking rate: prominent local maxima of the energy envelope inside speech.
    smooth = numpy.convolve(db, numpy.ones(3) / 3, mode="same")
    gap = max(1, int(round(settings["peak_min_gap_s"] / hop_s)))
    peaks = 0
    for i in range(first, last + 1):
        if not voiced[i]:
            continue
        window = smooth[max(0, i - gap): i + gap + 1]
        if smooth[i] < window.max():
            continue
        left = smooth[max(0, i - 2 * gap): i + 1].min()
        right = smooth[i: i + 2 * gap + 1].min()
        if smooth[i] - max(left, right) >= settings["peak_prominence_db"]:
            peaks += 1
    return {
        "pitch_range_semitones": None if pitch_range is None else round(pitch_range, 2),
        "speaking_rate_peaks_per_s": round(peaks / speech, 2),
        "pause_share": round(sum(pauses) / span, 3),
        "median_pause_s": round(float(numpy.median(pauses)), 3) if pauses else 0.0,
        "median_f0_hz": None if median_f0 is None else round(median_f0, 1),
        "speech_s": round(speech, 2),
    }


def _centroid(vectors):
    import numpy

    mean = numpy.mean(vectors, axis=0)
    return mean / numpy.linalg.norm(mean)


def reference(real: dict[str, object], embed: Callable, config: dict) -> dict:
    """His own spread from the real clips: the identity floor and a band per delivery measure."""
    import numpy

    takes = config["takes"]
    if len(real) < takes["min_real_clips"]:
        raise GateError(f"need at least {takes['min_real_clips']} real clips of Krish to measure his own spread; got {len(real)}")
    vectors = [embed(s) for s in real.values()]
    loo = [float(v @ _centroid(vectors[:i] + vectors[i + 1:])) for i, v in enumerate(vectors)]
    identity = takes["identity"]
    floor = float(numpy.percentile(loo, identity["real_floor_percentile"]))
    measured = {name: delivery(s, takes["delivery"]) for name, s in real.items()}
    bands = {}
    for measure, tolerance in takes["delivery"]["measures"].items():
        values = [m[measure] for m in measured.values() if m[measure] is not None]
        if not values:
            bands[measure] = None
            continue
        median = float(numpy.median(values))
        half = max(tolerance["relative"] * abs(median), tolerance["absolute"])
        bands[measure] = {"median": round(median, 3), "low": round(median - half, 3), "high": round(median + half, 3),
                          "real_min": round(min(values), 3), "real_max": round(max(values), 3)}
    return {
        "centroid": _centroid(vectors),
        "identity": {"real_vs_real": [round(s, 3) for s in loo], "floor": round(floor, 3),
                     "threshold": round(floor - identity["margin"], 3)},
        "bands": bands,
        "real_clips": len(real),
    }


def judge_take(name: str, samples, ref: dict, embed: Callable, config: dict) -> dict:
    """One take against his reference: identity and every delivery measure, each with its reason."""
    similarity = round(float(embed(samples) @ ref["centroid"]), 3)
    threshold = ref["identity"]["threshold"]
    checks = {"identity": {"value": similarity, "threshold": threshold, "pass": similarity >= threshold}}
    measured = delivery(samples, config["takes"]["delivery"])
    for measure, band in ref["bands"].items():
        value = measured.get(measure)
        if band is None:
            checks[measure] = {"value": value, "pass": False, "reason": "his real clips gave no reading for this measure"}
        elif value is None:
            checks[measure] = {"value": None, "band": [band["low"], band["high"]], "pass": False,
                               "reason": "could not be measured on this take"}
        else:
            checks[measure] = {"value": value, "band": [band["low"], band["high"]], "pass": band["low"] <= value <= band["high"]}
    failed = [name_ for name_, check in checks.items() if not check["pass"]]
    return {
        "take": name,
        "verdict": "fail" if failed else "pass",
        "failed": failed,
        "checks": checks,
        "delivery": measured,
    }


# Krish's labels and the gate's agreement with them.

def read_label_sheet(path: Path) -> tuple[dict[str, str], list[str]]:
    """Krish's typed labels and the takes he left blank.

    A JSON object {take filename: "pass" | "fail"} or a CSV with columns take,label (the sheet
    `clone label-sheet` writes). A blank label is a take not labelled yet, never a label: it is skipped and
    returned in the second list so the report can count it. Any other word is refused.
    """
    path = Path(path)
    if not path.exists():
        raise GateError(f"no label file at {path}")
    if path.suffix.lower() == ".json":
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            raise GateError("a JSON label file is one object: take filename to pass or fail")
        pairs = raw.items()
    else:
        # utf-8-sig: Excel's "CSV UTF-8" adds a byte order mark, which would otherwise hide the take column.
        with path.open(newline="", encoding="utf-8-sig") as handle:
            pairs = [(row.get("take") or "", row.get("label") or "") for row in csv.DictReader(handle)]
    labels: dict[str, str] = {}
    blank: list[str] = []
    for take, label in pairs:
        name = Path(str(take).strip()).name
        word = "" if label is None else str(label).strip().lower()
        if not word:
            if name:
                blank.append(name)
            continue
        if word not in ("pass", "fail"):
            raise GateError(f"label for {take!r} is {label!r}; only pass or fail")
        if not name:
            raise GateError(f"a label {label!r} has no take file name beside it")
        labels[name] = word
    return labels, sorted(blank)


def read_labels(path: Path) -> dict[str, str]:
    """Krish's typed labels only, blank rows skipped (`read_label_sheet` also says which were blank)."""
    return read_label_sheet(path)[0]


def write_label_sheet(names: Iterable[str], out: Path) -> Path:
    """The empty sheet Krish fills: header take,label, one row per take file name, sorted, label blank.

    The names are the ones `clone gate --takes` keys its verdicts by, so a filled sheet is exactly what
    `read_label_sheet` reads. Never overwrites a file already there.
    """
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"{out} already exists; choose a new --out or finish labelling that one")
    names = sorted(names)
    if not names:
        raise GateError("no audio or video takes found to label")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["take", "label"])
        for name in names:
            writer.writerow([name, ""])
    return out


def named_takes(labels: dict[str, str], takes: Iterable[str]) -> dict[str, str]:
    """The labels keyed by take file name. A label that leaves the ending off (`take01`, as his sheet of 2026-12-07
    does) goes to the one take with that name; two such takes, take01.mp3 and take01.wav, are refused."""
    takes = list(takes)
    keyed: dict[str, str] = {}
    for name, label in labels.items():
        found = [name] if name in takes else [t for t in takes if Path(t).stem == name]
        if len(found) > 1:
            raise GateError(f"the label for {name!r} could mean {' or '.join(sorted(found))}; name the file in full")
        key = found[0] if found else name
        if key in keyed:
            raise GateError(f"{key!r} is labelled twice")
        keyed[key] = label
    return keyed


def agreement(verdicts: dict[str, str], labels: dict[str, str], config: dict) -> dict:
    """How far the gate agrees with Krish, and whether that earns trust.

    The bar is held on the takes he passed and on the takes he failed, each on its own: a gate that fails every take
    agrees fully with a sheet of fails, and one that passes every take with a sheet of passes, and neither has shown
    it can tell him apart.
    """
    rules = config["takes"]["agreement"]
    both = sorted(set(verdicts) & set(labels))
    agree = [t for t in both if verdicts[t] == labels[t]]
    share = len(agree) / len(both) if both else None
    kinds = {}
    for kind in rules["also_on_each_of"]:
        his = [t for t in both if labels[t] == kind]
        hit = sum(verdicts[t] == kind for t in his)
        kinds[kind] = {"labelled": len(his), "agree": hit, "share": round(hit / len(his), 3) if his else None}
    absent = [kind for kind, read in kinds.items() if not read["labelled"]]
    low = [kind for kind, read in kinds.items() if read["labelled"] and read["agree"] / read["labelled"] < rules["bar"]]
    trusted = False
    if share is None:
        why = "no labelled take was scored"
    elif len(both) < rules["min_labels"]:
        why = f"only {len(both)} labelled takes; at least {rules['min_labels']} are needed"
    elif share < rules["bar"]:
        why = f"agrees with Krish on {share:.0%}, under the {rules['bar']:.0%} bar"
    elif absent:
        why = (f"no labelled take is a {absent[0]}, so agreeing on {share:.0%} does not show the gate can tell a pass "
               "from a fail")
    elif low:
        read = kinds[low[0]]
        why = (f"agrees with Krish on {read['agree']} of the {read['labelled']} takes he marked {low[0]}, under the "
               f"{rules['bar']:.0%} bar")
    else:
        trusted = True
        why = (f"agrees with Krish on {share:.0%}, and on the takes he passed and the takes he failed each at or over "
               f"the {rules['bar']:.0%} bar")
    return {
        "labelled_and_scored": len(both),
        "agree": len(agree),
        "share": None if share is None else round(share, 3),
        "by_his_label": kinds,
        "bar": rules["bar"],
        "min_labels": rules["min_labels"],
        "trusted": trusted,
        "why": why,
        "gate_pass_krish_fail": sorted(t for t in both if verdicts[t] == "pass" and labels[t] == "fail"),
        "gate_fail_krish_pass": sorted(t for t in both if verdicts[t] == "fail" and labels[t] == "pass"),
        "labels_without_a_take": sorted(set(labels) - set(verdicts)),
    }


def gate_takes(real: dict[str, object], takes: dict[str, object], embed: Callable, config: dict,
               labels: dict[str, str] | None = None, hashes: dict[str, str] | None = None,
               blank: list[str] | None = None) -> dict:
    """Score every take and, with labels, how far the gate agrees with Krish. Returns the summary and per-take reports.

    hashes maps each take's file name to the sha256 of its bytes. content-engine matches a take by those bytes,
    never by its name, so every report that should block or clear a take in ve carries them.
    blank names the takes his label sheet left blank; they are not labels, and the agreement counts them.
    """
    if labels is not None:
        labels = named_takes(labels, takes)  # first, so a sheet that cannot be matched is refused before any scoring
    ref = reference(real, embed, config)
    reports = []
    for name, samples in takes.items():
        report = judge_take(name, samples, ref, embed, config)
        report["file"] = name
        report["sha256"] = (hashes or {}).get(name)
        reports.append(report)
    summary = {
        "format": "krish-clone.gate-report/1",
        "mode": "takes",
        "where": WHERE,
        "config_sha256": block_sha256(config["takes"]),
        "real_clips": ref["real_clips"],
        "identity": ref["identity"],
        "delivery_bands": ref["bands"],
        "takes": len(reports),
        "passed": sum(r["verdict"] == "pass" for r in reports),
        "verdicts": {r["take"]: r["verdict"] for r in reports},
        "gated": [{"file": r["file"], "sha256": r["sha256"], "verdict": r["verdict"], "reasons": r["failed"]}
                  for r in reports],
    }
    if labels is not None:
        summary["agreement"] = agreement(summary["verdicts"], labels, config)
        summary["agreement"]["left_blank"] = len(blank or [])
        summary["agreement"]["left_blank_takes"] = sorted(blank or [])
    else:
        summary["agreement"] = {"trusted": False, "why": "no --labels given; the gate is not trusted until it agrees "
                                f"with Krish's own labels on at least {config['takes']['agreement']['bar']:.0%} of takes"}
    return {"summary": summary, "takes": reports}


# V16: does his voiceprint separate him from his clone?

def _eer(genuine: list[float], impostor: list[float]) -> float | None:
    if not genuine or not impostor:
        return None
    best = None
    for t in sorted(set(genuine) | set(impostor)):
        frr = sum(g < t for g in genuine) / len(genuine)
        far = sum(i >= t for i in impostor) / len(impostor)
        gap = abs(frr - far)
        if best is None or gap < best[0]:
            best = (gap, (frr + far) / 2)
    return round(best[1], 3)


def gate_phrases(real: dict[str, object], phrases: dict[str, object], clone: dict[str, object],
                 stock: dict[str, object], embed: Callable, config: dict) -> dict:
    """Score his phrases, clone takes and stock voices against the centroid of his real clips."""
    import numpy

    bar = config["phrases"]
    if not bar.get("declared_on"):
        raise GateError("the phrases pass bar has no declared_on date in config/gate.json; declare it before any run")
    if len(real) < config["takes"]["min_real_clips"]:
        raise GateError(f"need at least {config['takes']['min_real_clips']} real clips of Krish for his voiceprint")
    centroid = _centroid([embed(s) for s in real.values()])

    def score(group: dict) -> dict[str, float]:
        return {name: round(float(embed(s) @ centroid), 3) for name, s in group.items()}

    p, c, s = score(phrases), score(clone), score(stock)
    if not p:
        raise GateError("no phrases of Krish's to score")
    threshold = float(numpy.percentile(list(p.values()), 100 * (1 - bar["real_accept_share"])))
    accepted = lambda scores: sum(v >= threshold for v in scores.values())  # noqa: E731
    real_share = accepted(p) / len(p)
    clone_share = accepted(c) / len(c) if c else None
    stock_share = accepted(s) / len(s) if s else None
    short = [f"{label}: {len(group)} of {need}" for label, group, need in
             (("phrases", p, bar["min_phrases"]), ("clone takes", c, bar["min_clone"]), ("stock voices", s, bar["min_stock"]))
             if len(group) < need]
    if short:
        verdict, why = "not enough clips", "under the declared minimums (" + "; ".join(short) + ")"
    elif clone_share <= bar["max_clone_accept_share"] and stock_share <= bar["max_stock_accept_share"]:
        verdict, why = "separates", "his clone and the stock voices stay under the declared acceptance bars"
    else:
        verdict, why = "does not separate", (f"clone takes accepted {clone_share:.0%} (bar {bar['max_clone_accept_share']:.0%}), "
                                             f"stock voices {stock_share:.0%} (bar {bar['max_stock_accept_share']:.0%})")
    return {
        "format": "krish-clone.gate-report/1",
        "mode": "phrases",
        "where": WHERE,
        "role": "weak factor only",
        "weak_factor": WEAK_FACTOR,
        "bar": {**bar, "sha256": block_sha256(bar)},
        "threshold": round(threshold, 3),
        "accepted": {"phrases": round(real_share, 3), "clone": None if clone_share is None else round(clone_share, 3),
                     "stock": None if stock_share is None else round(stock_share, 3)},
        "eer": {"phrases_vs_clone": _eer(list(p.values()), list(c.values())),
                "phrases_vs_stock": _eer(list(p.values()), list(s.values()))},
        "scores": {"phrases": p, "clone": c, "stock": s},
        "verdict": verdict,
        "why": why,
    }


def write_reports(result: dict, out: Path) -> list[Path]:
    """One JSON per take under out/takes, the summary beside it. Never overwrites an earlier run."""
    out = Path(out)
    summary_path = out / "gate-report.json"
    if summary_path.exists():
        raise FileExistsError(f"{summary_path} already exists; choose a new --out")
    written = []
    if result.get("takes"):
        folder = out / "takes"
        folder.mkdir(parents=True, exist_ok=True)
        used: set[str] = set()
        for report in result["takes"]:
            stem, n = report["take"], 1
            while stem in used:
                n += 1
                stem = f"{report['take']}.{n}"
            used.add(stem)
            path = folder / f"{stem}.gate.json"
            path.write_text(json.dumps({"where": WHERE, **report}, indent=2), encoding="utf-8")
            written.append(path)
    out.mkdir(parents=True, exist_ok=True)
    summary = result.get("summary", result)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return [summary_path] + written


def file_hashes(paths: Iterable[Path]) -> dict[str, str]:
    """The sha256 of each file's bytes, keyed by its file name, as content-engine's ve reads the gate."""
    found: dict[str, str] = {}
    for path in paths:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        found[Path(path).name] = digest.hexdigest()
    return found


def named(paths: Iterable[Path], load: Callable) -> dict[str, object]:
    """Decode each file once, keyed by its file name (labels name takes by file name)."""
    found: dict[str, object] = {}
    for path in paths:
        name = Path(path).name
        if name in found:
            raise GateError(f"two files are named {name!r}; labels and reports key on the file name, so rename one")
        found[name] = load(Path(path))
    return found

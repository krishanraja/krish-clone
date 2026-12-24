"""clone: sources, inventory, harvest, the reading script and evaluation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from content_watcher import tools

from . import library as library_mod
from . import media, paths, report, sources, voice

RUNTIME = paths.runtime()
SKIP_PARTS = {"__macosx", ".tmp.drivedownload", ".tmp.driveupload"}


def _bucket(reason: str) -> str:
    return reason.split(" (")[0]


def _files(paths: list[Path]) -> list[Path]:
    found = []
    for path in paths:
        if path.is_dir():
            found += sorted(p for p in path.rglob("*") if p.is_file() and media.kind_of(p)
                            and not SKIP_PARTS & {part.lower() for part in p.parts})
        elif media.kind_of(path):
            found.append(path)
    return found


def _check_scope(paths: list[Path], source_id: str | None, sample: bool, config: Path) -> None:
    if sample:
        return
    if not source_id:
        raise sources.NotApproved("name an approved --source, or pass --sample for a one-off test file")
    source = sources.require_approved(source_id, config)
    root = Path(source.local_path).resolve()
    for path in paths:
        if not path.resolve().is_relative_to(root):
            raise sources.NotApproved(f"{path} is outside approved source {source_id!r} ({root})")


def _cached(kind: str, key: str):
    path = RUNTIME / "cache" / kind / f"{key}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _cache(kind: str, key: str, data) -> None:
    path = RUNTIME / "cache" / kind / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    partial.write_text(json.dumps(data), encoding="utf-8")
    partial.replace(path)


def _voice(path: Path, key: str, verifier) -> voice.VoiceRead:
    cached = _cached("voice", f"{key}-{'v' if verifier else 'n'}")
    if cached is not None:
        return voice.VoiceRead.from_dict(cached)
    heard = voice.read(path, verifier=verifier)
    _cache("voice", f"{key}-{'v' if verifier else 'n'}", heard.as_dict())
    return heard


def _faces(path: Path, key: str, kind: str, detector, fps: float):
    from . import face

    cached = _cached("face", f"{key}-{detector.backend}-{fps}")
    if cached is not None:
        return face.from_cache(cached["faces"]), cached["info"]
    if kind == "photo":
        faces, info = face.faces_in_photo(path, detector), {}
    else:
        faces, info = face.faces_in_video(path, detector, fps=fps)
    _cache("face", f"{key}-{detector.backend}-{fps}", {"faces": face.to_cache(faces), "info": info})
    return faces, info


def _verifier(args):
    if not args.enrol:
        return None
    from . import speaker

    if not speaker.available():
        print("speaker verification unavailable (install the speaker extra); segments stay unverified")
        return None
    return speaker.Verifier([Path(p) for p in args.enrol], RUNTIME / "models")


def _kept_before(lib, this_run: set[str]) -> dict:
    """The loudness contours of files an earlier run took voice from, read back from the cache, so audio that two
    sources share is counted once however many commands read them."""
    contours, unread = {}, []
    for key in sorted({kept["source"] for kept in lib.manifest["voice"].values()} - this_run):
        cached = _cached("voice", f"{key}-v") or _cached("voice", f"{key}-n")
        contour = voice.VoiceRead.from_dict(cached).envelope if cached else None
        if contour is None:
            unread.append(lib.manifest["sources"].get(key, {}).get("file", key))
        else:
            contours[key] = contour
    if unread:
        print(f"repeats: not compared with {len(unread)} file(s) measured on another computer, so shared audio could "
              f"count twice: {', '.join(unread)}")
    return contours


def run(args, *, write_media: bool) -> int:
    paths = _files([Path(p) for p in args.paths])
    if not paths:
        print("no media found")
        return 1
    _check_scope(paths, args.source, args.sample, Path(args.config))
    out = Path(args.out)
    lib = library_mod.Library(out)
    verifier = _verifier(args)
    detector = None
    if not args.no_face:
        from . import face

        detector = face.Detector(args.backend, RUNTIME)
        print(f"face backend: {detector.backend}")

    # Pass 1: measure every file (cached, so an interrupted run resumes where it stopped).
    measured = []
    for number, path in enumerate(paths, 1):
        kind = media.kind_of(path)
        key = tools.sha256_file(path)[:16]
        entry = {"path": path, "kind": kind, "key": key, "voice": None, "faces": [], "info": {}}
        try:
            if kind in ("audio", "video") and not args.no_voice and media.has_audio_stream(path):
                entry["voice"] = _voice(path, key, verifier)
            if detector is not None and kind in ("video", "photo"):
                entry["faces"], entry["info"] = _faces(path, key, kind, detector, args.fps)
        except Exception as failed:  # noqa: BLE001 - one bad file never stops the run; it is recorded
            entry["error"] = f"{type(failed).__name__}: {str(failed)[:200]}"
        print(f"[{number}/{len(paths)}] {path.name}: measured" + (f" (error: {entry['error']})" if "error" in entry else ""))
        measured.append(entry)

    # Who is Krish: reference photos if given, else the dominant identity across this source.
    gallery = None
    if detector is not None and detector.backend == "onnx":
        from . import face

        if args.gallery:
            gallery = face.Gallery.from_photos(_files([Path(p) for p in args.gallery]), detector)
            lib.manifest["gallery"] = {"kind": "photos", "size": gallery.size}
        else:
            candidates = [v for e in measured for v in face.gallery_candidates(e["faces"])]
            try:
                gallery, found = face.Gallery.dominant(candidates)
                lib.manifest["gallery"] = {"kind": "dominant identity in the source", "size": gallery.size, **found}
            except ValueError as unsure:
                print(f"identity: {unsure}; faces are kept unverified")
                lib.manifest["gallery"] = {"kind": "none", "size": 0, "why": str(unsure)}
        print(f"gallery: {lib.manifest['gallery']}")

    # Pass 2: judge, select and write. Cleanest voice first, so a repeat in a worse cut is the one skipped.
    def cleanliness(entry) -> float:
        kept = [s.snr_db or 0 for s in (entry["voice"].segments if entry["voice"] else []) if s.tier == "clean"]
        return sum(kept) / len(kept) if kept else -1.0

    kept_audio: dict = {}  # key -> loudness contour of files this run took voice from
    earlier = _kept_before(lib, {entry["key"] for entry in measured})
    for entry in sorted(measured, key=cleanliness, reverse=True):
        path, key, kind = entry["path"], entry["key"], entry["kind"]
        read: dict = {"rejected_reasons": []}
        if "error" in entry:
            read["error"] = entry["error"]
        heard = entry["voice"]
        if heard is not None:
            read.update(minutes={t: heard.minutes(t) for t in ("clean", "review")}, room_tone_db=heard.room_tone_db,
                        loudness=heard.loudness, heard=heard.heard, segments=len(heard.segments))
            read["rejected_reasons"] += [_bucket(r) for s in heard.segments if s.tier == "rejected" for r in s.reasons]
            keep = []
            for segment in (s for s in heard.segments if s.tier in ("clean", "review")):
                # A segment the library already counts under this file stays; it is only new audio that may be a repeat.
                counted = f"{key}_{int(segment.start * 1000):08d}.wav" in lib.manifest["voice"]
                others = kept_audio if counted else {**earlier, **kept_audio}
                repeat = voice.repeat_of(segment, heard.envelope, others) if heard.envelope is not None else None
                if repeat is None:
                    keep.append(segment)
                else:
                    lib.note_duplicate(key, segment, repeat)
            read["repeated_segments"] = sum(1 for s in heard.segments if s.tier in ("clean", "review")) - len(keep)
            if keep and heard.envelope is not None:
                kept_audio[key] = heard.envelope
            if write_media and keep:
                master = media.voice_master(path, RUNTIME / "masters" / f"{key}.wav")
                for segment in keep:
                    lib.add_voice(key, master, segment)
            elif keep:  # inventory: count what would be kept, write nothing
                for segment in keep:
                    lib.manifest["voice"][f"{key}_{int(segment.start * 1000):08d}.wav"] = {"source": key, **segment.as_dict(),
                                                                                         "tier": segment.tier}
        if entry["faces"]:
            from . import face

            faces = face.identify(entry["faces"], gallery)
            chosen = face.select(faces, limit=args.max_stills)
            read["rejected_reasons"] += [_bucket(r) for f in faces if f.tier == "rejected" for r in f.reasons]
            read["faces"] = {"seen": len(faces), "kept": sum(f.tier == "keep" for f in faces), "chosen": len(chosen),
                             **entry["info"]}
            for f in chosen:
                if write_media:
                    lib.add_still(key, path, f)
                else:
                    lib.manifest["face"][f"{key}_{int((f.t or 0) * 1000):08d}"] = {**f.as_dict(), "source": key, "file": f.source}
        lib.add_source(path, source_id=args.source, kind=kind, read=read)
    lib.save()
    target = report.write(lib.manifest, out)
    print(f"manifest: {lib.manifest_path}\ninventory: {target}")
    return 0


def _sources(args) -> int:
    config = Path(args.config)
    if args.action in ("approve", "reject"):
        if not args.id:
            print("name a source id")
            return 2
        source = sources.set_status(args.id, "approved" if args.action == "approve" else "rejected", config,
                                    local_path=args.local_path)
        print(f"{source.id}: {source.status}" + (f" ({source.local_path})" if source.local_path else ""))
        return 0
    for source in sources.load(config):
        print(f"{source.status:9} {source.id:18} {source.kind:6} {source.name}\n{'':29}{source.note}")
    return 0


def _script(args) -> int:
    from . import script

    paths = [p for p in _files_text([Path(p) for p in args.paths])]
    _check_scope(paths, args.source, args.sample, Path(args.config))
    built = script.build(paths, minutes=args.minutes, wpm=args.wpm)
    # The words he will read pass krish-voice's kill list, read live at one pinned ai-harness commit (live/krish-voice.json).
    from . import voicerules
    try:
        rev, kl_sha, kill_list = voicerules.load_kill_list()
    except voicerules.VoiceUnavailable as failed:
        print(f"STOP: {failed}. The reading script is not written: a failed read of krish-voice stops the run.")
        return 2
    checked = voicerules.check_script(built.markdown, kill_list)
    Path(args.out).write_text(built.markdown, encoding="utf-8")
    report = Path(str(args.out) + ".voice.json")
    report.write_text(json.dumps({
        "ai_harness": rev, "kill_list": voicerules.KILL_LIST, "kill_list_sha256": kl_sha,
        "script_sha256": voicerules.sha256_text(built.markdown), "applied": checked.applied,
        "not_applied": checked.not_applied, "hits": [h.__dict__ for h in checked.hits],
    }, indent=2) + "\n", encoding="utf-8")
    print(f"reading script: {args.out} ({built.words} words, about {built.minutes:.0f} min at {args.wpm} wpm, "
          f"{len(built.sources)} source files)")
    print(f"krish-voice kill list at ai-harness {rev[:7]}: {len(checked.hits)} hit(s); report {report}")
    for h in checked.hits:
        print(f"  line {h.line:5}  {h.rule:16} {h.match!r}: {h.message}")
    if checked.not_applied:
        print(f"  not applied here (check_voice applies them): {', '.join(checked.not_applied)}")
    return 0


def _speech(args) -> int:
    """A registered synthetic voice speaks only text whose check_voice pass is bound to it by sha256."""
    from . import voicerules

    text = Path(args.text).read_text(encoding="utf-8")
    try:
        receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8")) if args.receipt else None
    except (OSError, ValueError):
        receipt = None
    state, reasons = voicerules.speech_problems(text, receipt)
    print(f"{state}: text sha256 {voicerules.sha256_text(text)}")
    for r in reasons:
        print(f"  {r}")
    if state != "pass":
        print("A synthetic voice of Krish does not say these words until check_voice passes on exactly them.")
    return {"pass": 0, "failed": 1}.get(state, 2)


def _files_text(paths: list[Path]) -> list[Path]:
    from . import script

    found = []
    for path in paths:
        if path.is_dir():
            found += sorted(p for p in path.rglob("*") if p.is_file() and script.is_script(p))
        elif path.is_file():
            found.append(path)
    return found


def _evaluate(args) -> int:
    from . import evaluate

    result = evaluate.voice([Path(p) for p in args.real], [Path(p) for p in args.clone], RUNTIME / "models")
    print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "pass" else 1


def _takes(items) -> list[Path]:
    """The clone takes `clone gate --takes` reads: audio and video files, folders searched, in one place so
    `clone label-sheet` lists exactly the names the gate keys its verdicts by."""
    return [p for p in _files([Path(x) for x in items or []]) if media.kind_of(p) in ("audio", "video")]


def _inside_repo(path: Path) -> bool:
    repo = Path(__file__).resolve().parents[1]
    path = path.resolve()
    return path == repo or repo in path.parents


def _label_sheet(args) -> int:
    from . import gate

    out = Path(args.out).resolve()
    if _inside_repo(out):
        print("label-sheet: --out must be outside this repository; the sheet stays on his machine", file=sys.stderr)
        return 2
    paths = _takes(args.takes)
    gate.named(paths, lambda p: None)  # two takes with one file name are refused, as the gate refuses them
    written = gate.write_label_sheet([p.name for p in paths], out)
    print(f"label-sheet: {len(paths)} takes listed in {written}. Type pass or fail in each label cell, then run "
          f"clone gate with --labels {written}. A blank row is skipped and counted, never read as a label.")
    return 0


def _gate(args) -> int:
    from . import gate, speaker

    out = Path(args.out).resolve()
    if _inside_repo(out):
        print("gate: --out must be outside this repository; reports name his clips and stay on his machine", file=sys.stderr)
        return 2
    config = gate.load_config(Path(args.gate_config))
    audio = lambda items: [p for p in _files([Path(x) for x in items or []]) if media.kind_of(p) in ("audio", "video")]  # noqa: E731
    real = gate.named(audio(args.real), media.samples16k)
    verifier = speaker.Verifier([next(iter(audio(args.real)))], RUNTIME / "models")
    if args.phrases:
        result = gate.gate_phrases(real, gate.named(audio(args.phrases), media.samples16k),
                                   gate.named(audio(args.clone), media.samples16k),
                                   gate.named(audio(args.stock), media.samples16k), verifier.embed, config)
        written = gate.write_reports(result, out)
        print(f"gate --phrases: {result['verdict']} ({result['why']}). {result['role']}: {gate.WEAK_FACTOR}")
        print(f"wrote {written[0]}")
        return 0 if result["verdict"] == "separates" else 1
    if not args.takes:
        print("gate: name the clone takes with --takes (or use --phrases with --clone and --stock)", file=sys.stderr)
        return 2
    labels, blank = gate.read_label_sheet(Path(args.labels)) if args.labels else (None, [])
    take_paths = _takes(args.takes)
    result = gate.gate_takes(real, gate.named(take_paths, media.samples16k), verifier.embed, config, labels,
                             gate.file_hashes(take_paths), blank)
    written = gate.write_reports(result, out)
    summary = result["summary"]
    unlabelled = f" {len(blank)} rows of the label sheet were left blank and not counted." if blank else ""
    print(f"gate: {summary['passed']} of {summary['takes']} takes pass; trusted: {summary['agreement']['trusted']} "
          f"({summary['agreement']['why']}).{unlabelled} Wrote {written[0]} and {len(written) - 1} take reports.")
    return 0 if summary["passed"] == summary["takes"] else 1


def _likeness(args) -> int:
    from . import face, likeness

    detector = face.Detector("onnx", RUNTIME)
    result = likeness.likeness(_files([Path(p) for p in args.real]), _files([Path(p) for p in args.clone]), detector,
                               fps=args.fps)
    print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "pass" else 1


def _faceprofile(args) -> int:
    from . import face, faceprofile

    out = Path(args.out).resolve()
    repo = Path(__file__).resolve().parents[1]
    if out == repo or repo in out.parents:
        print("faceprofile: --out must be outside this repository; his face data never enters git", file=sys.stderr)
        return 2
    detector = face.Detector("onnx", RUNTIME)
    result = faceprofile.profile(_files([Path(p) for p in args.photos]), detector, floor=args.floor)
    out.mkdir(parents=True, exist_ok=True)
    (out / "face-profile.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out / "face-profile.md").write_text(faceprofile.markdown(result), encoding="utf-8")
    agg = result["aggregate"]
    print(f"faceprofile: {agg['photos']} photos of him ({agg['frontal']} near-frontal), {len(result['skipped'])} skipped; "
          f"wrote {out / 'face-profile.json'} and face-profile.md")
    return 0


def _abpack(args) -> int:
    from . import evaluate

    key = evaluate.ab_pack([Path(p) for p in args.real], [Path(p) for p in args.clone], Path(args.out), seed=args.seed)
    print(f"pack: {args.out} ({len(key['pairs'])} pairs). Keep {key['key_file']} away from the listeners.")
    return 0


def _abscore(args) -> int:
    from . import evaluate, panel

    if args.record:
        missing = [flag for flag, value in (("--panel", args.panel), ("--clone-name", args.clone_name),
                                            ("--kind", args.kind), ("--platform", args.platform)) if not value]
        if missing:
            raise panel.Refused(f"--record needs {', '.join(missing)}")
        record, sha = panel.write_record(Path(args.key), Path(args.answers), Path(args.panel), Path(args.record),
                                         name=args.clone_name, kind=args.kind, platform=args.platform)
        result = record["score"]
        print(json.dumps(result, indent=2))
        print(f"record: {args.record}")
        print(f"scored pack sha256: {sha}")
        print("Krish approves this sha256 in his own words; then: clone registry add --record <record> --words ... --on ...")
        return 0 if result["verdict"] == "pass" else 1
    result = evaluate.ab_score(Path(args.key), Path(args.answers))
    print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "pass" else 1


def _abpanel(args) -> int:
    from . import panel

    built = panel.build(Path(args.key), Path(args.listeners), Path(args.out), seed=args.seed)
    print(f"panel: {args.out} ({len(built['items'])} listeners, {built['pairs']} pairs each). "
          f"Keep {panel.PANEL_KEY} away from the listeners.")
    if built["listeners_approved"]:
        print("Krish approved the listener list: each listener's page may now be made through SendLinks, one link each.")
    else:
        print("Krish has not approved the listener list: no page may be made from this panel until he does.")
    return 0


def _abrecord(args) -> int:
    from . import panel

    count = panel.record_answers(Path(args.panel), args.listener, Path(args.sheet))
    print(f"recorded {count} answers for {args.listener} in {Path(args.panel) / panel.ANSWERS}")
    return 0


def _registry(args) -> int:
    from . import registry

    path = Path(args.file)
    if args.paths and args.action != "verify":
        raise registry.RegistryError(f"{args.action} takes at most one NAME; only verify takes files")
    if args.action == "add":
        own = {"NAME": args.name, "--kind": args.kind, "--platform": args.platform,
               "--platform-name": args.platform_name, "--platform-ref": args.platform_ref}
        if not (args.words and args.on):
            raise registry.RegistryError("add needs --words (Krish's exact words) and --on")
        if args.record:
            given = [flag for flag, value in own.items() if value]
            if given:
                raise registry.RegistryError(f"--record takes the clone from the record, not {', '.join(given)}")
            entry = registry.add_record(path, Path(args.record), args.words, args.on)
        else:
            missing = [flag for flag, value in own.items() if not value]
            if missing:
                raise registry.RegistryError(f"add on his own say-so needs {', '.join(missing)} (or --record)")
            entry = registry.add_own_say_so(path, name=args.name, kind=args.kind, platform=args.platform,
                                            platform_name=args.platform_name, platform_ref=args.platform_ref,
                                            words=args.words, on=args.on)
        print(f"added {entry.name} ({entry.kind}, {entry.platform}, {entry.basis}), "
              f"approved sha256 {entry.approved_sha256}")
        return 0
    if args.action == "withdraw":
        if not (args.name and args.words and args.on):
            raise registry.RegistryError("withdraw needs NAME, --words (Krish's exact words) and --on")
        entry = registry.withdraw(path, args.name, args.words, args.on)
        print(f"withdrawn {entry.name} on {args.on}")
        return 0
    approvals = registry.load(path)
    if args.action == "verify":
        files = ([args.name] if args.name else []) + list(args.paths)
        if not files:
            raise registry.RegistryError("verify needs one or more still files")
        unapproved = 0
        for file, sha, name in registry.verify_files(approvals, files):
            if sha is None:
                unapproved += 1
                print(f"NOT APPROVED  {file}  (not a readable file)")
            elif name is None:
                unapproved += 1
                print(f"NOT APPROVED  {file}  sha256 {sha}")
            else:
                print(f"approved {name}  {file}  sha256 {sha}")
        return 1 if unapproved else 0
    if args.action == "check":
        print(f"ok: {len(approvals)} entr{'y' if len(approvals) == 1 else 'ies'}, format {registry.FORMAT}")
        return 0
    if not approvals:
        print("no synthetic voice or likeness is approved")
    # His listens belong to this repository's own registry; another --file has none.
    listens = registry.load_listens(approvals) if path.resolve() == registry.DEFAULT else {}
    for a in approvals:
        state = "active" if a.active else f"withdrawn {a.withdrawn['on']}"
        print(f"{a.name:36}{a.kind:10}{a.platform:12}{a.basis:15}{a.approved_on}  {state}  {a.approved_sha256}")
        for heard in listens.get(a.name, []):
            said = "FAILED his ear" if not heard["passed"] else "heard by him"
            print(f"  {said} on {heard['on']}: {heard['passed']} of {heard['takes']} takes sounded like him ({heard['labels']})")
    return 0


def _doctor(args) -> int:
    """Everything a run needs, checked before it starts. Nothing is written except the model download."""
    import importlib.util

    problems = 0

    def line(ok: bool, name: str, detail: str, required: bool = True) -> None:
        nonlocal problems
        status = "ok" if ok else ("MISSING" if required else "optional")
        problems += int(not ok and required)
        print(f"{status:9}{name:22}{detail}")

    line(bool(tools.which("ffmpeg")), "ffmpeg", tools.which("ffmpeg") or "winget install Gyan.FFmpeg")
    line(bool(tools.which("ffprobe")), "ffprobe", tools.which("ffprobe") or "comes with ffmpeg")
    for module, extra, required in (("faster_whisper", "voice", True), ("onnxruntime", "face", True),
                                    ("cv2", "face", True), ("speechbrain", "speaker", False)):
        found = importlib.util.find_spec(module) is not None
        line(found, module, "installed" if found else f'pip install -e ".[{extra}]"', required)
    if importlib.util.find_spec("onnxruntime") and importlib.util.find_spec("cv2"):
        try:
            from .faceonnx import model_dir

            line(True, "face models", str(model_dir(RUNTIME)))
        except Exception as failed:  # noqa: BLE001
            line(False, "face models", f"{type(failed).__name__}: {failed}")
    config = Path(args.config)
    for source in sources.load(config):
        if source.approved:
            ok = bool(source.local_path) and Path(source.local_path).is_dir()
            line(ok, f"source {source.id}", source.local_path or "no local_path")
    import json as _json

    library = _json.loads(config.read_text(encoding="utf-8")).get("library_local_path")
    line(bool(library) and Path(library).is_dir(), "library folder", library or "set library_local_path in config/sources.json")
    print("ready" if not problems else f"{problems} required piece(s) missing")
    return 0 if not problems else 1


def _export(args) -> int:
    from . import export

    result = export.elevenlabs(Path(args.library), Path(args.out), include_review=args.include_review)
    for item in result["files"]:
        print(f"{item['file']}: {item['minutes']} min, {len(item['segments'])} segments")
    print(f"Ready to upload by hand to ElevenLabs Professional Voice Cloning (nothing was uploaded): {args.out}")
    return 0


def _twin(args) -> int:
    from . import face, twin

    detector = face.Detector(args.backend, RUNTIME)
    gallery = face.Gallery.from_photos(_files([Path(p) for p in args.gallery]), detector) if args.gallery else None
    result = twin.check(Path(args.video), detector, gallery)
    for item in result["checks"]:
        print(f"{'pass' if item['pass'] else 'FAIL':5} {item['check']:24} {item['detail']}")
    print(f"verdict: {result['verdict']}")
    return 0 if result["verdict"] == "ready" else 1


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="clone", description=__doc__)
    top.add_argument("--config", default=str(sources.DEFAULT))
    sub = top.add_subparsers(dest="command", required=True)
    s = sub.add_parser("sources", help="list sources, or approve/reject one")
    s.add_argument("action", nargs="?", choices=["list", "approve", "reject"], default="list")
    s.add_argument("id", nargs="?")
    s.add_argument("--local-path")
    sub.add_parser("doctor", help="check everything a run needs")
    for name, help_text in (("inventory", "measure only: manifest and inventory.md, no media copied"),
                            ("harvest", "measure and write the clean voice segments and chosen stills")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("paths", nargs="+")
        p.add_argument("--out", required=True, help="library folder (the synced Drive folder on a home computer)")
        p.add_argument("--source", help="an approved source id from config/sources.json")
        p.add_argument("--sample", action="store_true", help="a one-off test file outside any source")
        p.add_argument("--gallery", nargs="*", help="reference photos of Krish; default: the dominant identity in the source")
        p.add_argument("--enrol", nargs="*", help="clean clips of Krish's voice for speaker verification")
        p.add_argument("--backend", default="auto", choices=["auto", "onnx", "haar"])
        p.add_argument("--fps", type=float, default=2.0)
        p.add_argument("--max-stills", type=int, default=40)
        p.add_argument("--no-face", action="store_true")
        p.add_argument("--no-voice", action="store_true")
    sc = sub.add_parser("script", help="build the reading script for the voice session from Krish's own scripts")
    sc.add_argument("paths", nargs="+")
    sc.add_argument("--out", required=True)
    sc.add_argument("--source")
    sc.add_argument("--sample", action="store_true")
    sc.add_argument("--minutes", type=float, default=75)
    sc.add_argument("--wpm", type=float, default=150)
    sp = sub.add_parser("speech", help="check that a synthetic voice may say a text: its check_voice pass, bound by sha256")
    sp.add_argument("action", choices=["check"])
    sp.add_argument("--text", required=True, help="the exact words the voice would say")
    sp.add_argument("--receipt", help='{"channel", "chunks": [{"sha256", "result"}]} written by the session that ran check_voice')
    ex = sub.add_parser("export", help="build ElevenLabs PVC upload files from the library (uploads nothing)")
    ex.add_argument("target", choices=["elevenlabs"])
    ex.add_argument("--library", required=True)
    ex.add_argument("--out", required=True)
    ex.add_argument("--include-review", action="store_true")
    tw = sub.add_parser("twincheck", help="pre-flight a HeyGen Digital Twin recording before upload")
    tw.add_argument("video")
    tw.add_argument("--gallery", nargs="*", help="reference photos or stills of Krish")
    tw.add_argument("--backend", default="auto", choices=["auto", "onnx", "haar"])
    ev = sub.add_parser("evaluate", help="score cloned clips against real ones (speaker similarity)")
    ev.add_argument("--real", nargs="+", required=True)
    ev.add_argument("--clone", nargs="+", required=True)
    ga = sub.add_parser("gate", help="score clone takes against his real clips (identity and delivery), one report per take")
    ga.add_argument("--real", nargs="+", required=True, help="his real reference clips (files or folders, at least three)")
    ga.add_argument("--takes", nargs="*", help="the generated clone takes to gate (files or folders)")
    ga.add_argument("--labels", help="his typed labels: JSON {take filename: pass|fail} or CSV take,label")
    ga.add_argument("--phrases", nargs="*", help="V16: his real spoken phrases, scored against --clone and --stock")
    ga.add_argument("--clone", nargs="*", help="--phrases: clone takes saying the phrases")
    ga.add_argument("--stock", nargs="*", help="--phrases: stock voices")
    ga.add_argument("--out", required=True, help="a folder outside this repository, on his machine")
    ga.add_argument("--gate-config", default=str(Path(__file__).resolve().parents[1] / "config" / "gate.json"),
                    help="thresholds (default: config/gate.json)")
    ls = sub.add_parser("label-sheet", help="write the empty take,label sheet Krish fills for clone gate --labels")
    ls.add_argument("--takes", nargs="+", required=True, help="the clone takes (files or folders), as given to clone gate")
    ls.add_argument("--out", required=True, help="the CSV to write, outside this repository; never overwritten")
    li = sub.add_parser("likeness", help="score generated stills or video against real Krish (face identity, drift, presence)")
    li.add_argument("--real", nargs="+", required=True, help="real photos or videos of Krish (files or folders, at least three)")
    li.add_argument("--clone", nargs="+", required=True, help="generated stills or videos to judge (files or folders)")
    li.add_argument("--fps", type=float, default=2.0, help="frames sampled per second of video")
    fp = sub.add_parser("faceprofile", help="measure and aggregate his face across his own photos (written outside the repository)")
    fp.add_argument("photos", nargs="+", help="photos of Krish (files or folders)")
    fp.add_argument("--out", required=True, help="a folder outside this repository, on his machine or Drive library")
    fp.add_argument("--floor", type=float, default=0.55, help="identity floor below which a face is not counted as him")
    ab = sub.add_parser("abpack", help="build a blind A/B listening pack and its answer key")
    ab.add_argument("--real", nargs="+", required=True)
    ab.add_argument("--clone", nargs="+", required=True)
    ab.add_argument("--out", required=True)
    ab.add_argument("--seed", type=int, default=None)
    sco = sub.add_parser("abscore", help="score listeners' answers against the key")
    sco.add_argument("--key", required=True)
    sco.add_argument("--answers", required=True, help="CSV: listener,pair,choice (A or B = which one is the clone, or cannot tell)")
    sco.add_argument("--record", help="write the scored record Krish approves (needs --panel, --clone-name, --kind, --platform)")
    sco.add_argument("--panel", help="the panel folder the answers came from (clone abpanel)")
    sco.add_argument("--clone-name", help="the clone's name, such as krish-voice-1 (a name, never a platform id)")
    sco.add_argument("--kind", choices=["voice", "likeness"])
    sco.add_argument("--platform", choices=["elevenlabs", "heygen"])
    pa = sub.add_parser("abpanel", help="one shuffled pair set per listener, from a pack and the local listener list")
    pa.add_argument("--key", required=True, help="the pack's KEY-do-not-share.json")
    pa.add_argument("--listeners", required=True, help="the local listener list (never committed; docs/EVALUATION.md)")
    pa.add_argument("--out", required=True)
    pa.add_argument("--seed", type=int, default=None)
    rec = sub.add_parser("abrecord", help="record one listener's filled sheet into the panel's answers.csv")
    rec.add_argument("--panel", required=True)
    rec.add_argument("--listener", required=True, help="the listener's id, such as L03")
    rec.add_argument("--sheet", required=True, help="their filled sheet.csv")
    reg = sub.add_parser("registry", help="the approved synthetic voices and likenesses (config/synthetic-approvals.json)")
    reg.add_argument("action", nargs="?", choices=["list", "check", "add", "withdraw", "verify"], default="list")
    reg.add_argument("name", nargs="?", help="withdraw, or add on his own say-so: the clone's registry name; "
                     "verify: the first still file")
    reg.add_argument("paths", nargs="*", help="verify: more still files, each checked by its sha256")
    reg.add_argument("--file", default=None, help="the registry file (default: config/synthetic-approvals.json)")
    reg.add_argument("--record", help="add: the scored listening-panel record Krish approved (the optional route)")
    reg.add_argument("--kind", choices=["voice", "likeness"], help="add on his own say-so")
    reg.add_argument("--platform", choices=["elevenlabs", "heygen", "higgsfield"], help="add on his own say-so")
    reg.add_argument("--platform-name", help="add on his own say-so: the platform's own name for the clone")
    reg.add_argument("--platform-ref",
                     help="add on his own say-so: the platform's id for the clone (a reference, not a secret)")
    reg.add_argument("--words", help="Krish's exact words")
    reg.add_argument("--on", help="the date he said them, YYYY-MM-DD")
    return top


def main(argv: list[str] | None = None) -> int:
    from . import gate, panel, registry

    args = parser().parse_args(argv)
    if args.command == "registry" and args.file is None:
        args.file = str(registry.DEFAULT)
    handlers = {"speech": _speech, "export": _export, "twincheck": _twin, "doctor": _doctor, "sources": _sources, "script": _script,
                "evaluate": _evaluate, "gate": _gate, "label-sheet": _label_sheet, "likeness": _likeness, "faceprofile": _faceprofile, "abpack": _abpack, "abscore": _abscore, "abpanel": _abpanel,
                "abrecord": _abrecord, "registry": _registry}
    try:
        if args.command in handlers:
            return handlers[args.command](args)
        return run(args, write_media=args.command == "harvest")
    except (sources.NotApproved, panel.Refused, registry.RegistryError, FileExistsError, gate.GateError) as refused:
        print(f"refused: {refused}")
        return 3


def entrypoint() -> None:
    sys.exit(main())

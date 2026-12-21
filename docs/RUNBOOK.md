# Runbook

## Install (once per home computer)

Needs Python 3.12 (`py -3.12`) and ffmpeg (`winget install Gyan.FFmpeg`). Paste into PowerShell:

```powershell
git clone https://github.com/krishanraja/krish-clone "$env:USERPROFILE\dev\krish-clone"
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\dev\krish-clone\scripts\install-krish-clone.ps1"
```

Do not use `scripts/bootstrap.ps1` for now: it still installs into the old folder, `dev\makeyourmindup\krish-clone`, and on a computer that has the clone it would make a second copy.

The layout is the shared Make Your Mind Up one, flat since 2026-12-06 (`config/studio.json`):

- the code goes to `%USERPROFILE%\dev\krish-clone`, beside content-engine and content-watcher;
- the venv, models and cache go to `%LOCALAPPDATA%\makeyourmindup\krish-clone\`;
- content-watcher comes from its clone at `%USERPROFILE%\dev\content-watcher` if there is one, otherwise straight from GitHub;
- CPU-only packages (no compiler); the face models download once, sha256 checked; it ends with `clone doctor`.

## First run: the approved episodes (3 Posts)

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\dev\krish-clone\scripts\run-first-sources.ps1"
```

1. `clone doctor`.
2. `clone inventory`: measures everything in `H:\My Drive\Ventures\Active Ventures\makeyourmindup\3 Posts`; writes only `manifest.json` and `inventory.md` to `H:\My Drive\Ventures\Side Hustles, Tools & Projects\Krish Clone - Assets`.
3. It stops and asks before `clone harvest` writes media.
4. `clone script` writes `reading-script.md` to the library.

Expect roughly an hour or two on a home computer for about 1.8 GB of video (speech transcription and 2 fps face analysis on the CPU). An interrupted run resumes from the cache; a finished one reruns in seconds and adds nothing.

Steps on their own: `-Step inventory`, `-Step harvest`, `-Step script`.

## Next: the free local evaluation

Everything here runs on the home computer and spends nothing. It reads face and voice media, so it never runs in a cloud session. In PowerShell:

```powershell
$clone   = "$env:LOCALAPPDATA\makeyourmindup\krish-clone\venv\Scripts\clone.exe"
$Library = "H:\My Drive\Ventures\Side Hustles, Tools & Projects\Krish Clone - Assets"
$Inbox   = "H:\My Drive\Ventures\Active Ventures\makeyourmindup\Video Engine\Inbox"

# 1. Update the existing clone, then check.
git -C "$env:USERPROFILE\dev\krish-clone" pull --ff-only
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\dev\krish-clone\scripts\install-krish-clone.ps1"
& $clone doctor

# 2. Inventory, then harvest, both approved sources. Read inventory.md before each harvest.
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\dev\krish-clone\scripts\run-first-sources.ps1"
& $clone inventory $Inbox --source inbox --out $Library
& $clone harvest   $Inbox --source inbox --out $Library

# 3. Twin pre-flight on each phone take, against the headshots.
Get-ChildItem "$Library\Video\*.mp4" | ForEach-Object { & $clone twincheck $_.FullName --gallery (Get-ChildItem "$Library\Photos\*.png").FullName }

# 4. His own spread from the harvested clean clips, and any clone audio judged against it.
& $clone evaluate --real (Get-ChildItem "$Library\voice\clean\*.wav" | Select-Object -First 20).FullName --clone "<clone audio>"

# 5. The likeness baseline: a HeyGen video already made with the approved avatar "Krish Raja", judged against
#    the seed photos at the top of Photos (not "All other photos"). Use a video that already exists; making a
#    new one is a generation and waits for his yes. Any other generator's output is judged the same way later.
& $clone likeness --real (Get-ChildItem "$Library\Photos\*.png").FullName --clone "<an existing HeyGen video>.mp4"
```

`twincheck`, `evaluate` and `likeness` need no source.

The recordings kept in the library itself are the approved source `library` (Krish, 2026-11-14, decision 5.7), for inventory only: it measures them and writes only `manifest.json` and `inventory.md`, copies no media and spends nothing. Point it at the three raw folders, never the whole library, so it does not re-read its own output or the `voice/compressed` copies:

```powershell
& $clone inventory "$Library\Video" "$Library\voice\uncompressed" "$Library\voice\archive" --source library --out $Library
```

A harvest of these recordings, and any upload, waits for Krish's yes.

## Adding a source

Only Krish approves a source, one at a time:

```powershell
& "$env:LOCALAPPDATA\makeyourmindup\krish-clone\venv\Scripts\clone.exe" sources
& "$env:LOCALAPPDATA\makeyourmindup\krish-clone\venv\Scripts\clone.exe" sources approve camera --local-path "H:\My Drive\...\Camera"
```

Then run `inventory` and `harvest` with `--source camera` into the same library. Repeats of audio already kept are skipped.

## After the voice session

Drop the recording into an approved folder (or approve its folder), harvest it, then:

```powershell
clone export elevenlabs --library "<library>" --out "<library>\elevenlabs-upload"
```

The MP3s meet ElevenLabs' PVC spec (192 kbps, about -20 LUFS, -3 dB true peak, 30 minute files). Uploading them is a manual step Krish approves; nothing in this engine uploads.

## Before uploading a HeyGen twin recording

```powershell
clone twincheck "<recording>.mp4" --gallery "<library>\face\photos\*.jpg"
```

`ready` or `reshoot`, with the reason for each check. See `docs/CAPTURE.md`.

## Judging a clone

```powershell
clone evaluate --real <5+ real clips> --clone <clone clips>
clone likeness --real (Get-ChildItem "<library>\Photos\*.png").FullName --clone "<generated stills or video>"
clone label-sheet --takes <folder of clone takes> --out <runtime>\gate\labels.csv
clone gate --real <20 clean clips> --takes <folder of clone takes> --labels <runtime>\gate\labels.csv --out <runtime>\gate\<date>
clone abpack --real <real clips> --clone <clone clips> --out <folder>
clone abscore --key <folder>\KEY-do-not-share.json --answers answers.csv
```

See `docs/EVALUATION.md`, and `docs/GATE.md` for the take gate (home computer only; trusted only at 80% agreement with his labels).

## Labelling takes (Krish, about 5 minutes)

Krish ruled on 2026-12-04 that he labels about 16 clone takes so the gate can be trusted. This is all of it (`docs/GATE.md` has the same steps beside the gate's rules). It runs on his home computer, in PowerShell, where the takes and his real clips live.

1. **Download the takes.** In ElevenLabs, open the speech history and download the takes from rounds 5 to 7 of the Krish v2 voiceover (`docs/GENERATORS.md`, the round log) into one folder, for example `$env:LOCALAPPDATA\makeyourmindup\krish-clone\gate\takes-rounds-5-7`. Downloading a take already made spends no credits. Making a new take is a generation, which spends credits and waits for his yes.
2. **Make the sheet.**
   ```powershell
   $clone = "$env:LOCALAPPDATA\makeyourmindup\krish-clone\venv\Scripts\clone.exe"
   $gate  = "$env:LOCALAPPDATA\makeyourmindup\krish-clone\gate"
   & $clone label-sheet --takes "$gate\takes-rounds-5-7" --out "$gate\labels-rounds-5-7.csv"
   ```
   It writes a CSV with the header `take,label` and one row per take, sorted by file name, label empty. The names are exactly the ones `clone gate --takes` keys its verdicts by (the same audio and video files, folders searched). It never overwrites a sheet already there, and it refuses two takes with one file name.
3. **Listen and type.** Open the sheet (Excel or Notepad), play each take, and type `pass` or `fail` in its label cell. Save it as CSV. A row left blank is skipped and counted in the report as not labelled, never read as a label; any word other than pass or fail is refused.
4. **Run the gate.**
   ```powershell
   & $clone gate --real (Get-ChildItem "<library>\voice\clean\*.wav" | Select-Object -First 20).FullName `
     --takes "$gate\takes-rounds-5-7" --labels "$gate\labels-rounds-5-7.csv" --out "$gate\$(Get-Date -Format yyyy-MM-dd)"
   ```
   `--out` must be a folder outside this repository. The summary's `agreement.trusted` turns true at 80% agreement with his labels over 10 or more labelled takes; `left_blank` says how many rows he left empty.
5. **Then:** wire the gate in front of his ear only if `trusted` is true. If it is not, read which takes disagreed (`gate_pass_krish_fail`, `gate_fail_krish_pass`) before moving any bar in `config/gate.json`.

The labels file holds only take file names and pass or fail, nothing private, but it stays on his machine and out of this repository anyway (both commands refuse an `--out` inside it).

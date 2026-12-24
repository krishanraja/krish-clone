import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from krish_clone import cli, library, report, voice

from .helpers import FFMPEG, make_audio

HAS_NUMPY = importlib.util.find_spec("numpy") is not None


@unittest.skipUnless(FFMPEG, "ffmpeg not installed")
class LibraryTest(unittest.TestCase):
    def test_voice_segments_are_cut_at_full_rate_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            master = make_audio(root / "master.wav", "sine=frequency=220:sample_rate=48000", 10)
            lib = library.Library(root / "lib")
            segment = voice.judge(voice.Segment(2.0, 6.0, "hello", snr_db=40))
            name = lib.add_voice("abc", master, segment)
            written = root / "lib" / "voice" / "clean" / name
            before = written.read_bytes()
            lib.add_voice("abc", master, segment)  # a rerun changes nothing
            self.assertEqual(written.read_bytes(), before)
            lib.save()
            again = library.Library(root / "lib")
            self.assertEqual(again.manifest["voice"][name]["text"], "hello")
            from krish_clone import media

            probe = media.probe(written)
            self.assertAlmostEqual(probe.duration, 4.0, delta=0.05)
            self.assertFalse(list((root / "lib").rglob("*.part*")))

    def test_photos_are_copied_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            photo = root / "p.jpg"
            photo.write_bytes(b"\xff\xd8not really a jpeg")

            class Still:
                t = None
                source = "p.jpg"

                def as_dict(self):
                    return {"source": "p.jpg", "t": None, "tier": "keep"}

            lib = library.Library(root / "lib")
            name = lib.add_still("key", photo, Still())
            self.assertEqual((root / "lib" / "face" / "photos" / name).read_bytes(), photo.read_bytes())
            self.assertEqual(lib.manifest["face"][name]["source"], "key")


@unittest.skipUnless(HAS_NUMPY, "numpy not installed")
class SharedAudioTest(unittest.TestCase):
    """The clean minutes decide whether a paid clone goes ahead, and the sources are read one command at a time."""

    def heard(self, seed, lead=0.0):
        import numpy

        rng = numpy.random.default_rng(seed)
        body = numpy.repeat(rng.uniform(-35, -12, 200), 10)[:2000]
        before = int(lead / voice.FRAME)
        contour = voice.envelope(numpy.concatenate((numpy.full(before, -75.0), body)))
        segment = voice.judge(voice.Segment(lead + 2.0, lead + 14.0, "hello", snr_db=40))
        self.assertEqual(segment.tier, "clean")
        return voice.VoiceRead("x", len(contour) * voice.FRAME, -60, {}, "words", [segment], contour)

    def inventory(self, root, runs):
        """Inventory each folder with its own command, into one library, as docs/RUNBOOK.md does with the sources."""
        reads = {}
        for folder, heard in runs:
            (root / folder).mkdir(exist_ok=True)
            path = root / folder / "take.wav"
            path.write_bytes(f"recording {folder}".encode())
            reads[path.name + folder] = heard
            printed = io.StringIO()
            with mock.patch.object(cli, "RUNTIME", root / "runtime"), \
                    mock.patch.object(cli.media, "has_audio_stream", lambda p: True), \
                    mock.patch.object(cli.voice, "read", lambda p, verifier=None: reads[p.name + p.parent.name]), \
                    redirect_stdout(printed):
                code = cli.main(["inventory", str(path), "--sample", "--no-face", "--out", str(root / "lib")])
            self.assertEqual(code, 0)
        return library.Library(root / "lib").manifest, printed.getvalue()

    def test_audio_two_sources_share_is_counted_once_across_two_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            same, other_cut, fresh = self.heard(1), self.heard(1, lead=5.0), self.heard(2)
            manifest, _ = self.inventory(root, [("episodes", same), ("inbox", other_cut), ("library", fresh)])
            self.assertEqual(len(manifest["voice"]), 2)  # the shared 12 seconds once, the new 12 seconds once
            self.assertEqual(len(manifest["duplicates"]), 1)
            manifest, _ = self.inventory(root, [("episodes", same), ("inbox", other_cut)])  # a rerun changes no count
            self.assertEqual((len(manifest["voice"]), len(manifest["duplicates"])), (2, 1))

    def test_audio_an_older_library_counted_twice_is_not_dropped_from_both_files(self):
        """Libraries made before 24 December 2026 may hold both copies. A rerun must not call each a repeat of the
        other, or a harvest would write neither."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs = [("episodes", self.heard(1)), ("inbox", self.heard(1, lead=5.0))]
            with mock.patch.object(cli, "_kept_before", lambda lib, this_run: {}):
                manifest, _ = self.inventory(root, runs)
            self.assertEqual((len(manifest["voice"]), manifest.get("duplicates")), (2, None))
            manifest, _ = self.inventory(root, runs)
            self.assertEqual((len(manifest["voice"]), manifest.get("duplicates")), (2, None))

    def test_a_library_measured_elsewhere_says_what_it_could_not_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.inventory(root, [("episodes", self.heard(1))])
            shutil.rmtree(root / "runtime")
            _, printed = self.inventory(root, [("inbox", self.heard(1, lead=5.0))])
            self.assertIn("not compared with 1 file(s)", printed)


class ReportTest(unittest.TestCase):
    def test_inventory_states_minutes_against_the_targets(self):
        manifest = {"sources": {"k": {"file": "a.mp4", "kind": "video", "minutes": {"clean": 12.0, "review": 3.0},
                                      "rejected_reasons": ["noisy", "noisy", "too short"]}},
                    "voice": {"v": {"duration": 720.0, "tier": "clean"}, "r": {"duration": 180.0, "tier": "review"}},
                    "face": {"f": {"source": "k", "t": 1.0, "yaw": 0, "pitch": 0}}}
        text = report.render(manifest)
        self.assertIn("Clean: **12.0 min** against 30 min", text)
        self.assertIn("Shortfall to the minimum: **18.0 min**", text)
        self.assertIn("- noisy: 2", text)
        self.assertIn("| a.mp4 | video | 12.00 | 3.00 | 1 |", text)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(FFMPEG, "ffmpeg not installed")
class ExportTest(unittest.TestCase):
    def test_elevenlabs_export_meets_the_pvc_format(self):
        from krish_clone import export, media

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib = library.Library(root / "lib")
            master = make_audio(root / "m.wav", "aevalsrc='0.05*sin(2*PI*180*t)*lt(mod(t,1),0.7)':s=48000", 20)
            for start in (0.0, 8.0):
                lib.add_voice("k", master, voice.judge(voice.Segment(start, start + 6.0, f"s{start}", snr_db=40)))
            lib.save()
            result = export.elevenlabs(root / "lib", root / "out")
            target = root / "out" / "elevenlabs-pvc-01.mp3"
            self.assertEqual(len(result["files"]), 1)
            self.assertAlmostEqual(media.probe(target).duration, 12.8, delta=0.3)
            from content_watcher.read.audio import loudness

            level = loudness(target)
            self.assertAlmostEqual(level["integrated_lufs"], export.PVC_LOUDNESS, delta=1.5)
            self.assertLessEqual(level["true_peak_dbfs"], export.PVC_TRUE_PEAK + 0.5)
            with self.assertRaises(FileExistsError):
                export.elevenlabs(root / "lib", root / "out")

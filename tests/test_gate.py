import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from krish_clone import cli, gate

from .synthvoice import embed, read_wav, voice, write_wav

ROOT = Path(__file__).resolve().parents[1]
CLONE_TIMBRE = [0.6, 1.0, 0.3, 0.6, 0.2, 0.4, 0.1, 0.2]


def real_clips(n=4):
    return {f"real{i}.wav": voice(seed=i) for i in range(n)}


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        self.settings = gate.load_config()["takes"]["delivery"]

    def test_measures_follow_what_the_voice_was_built_with(self):
        steady = gate.delivery(voice(seed=1), self.settings)
        flat = gate.delivery(voice(seed=1, swing=0), self.settings)
        rushed = gate.delivery(voice(seed=1, rate=7, pause=0), self.settings)
        self.assertGreater(steady["pitch_range_semitones"], 3)
        self.assertLess(flat["pitch_range_semitones"], 0.5)
        self.assertAlmostEqual(steady["speaking_rate_peaks_per_s"], 4.0, delta=0.6)
        self.assertAlmostEqual(rushed["speaking_rate_peaks_per_s"], 7.0, delta=0.8)
        self.assertGreater(steady["pause_share"], 0.15)
        self.assertAlmostEqual(steady["median_pause_s"], 0.5, delta=0.15)
        self.assertEqual(rushed["pause_share"], 0.0)
        self.assertAlmostEqual(steady["median_f0_hz"], 120, delta=20)

    def test_silence_gives_no_reading_rather_than_a_number(self):
        import numpy

        quiet = gate.delivery(numpy.zeros(16_000, dtype=numpy.float32), self.settings)
        self.assertIsNone(quiet["pitch_range_semitones"])
        self.assertIsNone(quiet["speaking_rate_peaks_per_s"])


class TakeGateTest(unittest.TestCase):
    def setUp(self):
        self.config = gate.load_config()
        self.takes = {"good.wav": voice(seed=10), "flat.wav": voice(seed=11, swing=0),
                      "rushed.wav": voice(seed=12, rate=7, pause=0), "stranger.wav": voice(seed=13, timbre="stranger")}

    def test_each_take_gets_a_verdict_and_its_reasons(self):
        result = gate.gate_takes(real_clips(), self.takes, embed, self.config)
        by = {r["take"]: r for r in result["takes"]}
        self.assertEqual(by["good.wav"]["verdict"], "pass")
        self.assertIn("pitch_range_semitones", by["flat.wav"]["failed"])
        self.assertTrue({"speaking_rate_peaks_per_s", "pause_share", "median_pause_s"} <= set(by["rushed.wav"]["failed"]))
        self.assertIn("identity", by["stranger.wav"]["failed"])
        summary = result["summary"]
        self.assertEqual((summary["takes"], summary["passed"]), (4, 1))
        self.assertFalse(summary["agreement"]["trusted"])
        self.assertIn("home computer", summary["where"])
        self.assertEqual(summary["config_sha256"], gate.block_sha256(self.config["takes"]))

    def test_thresholds_come_from_config(self):
        loose = copy.deepcopy(self.config)
        loose["takes"]["delivery"]["measures"]["pitch_range_semitones"]["absolute"] = 50
        loose["takes"]["identity"]["margin"] = 1.0
        by = {r["take"]: r for r in gate.gate_takes(real_clips(), self.takes, embed, loose)["takes"]}
        self.assertNotIn("pitch_range_semitones", by["flat.wav"]["failed"])
        self.assertNotIn("identity", by["stranger.wav"]["failed"])

    def test_too_few_real_clips_is_refused(self):
        with self.assertRaises(gate.GateError):
            gate.gate_takes(real_clips(2), self.takes, embed, self.config)

    def test_agreement_is_trusted_only_at_the_bar_over_enough_labels(self):
        takes = {f"ok{i}.wav": voice(seed=20 + i) for i in range(6)}
        takes.update({f"bad{i}.wav": voice(seed=40 + i, timbre="stranger") for i in range(6)})
        right = {name: ("pass" if name.startswith("ok") else "fail") for name in takes}
        result = gate.gate_takes(real_clips(), takes, embed, self.config, right)
        agree = result["summary"]["agreement"]
        self.assertEqual(agree["share"], 1.0)
        self.assertTrue(agree["trusted"], agree["why"])

        wrong = dict(right)
        for name in ["ok0.wav", "ok1.wav", "bad0.wav"]:
            wrong[name] = "fail" if wrong[name] == "pass" else "pass"
        agree = gate.gate_takes(real_clips(), takes, embed, self.config, wrong)["summary"]["agreement"]
        self.assertEqual(agree["share"], 0.75)
        self.assertFalse(agree["trusted"])
        self.assertIn("under the 80% bar", agree["why"])
        self.assertEqual(agree["gate_pass_krish_fail"], ["ok0.wav", "ok1.wav"])
        self.assertEqual(agree["gate_fail_krish_pass"], ["bad0.wav"])

        few = {name: right[name] for name in list(right)[:5]}
        few["missing.wav"] = "pass"
        agree = gate.gate_takes(real_clips(), takes, embed, self.config, few)["summary"]["agreement"]
        self.assertFalse(agree["trusted"])
        self.assertIn("only 5 labelled takes", agree["why"])
        self.assertEqual(agree["labels_without_a_take"], ["missing.wav"])

    def test_a_gate_that_fails_every_take_is_not_trusted_on_his_real_labels(self):
        """His labels of 2026-12-07 are 16 fails, so a gate that refused everything agrees with all of them."""
        labels = gate.read_labels(ROOT / "docs" / "labels" / "2026-12-07-rounds-5-7.csv")
        self.assertEqual((len(labels), set(labels.values())), (16, {"fail"}))
        agree = gate.agreement({take: "fail" for take in labels}, labels, self.config)
        self.assertEqual(agree["share"], 1.0)
        self.assertFalse(agree["trusted"], agree["why"])
        self.assertIn("no labelled take is a pass", agree["why"])

    def test_his_real_sheet_leaves_the_endings_off_and_still_finds_its_takes(self):
        labels = gate.read_labels(ROOT / "docs" / "labels" / "2026-12-07-rounds-5-7.csv")
        takes = {"take01.mp3": voice(seed=13, timbre="stranger"), "take02.mp3": voice(seed=10)}
        agree = gate.gate_takes(real_clips(), takes, embed, self.config, labels)["summary"]["agreement"]
        self.assertEqual((agree["labelled_and_scored"], agree["gate_pass_krish_fail"]), (2, ["take02.mp3"]))
        self.assertEqual(len(agree["labels_without_a_take"]), 14)
        with self.assertRaises(gate.GateError):
            gate.named_takes({"take01": "fail"}, ["take01.mp3", "take01.wav"])
        with self.assertRaises(gate.GateError):
            gate.named_takes({"take01": "fail", "take01.mp3": "pass"}, ["take01.mp3"])

    def test_the_bar_is_held_on_his_passes_and_on_his_fails(self):
        def read(gate_says, passed, failed):
            labels = {f"p{i}": "pass" for i in range(passed)} | {f"f{i}": "fail" for i in range(failed)}
            return gate.agreement({take: gate_says(take) for take in labels}, labels, self.config)

        never = read(lambda take: "fail", 3, 13)  # 13 of 16 agree, 81%, and it refused every take he liked
        self.assertGreaterEqual(never["share"], never["bar"])
        self.assertFalse(never["trusted"], never["why"])
        self.assertIn("0 of the 3 takes he marked pass", never["why"])
        always = read(lambda take: "pass", 13, 3)
        self.assertGreaterEqual(always["share"], always["bar"])
        self.assertFalse(always["trusted"], always["why"])
        right = read(lambda take: "pass" if take.startswith("p") else "fail", 3, 13)
        self.assertTrue(right["trusted"], right["why"])
        self.assertEqual(right["by_his_label"]["pass"], {"labelled": 3, "agree": 3, "share": 1.0})


class LabelsAndReportsTest(unittest.TestCase):
    def test_labels_read_from_json_or_csv_and_refuse_other_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp) / "labels.json"
            j.write_text(json.dumps({"a.wav": "Pass", "sub/b.wav": "fail"}), encoding="utf-8")
            self.assertEqual(gate.read_labels(j), {"a.wav": "pass", "b.wav": "fail"})
            c = Path(tmp) / "labels.csv"
            c.write_text("take,label\na.wav,pass\nb.wav, fail\n", encoding="utf-8")
            self.assertEqual(gate.read_labels(c), {"a.wav": "pass", "b.wav": "fail"})
            c.write_text("take,label\na.wav,maybe\n", encoding="utf-8")
            with self.assertRaises(gate.GateError):
                gate.read_labels(c)
            with self.assertRaises(gate.GateError):
                gate.read_labels(Path(tmp) / "none.csv")

    def test_one_report_per_take_and_never_an_overwrite(self):
        result = gate.gate_takes(real_clips(), {"one.wav": voice(seed=9), "two.wav": voice(seed=8, swing=0)},
                                 embed, gate.load_config())
        with tempfile.TemporaryDirectory() as tmp:
            written = gate.write_reports(result, Path(tmp) / "run")
            names = sorted(p.name for p in written)
            self.assertEqual(names, ["gate-report.json", "one.wav.gate.json", "two.wav.gate.json"])
            take = json.loads((Path(tmp) / "run" / "takes" / "two.wav.gate.json").read_text(encoding="utf-8"))
            self.assertEqual(take["verdict"], "fail")
            self.assertIn("home computer", take["where"])
            with self.assertRaises(FileExistsError):
                gate.write_reports(result, Path(tmp) / "run")

    def test_each_take_report_names_the_sha256_of_its_bytes(self):
        import hashlib

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "one.wav"
            path.write_bytes(b"not really audio, only bytes to hash")
            hashes = gate.file_hashes([path])
            self.assertEqual(hashes, {"one.wav": hashlib.sha256(path.read_bytes()).hexdigest()})
            result = gate.gate_takes(real_clips(), {"one.wav": voice(seed=9)}, embed, gate.load_config(),
                                     hashes=hashes)
            take = result["takes"][0]
            self.assertEqual(take["file"], "one.wav")
            self.assertEqual(take["sha256"], hashes["one.wav"])
            self.assertEqual(result["summary"]["gated"],
                             [{"file": "one.wav", "sha256": hashes["one.wav"], "verdict": take["verdict"],
                               "reasons": take["failed"]}])

    def test_two_files_with_one_name_are_refused(self):
        with self.assertRaises(gate.GateError):
            gate.named([Path("a/x.wav"), Path("b/x.wav")], lambda p: None)


class PhrasesTest(unittest.TestCase):
    def setUp(self):
        self.config = gate.load_config()
        self.phrases = {f"p{i}.wav": voice(seed=100 + i, seconds=3) for i in range(20)}
        self.stock = {f"s{i}.wav": voice(seed=300 + i, seconds=3, timbre="stranger", f0=180) for i in range(4)}

    def test_a_distinct_clone_separates_and_the_report_says_weak_factor(self):
        clone = {f"c{i}.wav": voice(seed=200 + i, seconds=3, timbre=CLONE_TIMBRE) for i in range(6)}
        result = gate.gate_phrases(real_clips(), self.phrases, clone, self.stock, embed, self.config)
        self.assertEqual(result["verdict"], "separates")
        self.assertEqual(result["accepted"]["phrases"], 0.95)
        self.assertEqual(result["role"], "weak factor only")
        self.assertIn("paired device", result["weak_factor"])
        self.assertEqual(result["bar"]["declared_on"], "2026-12-04")
        self.assertEqual(result["bar"]["sha256"], gate.block_sha256(self.config["phrases"]))

    def test_a_clone_that_sounds_like_him_does_not_separate(self):
        clone = {f"c{i}.wav": voice(seed=400 + i, seconds=3) for i in range(6)}
        result = gate.gate_phrases(real_clips(), self.phrases, clone, self.stock, embed, self.config)
        self.assertEqual(result["verdict"], "does not separate")
        self.assertEqual(result["role"], "weak factor only")

    def test_under_the_declared_minimums_says_so(self):
        few = dict(list(self.phrases.items())[:5])
        result = gate.gate_phrases(real_clips(), few, {}, self.stock, embed, self.config)
        self.assertEqual(result["verdict"], "not enough clips")
        self.assertIn("phrases: 5 of 20", result["why"])

    def test_a_bar_with_no_declared_date_refuses_to_run(self):
        undeclared = copy.deepcopy(self.config)
        undeclared["phrases"]["declared_on"] = ""
        with self.assertRaises(gate.GateError):
            gate.gate_phrases(real_clips(), self.phrases, {}, self.stock, embed, undeclared)


class FakeVerifier:
    """Stands in for SpeechBrain's ECAPA; the CLI only needs .embed."""

    def __init__(self, enrolment, cache):
        self.embed = embed


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        with mock.patch("krish_clone.speaker.Verifier", FakeVerifier), \
                mock.patch("krish_clone.media.samples16k", read_wav), \
                mock.patch("builtins.print"):
            return cli.main(argv)

    def test_gate_writes_reports_and_measures_agreement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "real").mkdir()
            (root / "takes").mkdir()
            for i in range(4):
                write_wav(root / "real" / f"r{i}.wav", voice(seed=i))
            write_wav(root / "takes" / "good.wav", voice(seed=10))
            write_wav(root / "takes" / "stranger.wav", voice(seed=13, timbre="stranger"))
            labels = root / "labels.json"
            labels.write_text(json.dumps({"good.wav": "pass", "stranger.wav": "fail"}), encoding="utf-8")
            code = self.run_cli(["gate", "--real", str(root / "real"), "--takes", str(root / "takes"),
                                 "--labels", str(labels), "--out", str(root / "out")])
            self.assertEqual(code, 1)  # one take fails
            summary = json.loads((root / "out" / "gate-report.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["verdicts"], {"good.wav": "pass", "stranger.wav": "fail"})
            self.assertEqual(summary["agreement"]["share"], 1.0)
            self.assertFalse(summary["agreement"]["trusted"])  # two labels are under min_labels
            self.assertTrue((root / "out" / "takes" / "good.wav.gate.json").exists())
            self.assertEqual(self.run_cli(["gate", "--real", str(root / "real"), "--takes", str(root / "takes"),
                                           "--out", str(root / "out")]), 3)  # refused: no overwrite

    def test_gate_refuses_an_out_folder_inside_the_repository(self):
        repo = Path(cli.__file__).resolve().parents[1]
        self.assertEqual(self.run_cli(["gate", "--real", "x", "--takes", "y", "--out", str(repo / "reports")]), 2)

    def test_phrases_mode_from_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("real", "phrases", "clone", "stock"):
                (root / folder).mkdir()
            for i in range(4):
                write_wav(root / "real" / f"r{i}.wav", voice(seed=i))
            for i in range(20):
                write_wav(root / "phrases" / f"p{i}.wav", voice(seed=100 + i, seconds=3))
            for i in range(5):
                write_wav(root / "clone" / f"c{i}.wav", voice(seed=200 + i, seconds=3, timbre=CLONE_TIMBRE))
            for i in range(3):
                write_wav(root / "stock" / f"s{i}.wav", voice(seed=300 + i, seconds=3, timbre="stranger", f0=180))
            code = self.run_cli(["gate", "--real", str(root / "real"), "--phrases", str(root / "phrases"),
                                 "--clone", str(root / "clone"), "--stock", str(root / "stock"), "--out", str(root / "out")])
            report = json.loads((root / "out" / "gate-report.json").read_text(encoding="utf-8"))
            self.assertEqual((code, report["verdict"]), (0, "separates"))
            self.assertEqual(report["role"], "weak factor only")


if __name__ == "__main__":
    unittest.main()


class LabelSheetTest(unittest.TestCase):
    """clone label-sheet writes the empty sheet Krish fills; discovery is by extension, so no audio is needed."""

    def run_cli(self, argv):
        with mock.patch("builtins.print"):
            return cli.main(argv)

    def make_takes(self, root):
        takes = root / "takes"
        (takes / "round6").mkdir(parents=True)
        for name in ("r7-b.mp3", "r5-a.mp3", "notes.txt", "cover.png"):
            (takes / name).write_bytes(b"x")
        (takes / "round6" / "r6-c.wav").write_bytes(b"x")
        (takes / "r6-clip.mp4").write_bytes(b"x")
        return takes

    def test_one_blank_row_per_take_sorted_with_the_names_the_gate_uses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            takes = self.make_takes(root)
            sheet = root / "labels" / "rounds-5-7.csv"
            self.assertEqual(self.run_cli(["label-sheet", "--takes", str(takes), "--out", str(sheet)]), 0)
            self.assertEqual(sheet.read_text(encoding="utf-8").splitlines(),
                             ["take,label", "r5-a.mp3,", "r6-c.wav,", "r6-clip.mp4,", "r7-b.mp3,"])
            self.assertEqual(sorted(p.name for p in cli._takes([str(takes)])),
                             ["r5-a.mp3", "r6-c.wav", "r6-clip.mp4", "r7-b.mp3"])

    def test_the_unfilled_sheet_reads_as_no_labels_and_every_row_blank(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sheet = root / "s.csv"
            self.run_cli(["label-sheet", "--takes", str(self.make_takes(root)), "--out", str(sheet)])
            labels, blank = gate.read_label_sheet(sheet)
            self.assertEqual(labels, {})
            self.assertEqual(blank, ["r5-a.mp3", "r6-c.wav", "r6-clip.mp4", "r7-b.mp3"])

    def test_a_partly_filled_sheet_reads_its_labels_and_counts_the_blanks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sheet = root / "s.csv"
            self.run_cli(["label-sheet", "--takes", str(self.make_takes(root)), "--out", str(sheet)])
            filled = sheet.read_text(encoding="utf-8").replace("r5-a.mp3,", "r5-a.mp3,pass") \
                .replace("r7-b.mp3,", "r7-b.mp3, Fail ")
            sheet.write_text("﻿" + filled, encoding="utf-8")  # Excel's CSV UTF-8 adds a byte order mark
            labels, blank = gate.read_label_sheet(sheet)
            self.assertEqual(labels, {"r5-a.mp3": "pass", "r7-b.mp3": "fail"})
            self.assertEqual(blank, ["r6-c.wav", "r6-clip.mp4"])
            self.assertEqual(gate.read_labels(sheet), labels)
            result = gate.gate_takes(real_clips(), {"r5-a.mp3": voice(seed=9)}, embed, gate.load_config(),
                                     labels, blank=blank)
            self.assertEqual(result["summary"]["agreement"]["left_blank"], 2)
            self.assertEqual(result["summary"]["agreement"]["left_blank_takes"], ["r6-c.wav", "r6-clip.mp4"])
            self.assertEqual(result["summary"]["agreement"]["labelled_and_scored"], 1)

    def test_never_overwrites_and_refuses_the_repository_and_an_empty_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            takes = self.make_takes(root)
            sheet = root / "s.csv"
            sheet.write_text("take,label\nr5-a.mp3,pass\n", encoding="utf-8")
            self.assertEqual(self.run_cli(["label-sheet", "--takes", str(takes), "--out", str(sheet)]), 3)
            self.assertEqual(sheet.read_text(encoding="utf-8"), "take,label\nr5-a.mp3,pass\n")
            repo = Path(cli.__file__).resolve().parents[1]
            self.assertEqual(self.run_cli(["label-sheet", "--takes", str(takes), "--out", str(repo / "l.csv")]), 2)
            self.assertFalse((repo / "l.csv").exists())
            (root / "empty").mkdir()
            self.assertEqual(self.run_cli(["label-sheet", "--takes", str(root / "empty"),
                                           "--out", str(root / "e.csv")]), 3)
            self.assertFalse((root / "e.csv").exists())

    def test_two_takes_with_one_file_name_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("a", "b"):
                (root / folder).mkdir()
                (root / folder / "take.mp3").write_bytes(b"x")
            self.assertEqual(self.run_cli(["label-sheet", "--takes", str(root / "a"), str(root / "b"),
                                           "--out", str(root / "s.csv")]), 3)
            self.assertFalse((root / "s.csv").exists())

    def test_a_filled_label_with_no_take_name_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Path(tmp) / "s.csv"
            sheet.write_text("take,label\n,pass\n", encoding="utf-8")
            with self.assertRaises(gate.GateError):
                gate.read_label_sheet(sheet)

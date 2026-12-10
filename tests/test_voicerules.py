import hashlib
import json
import os
import unittest
from pathlib import Path

from krish_clone import voicerules

KILL = {
    "hard": {
        "em_dash": {"chars": ["\u2014"], "message": "No em dashes."},
        "words": {"list": ["seamless", "game-changer"], "message": "Banned word."},
        "phrases": {"list": ["at the end of the day"], "message": "Banned phrase."},
        "us_spellings": {"map": {"organize": "organise"}, "message": "British spelling."},
        "unicode_bold": {"range": ["\\u{1D400}", "\\u{1D7FF}"], "message": "No Unicode bold."},
        "emoji_bullets": {"message": "No emoji bullets."},
    }
}


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class ScriptCheckTest(unittest.TestCase):
    def test_every_hit_is_reported_with_its_line(self):
        text = "A clean line.\nIt was seamless \u2014 at the end of the day.\nWe organize it."
        found = voicerules.check_script(text, KILL)
        rules = sorted(h.rule for h in found.hits)
        self.assertEqual(rules, ["em_dash", "phrases", "us_spellings", "words"])
        self.assertTrue(all(h.line in (2, 3) for h in found.hits))

    def test_a_rule_it_cannot_apply_is_named(self):
        found = voicerules.check_script("Plain words.", KILL)
        self.assertEqual(found.hits, [])
        self.assertIn("emoji_bullets", found.not_applied)
        self.assertIn("unicode_bold", found.applied)

    def test_a_missing_checkout_stops_the_run(self):
        with self.assertRaises(voicerules.VoiceUnavailable):
            voicerules.load_kill_list(local="/nonexistent/ai-harness")

    @unittest.skipUnless(os.environ.get("KRISH_CLONE_AI_HARNESS"), "needs a local ai-harness checkout")
    def test_the_live_kill_list_reads_at_a_pinned_commit(self):
        rev, kl_sha, kill = voicerules.load_kill_list()
        self.assertRegex(rev, r"^[0-9a-f]{40}$")
        self.assertIn("em_dash", kill["hard"])
        self.assertEqual(voicerules.check_script("It was seamless.", kill).hits[0].rule, "words")


class SpeechTest(unittest.TestCase):
    PASS = {"ok": True, "pass": True, "hard": [], "distance": 0.3}

    def test_no_receipt_means_unchecked(self):
        self.assertEqual(voicerules.speech_problems("Hello.", None)[0], "unchecked")

    def test_a_pass_on_exactly_these_words(self):
        text = "Words he will say."
        receipt = {"channel": "script", "chunks": [{"sha256": sha(text), "result": self.PASS}]}
        self.assertEqual(voicerules.speech_problems(text, receipt), ("pass", []))

    def test_changed_words_need_a_new_pass(self):
        receipt = {"channel": "script", "chunks": [{"sha256": sha("Old words."), "result": self.PASS}]}
        self.assertEqual(voicerules.speech_problems("New words.", receipt)[0], "unchecked")

    def test_a_hard_fail_or_a_failed_call_stops_it(self):
        text = "Words."
        hard = {"ok": True, "pass": False, "hard": [{"rule": "em_dash"}]}
        self.assertEqual(voicerules.speech_problems(text, {"channel": "script", "chunks": [{"sha256": sha(text), "result": hard}]})[0], "failed")
        self.assertEqual(voicerules.speech_problems(text, {"channel": "script", "chunks": [{"sha256": sha(text), "result": {"ok": False}}]})[0], "unchecked")

    def test_long_text_is_cut_like_ghostwriter(self):
        para = "word " * 1000
        text = "\n\n".join([para.strip()] * 10)
        chunks = voicerules.speech_chunks(text)
        self.assertGreater(len(chunks), 1)
        self.assertEqual("".join(chunks), text)
        self.assertTrue(all(len(c) <= voicerules.CHUNK_MAX for c in chunks))


class PointerTest(unittest.TestCase):
    def test_the_pointer_names_krish_voice_and_copies_no_rule(self):
        data = voicerules.pointer()
        self.assertEqual(data["owner_repo"], "krishanraja/ai-harness")
        self.assertTrue(data["never_copy"])
        registry = json.loads(Path(voicerules.ROOT, "config", "synthetic-approvals.json").read_text(encoding="utf-8"))
        self.assertIn("check_voice", registry["speech"])


if __name__ == "__main__":
    unittest.main()

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .helpers import FFMPEG

HAS_CV = importlib.util.find_spec("cv2") is not None and importlib.util.find_spec("numpy") is not None

# A moving test pattern: no person, sharp, and never a cut on its own.
STEADY = "testsrc2=size={size}:rate=30"


def clip(target: Path, graph: str, seconds: float, *, sound: bool) -> Path:
    audio = ["-f", "lavfi", "-i", "sine=frequency=220"] if sound else []
    subprocess.run([FFMPEG, "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i", graph, *audio, "-t", str(seconds),
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(target)], check=True)
    return target


class OneFace:
    """Stands in for the face model: the same face in the same place, or no face at all."""

    def __init__(self, box):
        self.box = box

    def detect(self, image):
        return [{"box": list(self.box), "det": 0.9, "embedding": None, "pose": (0.0, 2.0, 0.0)}] if self.box else []


@unittest.skipUnless(HAS_CV and FFMPEG, "OpenCV, numpy or ffmpeg not installed")
class TwinCheckTest(unittest.TestCase):
    """`clone twincheck` stands between a phone take and an upload, so it must refuse a bad take and pass a good one."""

    def check(self, graph, seconds, box, *, sound=True):
        from krish_clone import twin, voice

        said = voice.judge(voice.Segment(2.0, 14.0, "hello", snr_db=40))
        heard = voice.VoiceRead("x", seconds, -60.0, {}, "words", [said])
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(twin.voice, "read", lambda path: heard):
            read = twin.check(clip(Path(tmp) / "take.mp4", graph, seconds, sound=sound), OneFace(box), None)
        return read["verdict"], {row["check"] for row in read["checks"] if not row["pass"]}

    def test_a_steady_take_that_meets_the_guide_is_ready(self):
        self.assertEqual(self.check(STEADY.format(size="1920x1080"), 31, (700, 200, 1200, 800)), ("ready", set()))

    def test_a_short_small_cut_and_silent_take_is_sent_back_with_each_reason(self):
        cut = f"{STEADY.format(size='640x360')}[a];color=white:size=640x360:rate=30[b];[a]trim=end=2[c];[c][b]concat=n=2"
        verdict, failed = self.check(cut, 4, None, sound=False)
        self.assertEqual(verdict, "reshoot")
        self.assertEqual(failed, {"length", "resolution", "one continuous take", "face in shot", "speech"})


if __name__ == "__main__":
    unittest.main()

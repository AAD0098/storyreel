import base64
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from storyreel import ElevenLabsTTS, Video, Word, get_tts
from storyreel.cli import main


def response(text):
    return {
        "audio_base64": base64.b64encode(b"mock mp3").decode(),
        "alignment": {
            "characters": list(text),
            "character_start_times_seconds": [i / 10 for i in range(len(text))],
            "character_end_times_seconds": [(i + 1) / 10 for i in range(len(text))],
        },
    }


@patch.dict(os.environ, {"ELEVENLABS_API_KEY": "test-only"})
class TestElevenLabs(unittest.TestCase):
    @patch("storyreel.tts.urllib.request.urlopen")
    def test_word_boundaries_and_audio(self, send):
        text = "  Hé!\n  12"
        data = response(text)
        data["normalized_alignment"] = response("Hey twelve")["alignment"]
        send.return_value = io.BytesIO(json.dumps(data).encode())
        with tempfile.TemporaryDirectory() as tmp:
            speech = get_tts("elevenlabs", voice="abc").synthesize(text, Path(tmp) / "voice")
            self.assertEqual(speech.audio.name, "voice.mp3")
            self.assertEqual(speech.audio.read_bytes(), b"mock mp3")
        req = send.call_args.args[0]
        self.assertEqual(req.full_url.split("?")[0], "https://api.elevenlabs.io/v1/text-to-speech/abc/with-timestamps")
        self.assertEqual(req.get_header("Xi-api-key"), "test-only")
        self.assertEqual(json.loads(req.data)["text"], text)
        self.assertEqual(speech.words, [Word("Hé!", 0.2, 0.5), Word("12", 0.8, 1.0)])
        self.assertAlmostEqual(speech.duration, 1.15)

    @patch("storyreel.tts.urllib.request.urlopen")
    def test_bad_response_leaves_no_audio(self, send):
        short = response("Hi")
        short["alignment"]["character_end_times_seconds"].pop()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "voice"
            for data in (short, response(" "), dict(response("Hi"), alignment=None), dict(response("Hi"), audio_base64="!")):
                send.return_value = io.BytesIO(json.dumps(data).encode())
                with self.assertRaisesRegex(RuntimeError, "ElevenLabs"):
                    ElevenLabsTTS("abc").synthesize("Hi", out)
                self.assertFalse(out.with_suffix(".mp3").exists())

    def test_requires_voice_and_key(self):
        with self.assertRaisesRegex(ValueError, "--voice"):
            get_tts("elevenlabs")
        del os.environ["ELEVENLABS_API_KEY"]
        with self.assertRaisesRegex(RuntimeError, "ELEVENLABS_API_KEY"):
            get_tts("elevenlabs", voice="abc")

    @patch("storyreel.cli.make_videos")
    def test_cli_selects_voice(self, make):
        make.return_value = [Video(Path("sample.mp4"), 1, 1, 2.0)]
        with tempfile.TemporaryDirectory() as tmp:
            story = Path(tmp) / "story.txt"
            story.write_text("Title\n\nSome words.")
            main(["make", str(story), "--tts", "elevenlabs", "--voice", "abc"])
        backend = make.call_args.kwargs["tts"]
        self.assertIsInstance(backend, ElevenLabsTTS)
        self.assertEqual(backend.voice, "abc")

import io
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from storyreel.cli import main


class VoicePreviewTests(unittest.TestCase):
    def test_list_uses_first_matching_voice_in_example(self):
        voices = [{"ShortName": "tr-TR-EmelNeural", "Gender": "Female", "Locale": "tr-TR"}]
        output = io.StringIO()
        with patch("storyreel.tts.list_voices", return_value=voices) as listing, redirect_stdout(output):
            self.assertEqual(main(["voices", "--lang", "tr"]), 0)
        listing.assert_called_once_with("tr")
        self.assertIn("storyreel voices --preview tr-TR-EmelNeural", output.getvalue().splitlines()[-1])

    def test_no_matches(self):
        with patch("storyreel.tts.list_voices", return_value=[]), redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["voices", "--lang", "zz"]), 0)
        self.assertNotIn("--preview", output.getvalue())

    def test_preview_skips_listing_and_replaces_file_only_on_success(self):
        def synthesize(text, path):
            path.write_bytes(b"new audio")

        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        with patch("storyreel.tts.list_voices") as listing:
            target = Path("preview.mp3")
            target.write_bytes(b"old audio")
            args = ["voices", "--preview", "tr-TR-EmelNeural", "Merhaba dünya"]
            with patch("storyreel.tts.EdgeTTS") as engine, redirect_stdout(io.StringIO()):
                speech = engine.return_value.synthesize
                speech.side_effect = RuntimeError("offline")
                with self.assertRaises(RuntimeError):
                    main(args)
                self.assertEqual(target.read_bytes(), b"old audio")
                speech.side_effect = synthesize
                self.assertEqual(main(args), 0)
                engine.assert_called_with(voice="tr-TR-EmelNeural")
                self.assertEqual(speech.call_args.args[0], "Merhaba dünya")
            listing.assert_not_called()
            self.assertEqual(target.read_bytes(), b"new audio")
            self.assertEqual([p.name for p in Path.cwd().iterdir()], [target.name])

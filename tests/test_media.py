import io
import tempfile
import unittest
import wave
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import av

import cli
from file_types import file_types
from media_formats import AUDIO_INPUTS, VIDEO_INPUTS, AUDIO_OUTPUTS, VIDEO_OUTPUTS


class MediaTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "sample.wav"
        with wave.open(str(self.source), "wb") as stream:
            stream.setparams((1, 2, 44100, 0, "NONE", ""))
            stream.writeframes(bytes(22050))

    def command(self, *args, status=0):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            result = cli.main(list(map(str, args)))
        self.assertEqual(result, status, log.getvalue())
        return log.getvalue()

    def test_available_codecs(self):
        self.assertIn("pcm_s24le", self.command("codecs", "--to", ".WAV"))

    def test_batch_audio(self):
        folder = self.root / "music"
        folder.mkdir()
        self.source.rename(folder / self.source.name)
        self.command("batch", folder, "-c", "audio", "-t", "aiff",
                     "--audio-codec", "pcm_s24be", "--sample-rate", "22050", "--channels", "1")
        with av.open(str(next(self.root.rglob("*.aiff")))) as output:
            audio = output.streams.audio[0].codec_context
            self.assertEqual((audio.name, audio.sample_rate, audio.channels), ("pcm_s24be", 22050, 1))
            self.assertIsNotNone(next(output.decode(audio=0)))

    def test_video_override_and_extraction(self):
        movie = self.root / "input.mp4"
        with av.open(str(movie), "w") as out:
            video = out.add_stream("mpeg4", rate=25)
            video.width = video.height = 64
            audio = out.add_stream("aac", rate=44100)
            with av.open(str(self.source)) as source:
                for i, frame in enumerate(source.decode(audio=0)):
                    picture = av.VideoFrame(64, 64, "yuv420p")
                    picture.pts = i
                    for plane in picture.planes:
                        plane.update(bytes(plane.buffer_size))
                    out.mux(video.encode(picture))
                    out.mux(audio.encode(frame))
            out.mux(video.encode())
            out.mux(audio.encode())
        self.command("convert", movie, "-t", "mkv", "--video-codec", "mpeg2video",
                     "--video-bitrate", "1M", "--no-audio")
        with av.open(str(movie.with_suffix(".mkv"))) as result:
            self.assertFalse(result.streams.audio)
            self.assertEqual(result.streams.video[0].codec_context.name, "mpeg2video")
            self.assertIsNotNone(next(result.decode(video=0)))
        self.command("convert", movie, "-t", "m4a", "--audio-codec", "alac")
        with av.open(str(movie.with_suffix(".m4a"))) as result:
            self.assertEqual(result.streams.audio[0].codec_context.name, "alac")

    def test_reject_invalid_options_and_protect_files(self):
        original = self.source.read_bytes()
        dest = self.root / "existing.opus"
        dest.write_bytes(b"keep")
        self.command("convert", self.source, "-t", "wav", "-o", self.source, "--force", status=1)
        for args in [("--audio-codec", "aac"), ("--sample-rate", "44100"), ("--no-audio",)]:
            self.command("convert", self.source, "-t", "opus", "-o", dest, "--force", *args, status=1)
        self.assertEqual(dest.read_bytes(), b"keep")
        self.assertEqual(self.source.read_bytes(), original)
        self.assertFalse(list(self.root.glob("*.uwu-temp-*")))

    def test_menu_coverage(self):
        for ext in VIDEO_INPUTS | AUDIO_INPUTS:
            items = file_types[ext]
            if ext in VIDEO_INPUTS:
                items = items[0][2] + items[1][2]
            targets = AUDIO_OUTPUTS | VIDEO_OUTPUTS if ext in VIDEO_INPUTS else AUDIO_OUTPUTS
            self.assertEqual({action.lower() for _, _, action in items}, targets - {ext[1:]})


if __name__ == "__main__":
    unittest.main()

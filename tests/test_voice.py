from io import BytesIO
import struct
from unittest import TestCase
import wave

from walkie.core import UserError
from walkie.voice import read_wav, SAMPLE_RATE


def wav(rate, count, value=1000, channels=1):
    memory = BytesIO()
    with wave.open(memory, "wb") as file:
        file.setparams((channels, 2, rate, count, "NONE", ""))
        file.writeframes(struct.pack("<h", value) * (count * channels))
    return memory.getvalue()


class AudioTest(TestCase):
    def test_reads_mono_samples_within_limit(self):
        self.assertEqual(len(read_wav(wav(SAMPLE_RATE, SAMPLE_RATE))), 2 * SAMPLE_RATE)

    def test_rejects_silence_before_ASR(self):
        with self.assertRaisesRegex(UserError, "speech"):
            read_wav(wav(SAMPLE_RATE, SAMPLE_RATE, value=0))

    def test_rejects_unbounded_or_incompatible_audio(self):
        for audio in (wav(8000, 8000), wav(SAMPLE_RATE, SAMPLE_RATE, channels=2), b"invalid",
                      wav(SAMPLE_RATE, 31 * SAMPLE_RATE), wav(SAMPLE_RATE, 100)):
            with self.subTest(length=len(audio)), self.assertRaises(UserError):
                read_wav(audio)

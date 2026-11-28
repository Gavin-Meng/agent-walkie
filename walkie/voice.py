"""Offline Qwen3-ASR and a bounded WAV input."""

from io import BytesIO
from pathlib import Path
from threading import Lock
import wave

from .core import UserError


SAMPLE_RATE = 16000
MAX_SECONDS = 30
MAX_WAV_BYTES = SAMPLE_RATE * MAX_SECONDS * 2 + 4096
DEFAULT_MODEL = Path.home() / ".cache" / "agent-walkie" / "sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25"


def read_wav(data: bytes) -> bytes:
    if len(data) > MAX_WAV_BYTES:
        raise UserError("Audio exceeds the 30-second limit.")
    try:
        with wave.open(BytesIO(data), "rb") as recording:
            if (recording.getnchannels(), recording.getsampwidth(), recording.getframerate()) != (1, 2, SAMPLE_RATE):
                raise UserError("Use 16 kHz, mono, 16-bit PCM WAV audio.")
            count = recording.getnframes()
            if not SAMPLE_RATE // 4 <= count <= SAMPLE_RATE * MAX_SECONDS:
                raise UserError("Audio must be between 0.25 and 30 seconds.")
            pcm = recording.readframes(count)
    except (EOFError, wave.Error) as error:
        raise UserError("The recording is not a readable PCM WAV file.") from error
    if len(pcm) != count * 2:
        raise UserError("The recording is incomplete.")
    if not any(pcm):
        raise UserError("No speech detected in the recording.")
    return pcm


class OfflineASR:
    def __init__(self, model_dir: Path, threads: int = 4):
        self.model_dir = model_dir
        self.threads = threads
        self._model = None
        self._lock = Lock()

    def _load(self):
        import sherpa_onnx

        directory = self.model_dir
        files = [directory / name for name in ("conv_frontend.onnx", "encoder.int8.onnx", "decoder.int8.onnx")]
        if not all(file.is_file() for file in files) or not (directory / "tokenizer/vocab.json").is_file():
            raise UserError("ASR model is missing. Run scripts/fetch_asr.py or pass --model-dir.")
        return sherpa_onnx.OfflineRecognizer.from_qwen3_asr(
            *(str(file) for file in files), str(directory / "tokenizer"),
            sample_rate=SAMPLE_RATE, provider="cpu", num_threads=self.threads,
        )

    def transcribe(self, wav: bytes) -> str:
        import numpy as np

        samples = np.frombuffer(read_wav(wav), dtype="<i2").astype(np.float32) / 32768.0
        if np.max(np.abs(samples)) < 0.0005:
            raise UserError("No speech detected in the recording.")
        with self._lock:
            if self._model is None:
                self._model = self._load()
            stream = self._model.create_stream()
            stream.accept_waveform(SAMPLE_RATE, samples)
            self._model.decode_stream(stream)
            text = stream.result.text.strip()
        if not text:
            raise UserError("No speech was transcribed.")
        return text

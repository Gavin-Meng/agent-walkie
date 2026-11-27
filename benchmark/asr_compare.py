"""Run blocked CPU ASR comparisons on shared public audio."""

import argparse
from collections import defaultdict
from io import BytesIO
import json
from pathlib import Path
import platform
import random
import resource
import subprocess
from time import perf_counter
import wave


ROOT = Path(__file__).resolve().parent
RATE = 16000
THREADS = 4
SEED = 42
SENSE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09"
WHISPER = "sherpa-onnx-whisper-base"
VARIANTS = ("qwen", "sensevoice", "whisper", "qwen-afftdn", "qwen-vad")
FILTER = "afftdn=nr=12:nf=-45:tn=1"


def samples_from_wav(data):
    import numpy as np

    with wave.open(BytesIO(data), "rb") as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("Use 16 kHz mono, 16-bit WAV audio.")
        return np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2").astype("float32") / 32768


def prepare(parquet, output, ffmpeg):
    from pyarrow.parquet import ParquetFile

    source = ParquetFile(parquet)
    labels = source.read(columns=["id", "num_samples", "gender"]).to_pylist()
    rng = random.Random(SEED)
    by_gender = defaultdict(list)
    for index, row in enumerate(labels):
        if 3 * RATE <= row["num_samples"] <= 7 * RATE:
            by_gender[row["gender"]].append(index)
    chosen = {}
    ids = set()
    for gender in sorted(by_gender):
        candidates = by_gender[gender]
        rng.shuffle(candidates)
        for index in candidates:
            if labels[index]["id"] not in ids:
                chosen[index] = labels[index]["id"]
                ids.add(labels[index]["id"])
                if sum(labels[key]["gender"] == gender for key in chosen) == 3:
                    break
    if len(chosen) != 6:
        raise ValueError("Expected six FLEURS recordings picked without sentence duplicates.")
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    offset = 0
    for group in range(source.num_row_groups):
        count = source.metadata.row_group(group).num_rows
        positions = [index for index in sorted(chosen) if offset <= index < offset + count]
        if positions:
            table = source.read_row_group(group, columns=["audio", "raw_transcription"])
            for index in positions:
                record = table.slice(index - offset, 1).to_pylist()[0]
                key = f"fleur-{chosen[index]}"
                subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", "pipe:0",
                                "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", str(output / f"{key}.wav")],
                               input=record["audio"]["bytes"], check=True)
                manifest.append({"id": key, "text": record["raw_transcription"], "row": index,
                                 "gender_label": labels[index]["gender"], "language": "zh"})
        offset += count
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


def mix(clean, noise, snr_db=8):
    import numpy as np

    ratio = np.linalg.norm(clean) / (np.linalg.norm(noise) * 10 ** (snr_db / 20))
    return np.clip(clean + noise * ratio, -1, 32767 / 32768)


def denoise(samples, ffmpeg):
    import numpy as np

    output = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE),
                             "-ac", "1", "-i", "pipe:0", "-filter_threads", "1", "-af", FILTER,
                             "-f", "f32le", "pipe:1"], input=samples.astype("<f4").tobytes(),
                            stdout=subprocess.PIPE, timeout=10, check=True)
    return np.frombuffer(output.stdout, dtype="<f4")


def trim_edges(samples, detector):
    detector.reset()
    window = detector.config.silero_vad.window_size
    for offset in range(0, len(samples), window):
        detector.accept_waveform(samples[offset:offset + window])
    detector.flush()
    start, end = len(samples), 0
    while not detector.empty():
        segment = detector.front
        start = min(start, segment.start)
        end = max(end, segment.start + len(segment.samples))
        detector.pop()
    if not end:
        return samples[:0]
    padding = RATE // 5
    return samples[max(0, start - padding):min(len(samples), end + padding)]


def load_recognizer(args):
    import sherpa_onnx as sherpa
    from walkie.voice import OfflineASR

    detector = None
    if args.variant.startswith("qwen"):
        model = OfflineASR(args.qwen_dir, THREADS)._load()
        if args.variant == "qwen-vad":
            config = sherpa.VadModelConfig()
            config.silero_vad.model = str(args.models / "silero_vad.onnx")
            config.num_threads = 1
            detector = sherpa.VoiceActivityDetector(config, buffer_size_in_seconds=32)
    elif args.variant == "sensevoice":
        folder = args.models / SENSE
        model = sherpa.OfflineRecognizer.from_sense_voice(str(folder / "model.int8.onnx"),
                                                          str(folder / "tokens.txt"), num_threads=THREADS,
                                                          language="auto", use_itn=False)
    else:
        folder = args.models / WHISPER
        model = sherpa.OfflineRecognizer.from_whisper(str(folder / "base-encoder.int8.onnx"),
                                                      str(folder / "base-decoder.int8.onnx"),
                                                      str(folder / "base-tokens.txt"), language="",
                                                      num_threads=THREADS)
    return model, detector


def make_cases(human_dir, office_file):
    import numpy as np
    from optimizer_eval import noisy_wav

    lines = json.loads((ROOT / "fixtures.json").read_text())
    speech = [(x, ROOT / "audio" / f"{x['id']}.wav", "command") for x in lines]
    if human_dir:
        manifest = json.loads((human_dir / "manifest.json").read_text())
        speech.extend((x, human_dir / f"{x['id']}.wav", "human") for x in manifest)
    ambient = samples_from_wav(office_file.read_bytes()) if office_file else None
    cases = []
    for index, (row, path, cohort) in enumerate(speech):
        wav = path.read_bytes()
        clean = samples_from_wav(wav)
        takes = {"clean": clean, "quiet": clean * 0.035, "white": samples_from_wav(noisy_wav(wav, 8, SEED))}
        if ambient is not None:
            if len(ambient) <= len(clean):
                raise ValueError("The background WAV must be longer than each speech clip.")
            offset = (index * 27199) % (len(ambient) - len(clean))
            takes["office"] = mix(clean, ambient[offset:offset + len(clean)])
        cases.extend((row, cohort, condition, samples) for condition, samples in takes.items())
    noise = np.random.default_rng(SEED).normal(0, 0.015, RATE * 3).astype("float32")
    negatives = {"silence": np.zeros(RATE * 3, dtype="float32"), "white-only": noise}
    if ambient is not None:
        negatives["office-only"] = ambient[:RATE * 3]
    cases.extend(({"id": key, "text": "", "intent": "noop"}, "negative", key, samples)
                 for key, samples in negatives.items())
    return cases


def summarize(rows):
    from evaluate import percentiles

    groups = defaultdict(list)
    for row in rows:
        groups[row["condition"]].append(row)
        groups[f"{row['cohort']}/{row['condition']}"].append(row)
    report = {}
    for key, group in groups.items():
        report[key] = {"n": len(group), "cer": [sum(r["han_edits"] for r in group), sum(r["han_units"] for r in group)],
                       "wer": [sum(r["word_edits"] for r in group), sum(r["word_units"] for r in group)],
                       "terms": [sum(sum(r["term_matches"].values()) for r in group),
                                 sum(len(r["term_matches"]) for r in group)],
                       "text_emitted": sum(bool(r["transcript"]) for r in group),
                       "intent": [sum(r["intent_ok"] is True for r in group), sum(r["intent_ok"] is not None for r in group)],
                       "asr_ms": percentiles([r["asr_ms"] for r in group]),
                       "pipeline_ms": percentiles([r["asr_ms"] + r["preprocess_ms"] for r in group])}
    return report


def run(args):
    import numpy as np
    from evaluate import edit_distance, han, words, term_present, percentiles
    from walkie.core import parse_intent

    cases = make_cases(args.human, args.office)
    sample = next(item for item in cases if item[0]["id"] == "a01" and item[2] == "clean")
    if args.smoke:
        cases = [item for item in cases if item[0]["id"] in {"a02", "a08", "office-only"}]
    random.Random(SEED).shuffle(cases)
    load_at = perf_counter()
    model, detector = load_recognizer(args)
    loaded_ms = (perf_counter() - load_at) * 1000

    def trial(case):
        row, cohort, condition, samples = case
        start = perf_counter()
        if detector is not None:
            audio = trim_edges(samples, detector)
        elif args.variant == "qwen-afftdn":
            audio = denoise(samples, args.ffmpeg)
        else:
            audio = samples
        pre_ms = (perf_counter() - start) * 1000
        start = perf_counter()
        text = ""
        decoded = len(audio) >= RATE // 4 and np.max(np.abs(audio)) >= 0.0005
        if decoded:
            stream = model.create_stream()
            stream.accept_waveform(RATE, audio)
            model.decode_stream(stream)
            text = stream.result.text.strip()
        infer_ms = (perf_counter() - start) * 1000
        ref_han, ref_words = han(row["text"]), words(row["text"])
        intent = parse_intent(text).kind
        return {"id": row["id"], "cohort": cohort, "condition": condition, "reference": row["text"],
                "transcript": text, "language": row.get("language"), "intent": intent,
                "intent_ok": intent == row["intent"] if "intent" in row else None,
                "han_edits": edit_distance(ref_han, han(text)) if ref_han else 0, "han_units": len(ref_han),
                "word_edits": edit_distance(ref_words, words(text)) if ref_words else 0, "word_units": len(ref_words),
                "term_matches": {x: term_present(x, text) for x in row.get("terms", [])}, "decoded": bool(decoded),
                "audio_seconds": len(samples) / RATE, "processed_seconds": len(audio) / RATE,
                "asr_ms": infer_ms, "preprocess_ms": pre_ms}

    first = trial(sample)
    processed = []
    for case in cases:
        row = trial(case)
        processed.append(row)
        print(row["id"], row["condition"], round(row["asr_ms"], 1), repr(row["transcript"]), flush=True)
    process_mib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1048576 if platform.system() == "Darwin" else 1024)
    speech = [r for r in processed if r["cohort"] != "negative"]
    result = {"variant": args.variant, "threads": THREADS, "seed": SEED, "smoke": args.smoke,
              "platform": f"{platform.system()} {platform.machine()}", "rss_peak_mib": process_mib,
              "model_load_ms": loaded_ms, "first": first,
              "first_total_ms": loaded_ms + first["asr_ms"] + first["preprocess_ms"],
              "warm_asr_ms": percentiles([r["asr_ms"] for r in speech]),
              "warm_pipeline_ms": percentiles([r["asr_ms"] + r["preprocess_ms"] for r in speech]),
              "summary": summarize(processed), "cases": processed}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


def main():
    from walkie.voice import DEFAULT_MODEL

    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("--fleurs", type=Path, required=True)
    prep.add_argument("--output", type=Path, required=True)
    prep.add_argument("--ffmpeg", default="ffmpeg")
    compare = commands.add_parser("run")
    compare.add_argument("--variant", choices=VARIANTS, required=True)
    compare.add_argument("--qwen-dir", type=Path, default=DEFAULT_MODEL)
    compare.add_argument("--models", type=Path, required=True)
    compare.add_argument("--human", type=Path)
    compare.add_argument("--office", type=Path)
    compare.add_argument("--ffmpeg", default="ffmpeg")
    compare.add_argument("--output", type=Path, required=True)
    compare.add_argument("--smoke", action="store_true")
    args = cli.parse_args()
    if args.command == "prepare":
        prepare(args.fleurs, args.output, args.ffmpeg)
    else:
        run(args)


if __name__ == "__main__":
    main()

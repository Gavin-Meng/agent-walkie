"""Run and score optimizer treatments against frozen transcript cases."""

import argparse
from io import BytesIO
import json
from pathlib import Path
from time import perf_counter, sleep
import wave
from walkie.local_model import completion, local_port


ROOT = Path(__file__).resolve().parent
CORPUS = ROOT / "optimizer_cases.json"
REWRITE = "Rewrite the user's transcript as a clear, polished instruction for a coding agent. Return only the resulting text."


def rows(path: Path = CORPUS):
    content = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in content.splitlines() if line.strip()]
    return json.loads(content)


def scores(dataset, output):
    def p(data, n):
        if not data:
            return None
        value = sorted(data)
        at = (len(value) - 1) * n
        lo = int(at)
        hi = min(lo + 1, len(value) - 1)
        return round(value[lo] + (value[hi] - value[lo]) * (at - lo), 3)

    evaluated = []
    for row in dataset:
        trial = output[row["id"]]
        value = trial["text"]
        changed = value != row["text"]
        correct = changed and value == row["expected"]
        source_error = row.get("category") == "asr_error"
        evaluated.append({
            "id": row["id"], "changed": changed, "correct_edit": correct,
            "language": row.get("language"), "category": row.get("category"),
            "source_error": source_error, "source_error_repaired": source_error and correct,
            "clean_broken": changed and not row["clarify"] and row["text"] == row["expected"],
            "constraint_violation": any(term not in value for term in row["protected"]),
            "has_constraints": bool(row["protected"]), "needs_clarification": row["clarify"],
            "clarified": trial.get("decision") == "CLARIFY",
            "route_correct": trial.get("scenario") == row["scenario"] if "scenario" in trial and "scenario" in row else None,
            "ms": trial["ms"], "tokens": trial.get("tokens"), "calls": trial.get("calls", 0),
            "timeout": trial.get("timeout", False), "error": bool(trial.get("error")),
        })
    val = evaluated
    edited = sum(r["changed"] for r in val)
    correct = sum(r["correct_edit"] for r in val)
    tokens = [r["tokens"] for r in val if r["tokens"] is not None]
    changed_targets = sum(row["expected"] != row["text"] for row in dataset)
    constrained = sum(r["has_constraints"] for r in val)
    breaks = sum(r["constraint_violation"] for r in val)
    return {
        "n": len(val), "correct_accepted": [correct, edited],
        "wrong_edits": [edited - correct, len(val)],
        "wrong_of_accepted": [edited - correct, edited],
        "coverage": [edited, len(val)], "useful_edits": [correct, changed_targets],
        "source_error_repairs": [sum(r["source_error_repaired"] for r in val), sum(r["source_error"] for r in val)],
        "clean_damage": [sum(r["clean_broken"] for r in val),
                         sum(row["expected"] == row["text"] and not row["clarify"] for row in dataset)],
        "constraint_breaks": [breaks, constrained], "constraint_retention": [constrained - breaks, constrained],
        "no_edit": [len(val) - edited, len(val)],
        "clarification": [sum(r["clarified"] and r["needs_clarification"] for r in val),
                          sum(r["needs_clarification"] for r in val)],
        "clarification_false_positive": [sum(r["clarified"] and not r["needs_clarification"] for r in val),
                                         sum(not r["needs_clarification"] for r in val)],
        "routing": [sum(r["route_correct"] is True for r in val),
                    sum(r["route_correct"] is not None for r in val)],
        "ms": {"p50": p([r["ms"] for r in val], 0.5), "p95": p([r["ms"] for r in val], 0.95)},
        "timeouts": [sum(r["timeout"] for r in val), len(val)],
        "model_calls": sum(r["calls"] for r in val), "errors": sum(r["error"] for r in val),
        "tokens_reported": sum(tokens), "rows_with_token_report": len(tokens),
        "cases": val,
    }


def rewrite(url, output, cases):
    port = local_port(url)
    with output.open("w", encoding="utf-8") as file:
        for row in cases:
            start = perf_counter()
            try:
                text, tokens = completion(port, [{"role": "system", "content": REWRITE},
                    {"role": "user", "content": row["text"]}])
                result = {"text": text.strip(), "tokens": tokens}
            except (OSError, ValueError, RuntimeError) as error:
                result = {"text": row["text"], "error": type(error).__name__}
            print(json.dumps({"id": row["id"], **result, "calls": 1,
                              "ms": (perf_counter() - start) * 1000}, ensure_ascii=False),
                  file=file, flush=True)


def score(inputs, name, cases):
    index = {row["id"]: row for row in inputs}
    return {"name": name, "output": inputs,
            "scores": scores([r for r in cases if r["split"] == "test"], index)}


def noisy_wav(data: bytes, snr_db: int, seed: int) -> bytes:
    import numpy as np

    with wave.open(BytesIO(data), "rb") as source:
        params = source.getparams()
        samples = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(float)
    noise = np.random.default_rng(seed).normal(size=len(samples))
    noise *= np.linalg.norm(samples) / (np.linalg.norm(noise) * 10 ** (snr_db / 20))
    samples = np.clip(np.rint(samples + noise), -32768, 32767).astype("<i2")
    result = BytesIO()
    with wave.open(result, "wb") as output:
        output.setparams(params)
        output.writeframes(samples.tobytes())
    return result.getvalue()


def local(output: Path, cases, *, url: str | None = None, asr_dir: Path | None = None, noise_check: bool = False):
    from walkie.core import parse_intent
    from walkie.local_model import proposer_for_url
    from walkie.optimizer import Optimizer
    from walkie.scenarios import route_workflow

    tool = Optimizer(proposer_for_url(url) if url else None)

    def measure(text):
        result = tool.run(text)
        start = perf_counter()
        intent = parse_intent(text)
        workflow = route_workflow(intent.prompt or text, intent.kind not in {"noop", "send_task"})
        route_ms = (perf_counter() - start) * 1000
        return {
            "text": result.text, "decision": result.decision, "calls": result.model_calls,
            "ms": result.total_ms, "tokens": result.tokens, "timeout": result.timed_out,
            "route_ms": route_ms, "gate_ms": result.gate_ms, "model_ms": result.model_ms,
            "validation_ms": result.validation_ms, "scenario": "+".join(workflow.scenarios),
            "rejected": result.rejected, "intent": intent.kind,
        }

    inputs = []
    for case in cases:
        trial = measure(case["text"])
        inputs.append({"id": case["id"], **trial})
        if trial["calls"]:
            # Allow a timed-out connection to unwind before simulating the next utterance.
            sleep(0.35)
    report = score(inputs, "Selective patches" if url else "Deterministic fast path", cases)
    if asr_dir:
        from walkie.voice import OfflineASR

        audio = sorted((ROOT / "audio").glob("*.wav"))
        voice = OfflineASR(asr_dir)
        voice.transcribe(audio[0].read_bytes())

        def audio_case(clip, data):
            start = perf_counter()
            spoken = voice.transcribe(data)
            asr_ms = (perf_counter() - start) * 1000
            result = measure(spoken)
            return {"id": clip.stem, "transcript": spoken, "asr_ms": asr_ms,
                    "pipeline_ms": asr_ms + result["ms"] + result["route_ms"], **result}

        report["audio"] = [audio_case(clip, clip.read_bytes()) for clip in audio]
        if noise_check:
            snr_db, seed = 8, 42
            clean = {row["id"]: row for row in report["audio"]}
            probes = []
            for clip in audio:
                if clip.stem in {"a02", "a08"}:
                    noisy = audio_case(clip, noisy_wav(clip.read_bytes(), snr_db, seed))
                    probes.append({**noisy, "clean_transcript": clean[clip.stem]["transcript"],
                                   "clean_intent": clean[clip.stem]["intent"]})
            report["noise_probe"] = {"snr_db": snr_db, "seed": seed, "samples": probes}
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: item for key, item in report["scores"].items() if key != "cases"}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=CORPUS, help="Frozen reference cases in JSON or JSONL.")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("rewrite")
    run.add_argument("--url", required=True)
    run.add_argument("--output", type=Path, required=True)
    report = sub.add_parser("score")
    report.add_argument("--input", type=Path)
    report.add_argument("--name", required=True)
    report.add_argument("--output", type=Path, required=True)
    pipeline = sub.add_parser("local")
    pipeline.add_argument("--url")
    pipeline.add_argument("--asr-dir", type=Path)
    pipeline.add_argument("--noise-check", action="store_true", help="Also replay two clips with 8 dB white noise.")
    pipeline.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = rows(args.cases)
    if args.command == "rewrite":
        rewrite(args.url, args.output, cases)
    elif args.command == "local":
        if args.noise_check and not args.asr_dir:
            parser.error("--noise-check requires --asr-dir.")
        local(args.output, cases, url=args.url, asr_dir=args.asr_dir, noise_check=args.noise_check)
    else:
        if args.input:
            inputs = [json.loads(line) for line in args.input.read_text().splitlines()]
        else:
            inputs = []
            for row in cases:
                start = perf_counter()
                text = row["text"]
                inputs.append({"id": row["id"], "text": text, "ms": (perf_counter() - start) * 1000})
        result = score(inputs, args.name, cases)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({key: value for key, value in result["scores"].items() if key != "cases"}))


if __name__ == "__main__":
    main()

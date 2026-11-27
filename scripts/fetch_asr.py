"""Download and verify the pinned CPU ASR model from k2-fsa."""

import argparse
from hashlib import file_digest
from pathlib import Path
import shutil
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen


MODEL = "sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25"
SHA256 = "393f8a14e2f5fb96746aaab342997a40641001fbd5bf9592a080a8329178ee96"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{MODEL}.tar.bz2"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "agent-walkie")
    args = parser.parse_args()
    target = args.cache.expanduser() / MODEL
    if target.is_dir():
        print(target)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {MODEL} (838 MiB)", flush=True)
    with TemporaryDirectory(dir=target.parent, prefix=".download-") as temp:
        archive = Path(temp) / "model.tar.bz2"
        with urlopen(URL, timeout=60) as source, archive.open("wb") as destination:
            shutil.copyfileobj(source, destination)
        with archive.open("rb") as file:
            if file_digest(file, "sha256").hexdigest() != SHA256:
                raise SystemExit("ASR archive checksum mismatch.")
        with tarfile.open(archive) as bundle:
            bundle.extractall(temp, filter="data")
        try:
            (Path(temp) / MODEL).rename(target)
        except FileExistsError:
            pass
    print(target)


if __name__ == "__main__":
    main()

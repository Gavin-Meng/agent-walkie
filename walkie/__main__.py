import argparse
from pathlib import Path
import sys
import webbrowser

from .codex import CodexBackend, default_socket
from .core import Controller, UserError
from .local_model import proposer_for_url
from .optimizer import Optimizer
from .skills import CLIENT_PATHS, SKILLS, export_skills
from .voice import DEFAULT_MODEL, MAX_WAV_BYTES, OfflineASR
from .web import make_server


def main() -> int:
    parser = argparse.ArgumentParser(prog="agent-walkie")
    sub = parser.add_subparsers(dest="operation", required=True)
    serve = sub.add_parser("serve", help="Open the loopback-only control surface.")
    serve.add_argument("--project", type=Path, default=Path.cwd(),
                       help="Exact working directory used by Codex sessions.")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--no-browser", action="store_true")
    serve.add_argument("--codex", default="codex", help="Codex CLI executable.")
    serve.add_argument("--optimizer-url", help="Experimental loopback optimizer endpoint. Current rules offer no model patches.")
    serve.add_argument("--optimizer-timeout-ms", type=int, default=1000)
    transports = serve.add_mutually_exclusive_group()
    transports.add_argument("--stdio", action="store_true", help="Start an independent App Server.")
    transports.add_argument("--socket", type=Path, help="Attach to this App Server Unix socket.")
    transcribe = sub.add_parser("transcribe", help="Transcribe a 16 kHz mono PCM WAV locally.")
    transcribe.add_argument("wav", type=Path)
    skills = sub.add_parser("skills", help="Generate paths or install portable Agent Skills into a project.")
    skills.add_argument("--client", choices=CLIENT_PATHS, required=True)
    skills.add_argument("--project", type=Path, default=Path.cwd())
    skills.add_argument("--name", choices=SKILLS, action="append")
    skills.add_argument("--install", action="store_true")
    for mode in (serve, transcribe):
        mode.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
        mode.add_argument("--asr-threads", type=int, default=4, choices=range(1, 9), metavar="1–8")
    args = parser.parse_args()
    if args.operation == "skills":
        try:
            for path in export_skills(args.project, args.client, tuple(args.name or SKILLS), install=args.install):
                print(path)
            return 0
        except (ValueError, OSError) as error:
            print(error, file=sys.stderr)
            return 1
    voice = OfflineASR(args.model_dir.expanduser(), args.asr_threads)
    if args.operation == "transcribe":
        try:
            with args.wav.open("rb") as recording:
                print(voice.transcribe(recording.read(MAX_WAV_BYTES + 1)))
            return 0
        except (UserError, OSError, ImportError) as error:
            print(error, file=sys.stderr)
            return 1
    project = args.project.resolve()
    if not project.is_dir():
        parser.error("--project must be an existing directory.")
    if not 0 <= args.port <= 65535:
        parser.error("--port must be in the range 0–65535.")
    try:
        proposer = proposer_for_url(args.optimizer_url) if args.optimizer_url else None
        optimizer = Optimizer(proposer, args.optimizer_timeout_ms / 1000)
    except ValueError as error:
        parser.error(str(error))
    socket = None if args.stdio else (args.socket or default_socket()).expanduser()
    backend = CodexBackend(
        [args.codex, "app-server", "--listen", "stdio://"], str(project),
        account_only=not args.stdio and args.socket is None, socket=socket,
    )
    try:
        try:
            backend.connect()
        except UserError as error:
            print(error, file=sys.stderr)
        with make_server(Controller(backend), voice.transcribe, args.port, str(project), optimizer) as server:
            url = f"http://127.0.0.1:{server.server_port}/#{server.access_token}"
            print(f"Agent Walkie listening at {url}", flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        backend.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

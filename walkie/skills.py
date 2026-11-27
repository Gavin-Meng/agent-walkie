"""Project-local Agent Skills sourced from the same packaged files."""

from importlib.resources import files
from pathlib import Path


CLIENT_PATHS = {
    "codex": ".agents/skills",
    "claude": ".claude/skills",
    "kimi": ".kimi-code/skills",
    "opencode": ".opencode/skills",
}
SKILLS = ("walkie-ask", "walkie-iterate", "walkie-debug", "walkie-verify")


def skill_body(name: str) -> str:
    if name not in SKILLS:
        raise ValueError("Unknown Walkie skill.")
    skill = files("walkie").joinpath("skills", name, "SKILL.md").read_text(encoding="utf-8")
    _, _, body = skill.split("---", 2)
    return body.split("Adapted from", 1)[0].strip()


def export_skills(project: Path, client: str, names: tuple[str, ...], *, install: bool = False) -> list[Path]:
    project = project.resolve()
    if not project.is_dir():
        raise ValueError("The project must be an existing directory.")
    if client not in CLIENT_PATHS or any(name not in SKILLS for name in names):
        raise ValueError("Unknown client or skill.")
    root = project / CLIENT_PATHS[client]
    bundle = files("walkie").joinpath("skills")
    outputs = []
    to_write = []
    for name in dict.fromkeys(names):
        directory = root / name
        outputs.append(directory / "SKILL.md")
        for asset in bundle.joinpath(name).iterdir():
            path = directory / asset.name
            if not asset.is_file():
                continue
            if not path.resolve().is_relative_to(project) or path.is_symlink():
                raise ValueError(f"Skill destination must stay inside the project: {path}")
            if install:
                data = asset.read_bytes()
                if path.exists():
                    if not path.is_file() or path.read_bytes() != data:
                        raise ValueError(f"Skill destination already contains different content: {path}")
                else:
                    to_write.append((path, data))
    for path, data in to_write:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(data)
    return outputs

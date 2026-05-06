from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def ensure_dirs(paths: dict[str, str]) -> None:
    for key, rel in paths.items():
        _ = key
        p = repo_root() / rel
        p.mkdir(parents=True, exist_ok=True)


def load_yaml_config() -> dict:
    import yaml

    cfg_path = repo_root() / "configs" / "settings.yaml"
    with cfg_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)

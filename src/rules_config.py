"""Configuration loader for biopsy specimen ledger rules."""
import json
from pathlib import Path


def get_config_path() -> Path:
    """Get the path to config.json relative to this module."""
    src_dir = Path(__file__).parent
    project_root = src_dir.parent
    config_path = project_root / "data" / "config.json"
    return config_path


def load_config() -> dict:
    """Load configuration from config.json."""
    config_path = get_config_path()
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    return config


def get_required_pathology_types() -> list:
    """Get the list of surgery types that require pathology submission."""
    config = load_config()
    return config.get("required_pathology_types", [])


def is_required_pathology(surgery_type: str) -> bool:
    """Check if a surgery type requires pathology submission."""
    required_types = get_required_pathology_types()
    return surgery_type in required_types

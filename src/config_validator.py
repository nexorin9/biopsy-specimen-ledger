"""Configuration validator for biopsy specimen ledger."""
import json
from pathlib import Path
from typing import List, Tuple


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass


def get_config_path() -> Path:
    """Get the path to config.json relative to this module."""
    src_dir = Path(__file__).parent
    project_root = src_dir.parent
    config_path = project_root / "data" / "config.json"
    return config_path


def load_config_raw() -> dict:
    """Load raw config JSON from config.json."""
    config_path = get_config_path()
    if not config_path.exists():
        raise ConfigValidationError(f"配置文件不存在: {config_path}")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        raise ConfigValidationError(f"配置文件 JSON 格式错误: {e}")
    return config


def validate_config(config: dict) -> Tuple[bool, List[str]]:
    """
    Validate configuration dictionary.

    Returns:
        Tuple of (is_valid, error_messages)
    """
    errors = []

    # Check if config is a dictionary
    if not isinstance(config, dict):
        errors.append("配置文件根对象必须是 JSON Object（字典），当前类型不合法")
        return False, errors

    # Check required_pathology_types exists
    if "required_pathology_types" not in config:
        errors.append("配置缺少必需字段 'required_pathology_types'")
        return False, errors

    required_types = config["required_pathology_types"]

    # Check required_pathology_types is a list
    if not isinstance(required_types, list):
        errors.append("'required_pathology_types' 必须是数组类型，当前类型不合法")
        return False, errors

    # Check required_pathology_types is not empty
    if len(required_types) == 0:
        errors.append("'required_pathology_types' 不能为空数组，必须至少包含一个术式")

    # Check each item in required_pathology_types is a string
    for i, item in enumerate(required_types):
        if not isinstance(item, str):
            errors.append(f"第 {i+1} 个术式类型必须是字符串，实际类型: {type(item).__name__}")
        elif not item.strip():
            errors.append(f"第 {i+1} 个术式名称不能为空字符串")

    return len(errors) == 0, errors


def validate_config_file(config_path: Path = None) -> bool:
    """
    Validate the configuration file.

    Args:
        config_path: Optional path to config file. If None, uses default path.

    Returns:
        True if configuration is valid.

    Raises:
        ConfigValidationError: If configuration is invalid.
    """
    if config_path is None:
        config_path = get_config_path()

    if not config_path.exists():
        raise ConfigValidationError(f"配置文件不存在: {config_path}")

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        raise ConfigValidationError(f"配置文件 JSON 格式错误: {e}")

    is_valid, errors = validate_config(config)

    if not is_valid:
        error_msg = "配置文件验证失败:\n" + "\n".join(f"  - {err}" for err in errors)
        raise ConfigValidationError(error_msg)

    return True


def get_validated_required_types() -> List[str]:
    """
    Load and validate config, return required_pathology_types if valid.

    Returns:
        List of required surgery types.

    Raises:
        ConfigValidationError: If configuration is invalid or file not found.
    """
    config = load_config_raw()
    is_valid, errors = validate_config(config)

    if not is_valid:
        error_msg = "配置文件验证失败:\n" + "\n".join(f"  - {err}" for err in errors)
        raise ConfigValidationError(error_msg)

    return config["required_pathology_types"]
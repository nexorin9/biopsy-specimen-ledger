"""
日志配置模块
配置 Python logging，支持 DEBUG/INFO 级别，控制台和文件双输出
"""

import logging
import sys
from pathlib import Path


# 默认日志级别
DEFAULT_LEVEL = logging.INFO

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 日志目录
LOG_DIR = Path(__file__).parent.parent / "logs"

# 已初始化的 logger 记录
_initialized_loggers = set()


def setup_logger(
    name: str = "biopsy_specimen_ledger",
    level: int = DEFAULT_LEVEL,
    log_file: str | None = None,
    console_output: bool = True,
) -> logging.Logger:
    """
    配置并返回 logger 实例

    Args:
        name: logger 名称
        level: 日志级别 (logging.DEBUG 或 logging.INFO)
        log_file: 日志文件路径，若为 None 则不输出到文件
        console_output: 是否输出到控制台

    Returns:
        配置好的 logger 实例
    """
    logger = logging.getLogger(name)

    # 避免重复添加 handler
    if name in _initialized_loggers and logger.handlers:
        return logger

    logger.setLevel(level)
    logger.handlers.clear()

    formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)

    # 控制台输出
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # 文件输出
    if log_file:
        log_path = Path(log_file)
    elif LOG_DIR.exists() or _create_log_dir():
        log_path = LOG_DIR / "biopsy_specimen_ledger.log"
    else:
        log_path = None

    if log_path:
        try:
            file_handler = logging.FileHandler(log_path, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except (OSError, PermissionError):
            # 文件写入失败时仅使用控制台输出
            pass

    _initialized_loggers.add(name)
    return logger


def _create_log_dir() -> bool:
    """创建日志目录"""
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        return True
    except OSError:
        return False


def get_logger(name: str = "biopsy_specimen_ledger") -> logging.Logger:
    """
    获取已配置的 logger 实例

    Args:
        name: logger 名称

    Returns:
        logger 实例
    """
    return logging.getLogger(name)


def set_level(level: int) -> None:
    """
    设置所有已初始化 logger 的级别

    Args:
        level: 日志级别 (logging.DEBUG 或 logging.INFO)
    """
    for logger_name in _initialized_loggers:
        logger = logging.getLogger(logger_name)
        logger.setLevel(level)
        for handler in logger.handlers:
            handler.setLevel(level)


# 便捷函数
def debug(message: str) -> None:
    """输出 DEBUG 日志"""
    get_logger().debug(message)


def info(message: str) -> None:
    """输出 INFO 日志"""
    get_logger().info(message)


def warning(message: str) -> None:
    """输出 WARNING 日志"""
    get_logger().warning(message)


def error(message: str) -> None:
    """输出 ERROR 日志"""
    get_logger().error(message)


if __name__ == "__main__":
    # 测试日志配置
    logger = setup_logger(level=logging.DEBUG)
    logger.debug("DEBUG 级别日志测试")
    logger.info("INFO 级别日志测试")
    logger.warning("WARNING 级别日志测试")
    logger.error("ERROR 级别日志测试")

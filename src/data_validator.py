"""输入数据验证模块。

验证手术记录CSV和病理送检记录CSV的必要字段存在、格式正确、
日期格式合法、患者ID非空等，无效时给出清晰错误提示。
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
import pandas as pd


SURGERY_REQUIRED_COLS = ["patient_id", "surgery_date", "surgery_type", "doctor", "surgery_id"]
PATHOLOGY_REQUIRED_COLS = ["patient_id", "surgery_date", "surgery_type", "doctor", "pathology_id"]
DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d")


@dataclass
class ValidationError:
    """验证错误详情。"""

    file_path: str
    row: Optional[int]
    field: str
    message: str

    def __str__(self) -> str:
        if self.row is not None:
            return f"{self.file_path}:{self.row} 行 [{self.field}] {self.message}"
        return f"{self.file_path} [{self.field}] {self.message}"


class DataValidationError(Exception):
    """数据验证失败异常。"""

    def __init__(self, errors: list[ValidationError]):
        self.errors = errors
        lines = ["数据验证失败："]
        for e in errors:
            lines.append(f"  - {e}")
        super().__init__("\n".join(lines))


def _parse_date(value: str) -> Optional[datetime]:
    """尝试解析日期值，支持多种格式。"""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(str(value).strip(), fmt)
        except ValueError:
            continue
    return None


def validate_surgery_csv(path: str) -> list[ValidationError]:
    """验证手术记录 CSV 文件。

    Args:
        path: CSV 文件路径

    Returns:
        错误列表（空列表表示验证通过）
    """
    errors: list[ValidationError] = []
    file_path = str(path)

    # 文件存在性由调用方保证
    try:
        df = pd.read_csv(path)
    except Exception as e:
        errors.append(ValidationError(file_path, None, "文件", f"无法读取文件: {e}"))
        return errors

    # 检查必要字段
    missing = [col for col in SURGERY_REQUIRED_COLS if col not in df.columns]
    if missing:
        for col in missing:
            errors.append(
                ValidationError(file_path, None, col, f"缺少必要字段: {col}")
            )
        return errors

    # 逐行验证
    for idx, row in df.iterrows():
        row_num = idx + 2  # CSV 表头在第1行，数据从第2行开始

        # patient_id 非空
        if pd.isna(row["patient_id"]) or str(row["patient_id"]).strip() == "":
            errors.append(
                ValidationError(file_path, row_num, "patient_id", "患者ID不能为空")
            )

        # surgery_id 非空
        if pd.isna(row["surgery_id"]) or str(row["surgery_id"]).strip() == "":
            errors.append(
                ValidationError(file_path, row_num, "surgery_id", "手术ID不能为空")
            )

        # surgery_date 格式合法
        date_val = row.get("surgery_date")
        if pd.notna(date_val) and str(date_val).strip() != "":
            if _parse_date(str(date_val)) is None:
                errors.append(
                    ValidationError(
                        file_path,
                        row_num,
                        "surgery_date",
                        f"日期格式非法: {date_val}，支持 YYYY-MM-DD、YYYY/MM/DD、YYYYMMDD",
                    )
                )

    return errors


def validate_pathology_csv(path: str) -> list[ValidationError]:
    """验证病理送检记录 CSV 文件。

    Args:
        path: CSV 文件路径

    Returns:
        错误列表（空列表表示验证通过）
    """
    errors: list[ValidationError] = []
    file_path = str(path)

    try:
        df = pd.read_csv(path)
    except Exception as e:
        errors.append(ValidationError(file_path, None, "文件", f"无法读取文件: {e}"))
        return errors

    # 检查必要字段
    missing = [col for col in PATHOLOGY_REQUIRED_COLS if col not in df.columns]
    if missing:
        for col in missing:
            errors.append(
                ValidationError(file_path, None, col, f"缺少必要字段: {col}")
            )
        return errors

    # 逐行验证
    for idx, row in df.iterrows():
        row_num = idx + 2

        # patient_id 非空
        if pd.isna(row["patient_id"]) or str(row["patient_id"]).strip() == "":
            errors.append(
                ValidationError(file_path, row_num, "patient_id", "患者ID不能为空")
            )

        # pathology_id 非空
        if pd.isna(row["pathology_id"]) or str(row["pathology_id"]).strip() == "":
            errors.append(
                ValidationError(file_path, row_num, "pathology_id", "病理记录ID不能为空")
            )

        # surgery_date 格式合法
        date_val = row.get("surgery_date")
        if pd.notna(date_val) and str(date_val).strip() != "":
            if _parse_date(str(date_val)) is None:
                errors.append(
                    ValidationError(
                        file_path,
                        row_num,
                        "surgery_date",
                        f"日期格式非法: {date_val}，支持 YYYY-MM-DD、YYYY/MM/DD、YYYYMMDD",
                    )
                )

    return errors


def validate_surgery_record(data: dict) -> list[ValidationError]:
    """验证单条手术记录字典。

    Args:
        data: 手术记录字典

    Returns:
        错误列表
    """
    errors: list[ValidationError] = []

    # 必要字段
    for col in SURGERY_REQUIRED_COLS:
        if col not in data:
            errors.append(ValidationError("<dict>", None, col, f"缺少必要字段: {col}"))

    # patient_id 非空
    if "patient_id" in data and (pd.isna(data["patient_id"]) or str(data["patient_id"]).strip() == ""):
        errors.append(ValidationError("<dict>", None, "patient_id", "患者ID不能为空"))

    # surgery_id 非空
    if "surgery_id" in data and (pd.isna(data["surgery_id"]) or str(data["surgery_id"]).strip() == ""):
        errors.append(ValidationError("<dict>", None, "surgery_id", "手术ID不能为空"))

    # 日期格式
    if "surgery_date" in data and pd.notna(data["surgery_date"]):
        if _parse_date(str(data["surgery_date"])) is None:
            errors.append(
                ValidationError(
                    "<dict>",
                    None,
                    "surgery_date",
                    f"日期格式非法: {data['surgery_date']}",
                )
            )

    return errors



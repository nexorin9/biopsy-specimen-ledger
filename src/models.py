"""Data models for surgery and pathology records."""

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class SurgeryRecord:
    """手术记录数据模型。

    Attributes:
        patient_id: 患者ID
        surgery_date: 手术日期
        surgery_type: 术式名称
        doctor: 主刀医生
        surgery_id: 手术记录ID
    """

    patient_id: str
    surgery_date: date
    surgery_type: str
    doctor: str
    surgery_id: str

    def __post_init__(self) -> None:
        if not self.patient_id:
            raise ValueError("patient_id cannot be empty")
        if not self.surgery_id:
            raise ValueError("surgery_id cannot be empty")

    @classmethod
    def from_dict(cls, data: dict) -> "SurgeryRecord":
        """从字典创建 SurgeryRecord 实例。

        Args:
            data: 包含手术记录字段的字典

        Returns:
            SurgeryRecord 实例
        """
        return cls(
            patient_id=str(data["patient_id"]),
            surgery_date=cls._parse_date(data["surgery_date"]),
            surgery_type=str(data["surgery_type"]),
            doctor=str(data["doctor"]),
            surgery_id=str(data["surgery_id"]),
        )

    @staticmethod
    def _parse_date(value) -> date:
        """解析日期值，支持字符串和 date 对象。"""
        if isinstance(value, date):
            return value
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
            try:
                from datetime import datetime

                return datetime.strptime(str(value), fmt).date()
            except ValueError:
                continue
        raise ValueError(f"Cannot parse date: {value}")


@dataclass
class PathologyRecord:
    """病理送检记录数据模型。

    Attributes:
        patient_id: 患者ID
        surgery_date: 手术日期（与手术记录对应）
        surgery_type: 术式名称
        doctor: 主刀医生
        pathology_id: 病理记录ID
        specimen_type: 标本类型
    """

    patient_id: str
    surgery_date: date
    surgery_type: str
    doctor: str
    pathology_id: str
    specimen_type: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.patient_id:
            raise ValueError("patient_id cannot be empty")
        if not self.pathology_id:
            raise ValueError("pathology_id cannot be empty")

    @classmethod
    def from_dict(cls, data: dict) -> "PathologyRecord":
        """从字典创建 PathologyRecord 实例。

        Args:
            data: 包含病理送检记录字段的字典

        Returns:
            PathologyRecord 实例
        """
        return cls(
            patient_id=str(data["patient_id"]),
            surgery_date=cls._parse_date(data["surgery_date"]),
            surgery_type=str(data["surgery_type"]),
            doctor=str(data["doctor"]),
            pathology_id=str(data["pathology_id"]),
            specimen_type=str(data["specimen_type"]) if data.get("specimen_type") else None,
        )

    @staticmethod
    def _parse_date(value) -> date:
        """解析日期值，支持字符串和 date 对象。"""
        if isinstance(value, date):
            return value
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
            try:
                from datetime import datetime

                return datetime.strptime(str(value), fmt).date()
            except ValueError:
                continue
        raise ValueError(f"Cannot parse date: {value}")

"""Ledger 报表生成模块：生成结构化的漏报 Ledger DataFrame。"""

import pandas as pd
from typing import List, Dict

from . import rules_config

# 从配置加载风险等级分类
_risk_map: Dict[str, str] = {}
_risk_high: List[str] = []
_risk_medium: List[str] = []
_risk_low: List[str] = []


def _load_risk_classification() -> None:
    """从配置加载风险等级分类。"""
    global _risk_map, _risk_high, _risk_medium, _risk_low
    try:
        config = rules_config.load_config()
        risk_class = config.get("risk_classification", {})
        _risk_high = risk_class.get("高风险", [])
        _risk_medium = risk_class.get("中风险", [])
        _risk_low = risk_class.get("低风险", [])
        # 构建术式->风险等级的映射
        _risk_map = {}
        for t in _risk_high:
            _risk_map[t] = "高风险"
        for t in _risk_medium:
            _risk_map[t] = "中风险"
        for t in _risk_low:
            _risk_map[t] = "低风险"
    except Exception:
        # 配置加载失败时使用空映射
        _risk_map = {}
        _risk_high = []
        _risk_medium = []
        _risk_low = []


# 初始化时加载风险分类
_load_risk_classification()


def get_risk_level(surgery_type: str) -> str:
    """根据术式获取风险等级。

    Args:
        surgery_type: 术式名称

    Returns:
        风险等级: "高风险" / "中风险" / "低风险"
    """
    # 重新加载配置（支持动态更新）
    _load_risk_classification()
    level = _risk_map.get(surgery_type)
    if level:
        return level
    # 不在已知分类中的术式，默认为中风险
    return "中风险"


def get_missing_reason(surgery_type: str) -> str:
    """获取缺失原因说明。

    Args:
        surgery_type: 术式名称

    Returns:
        缺失原因描述
    """
    # 重新加载配置
    _load_risk_classification()
    if surgery_type in _risk_high:
        return "须行病理检查确认肿瘤性质及淋巴结状态，漏报可致无法进行准确分期及后续治疗"
    elif surgery_type in _risk_medium:
        return "须行病理检查确认病变性质，漏报可致医疗质量安全隐患"
    elif surgery_type in _risk_low:
        return "须行病理检查明确诊断性质"
    else:
        return "须行病理检查"


def generate_ledger(missing_df: pd.DataFrame) -> pd.DataFrame:
    """生成结构化的 Ledger DataFrame。

    将漏报手术记录转换为包含患者ID、手术日期、术式、主刀医生、
    缺失原因、风险等级的结构化台账格式。

    Args:
        missing_df: 漏报手术记录的 DataFrame，应包含字段：
            - patient_id: 患者ID
            - surgery_date: 手术日期
            - surgery_type: 术式名称
            - doctor: 主刀医生
            - surgery_id: 手术记录ID

    Returns:
        Ledger 格式的 DataFrame，包含以下列：
        - 患者ID: patient_id
        - 手术日期: surgery_date（格式化为字符串）
        - 术式: surgery_type
        - 主刀医生: doctor
        - 缺失原因: missing_reason
        - 风险等级: risk_level
        - 手术ID: surgery_id（原始ID，便于追溯）
    """
    if missing_df.empty:
        return pd.DataFrame(
            columns=[
                "患者ID",
                "手术日期",
                "术式",
                "主刀医生",
                "缺失原因",
                "风险等级",
                "手术ID",
            ]
        )

    ledger = pd.DataFrame()
    ledger["患者ID"] = missing_df["patient_id"]
    ledger["手术日期"] = missing_df["surgery_date"].dt.strftime("%Y-%m-%d")
    ledger["术式"] = missing_df["surgery_type"]
    ledger["主刀医生"] = missing_df["doctor"]
    ledger["手术ID"] = missing_df["surgery_id"]

    # 添加缺失原因和风险等级
    ledger["缺失原因"] = ledger["术式"].apply(get_missing_reason)
    ledger["风险等级"] = ledger["术式"].apply(get_risk_level)

    # 按风险等级和手术日期排序（高风险在前，同风险按日期倒序）
    risk_order = {"高风险": 0, "中风险": 1, "低风险": 2}
    ledger["_risk_order"] = ledger["风险等级"].map(risk_order)
    ledger = ledger.sort_values(
        ["_risk_order", "手术日期"], ascending=[True, False]
    ).drop(columns=["_risk_order"])
    ledger = ledger.reset_index(drop=True)

    return ledger

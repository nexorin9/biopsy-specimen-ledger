"""统计分析模块：按术式、月度、医生等维度统计漏报情况。"""

import pandas as pd
from typing import List


def surgery_type_stats(
    surgery_df: pd.DataFrame,
    pathology_df: pd.DataFrame,
    missing_df: pd.DataFrame,
    required_surgery_types: List[str],
) -> pd.DataFrame:
    """按术式统计漏报率。

    统计每个必须送检术式的：总手术数、已送检数、漏报数、漏报率。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame
        missing_df: 漏报手术记录 DataFrame
        required_surgery_types: 必须送检的术式清单

    Returns:
        DataFrame，列为：术式、总手术数、已送检数、漏报数、漏报率
    """
    if surgery_df.empty:
        return pd.DataFrame(
            columns=["术式", "总手术数", "已送检数", "漏报数", "漏报率"]
        )

    # 筛选必须送检的术式
    required_mask = surgery_df["surgery_type"].isin(required_surgery_types)
    required_df = surgery_df[required_mask].copy()

    if required_df.empty:
        return pd.DataFrame(
            columns=["术式", "总手术数", "已送检数", "漏报数", "漏报率"]
        )

    # 创建匹配 key
    def make_key(df):
        return df["patient_id"].astype(str) + "_" + df["surgery_date"].dt.strftime("%Y-%m-%d")

    pathology_keys = set(make_key(pathology_df))

    # 统计每个术式
    results = []
    for surgery_type in required_surgery_types:
        type_df = required_df[required_df["surgery_type"] == surgery_type]
        if type_df.empty:
            continue

        total = len(type_df)
        type_keys = set(make_key(type_df))
        matched = len(type_keys & pathology_keys)
        missing = total - matched

        rate = (missing / total * 100) if total > 0 else 0.0

        results.append({
            "术式": surgery_type,
            "总手术数": total,
            "已送检数": matched,
            "漏报数": missing,
            "漏报率": round(rate, 2),
        })

    result_df = pd.DataFrame(results)
    if not result_df.empty:
        result_df = result_df.sort_values("漏报率", ascending=False).reset_index(drop=True)

    return result_df


def monthly_trend_stats(
    surgery_df: pd.DataFrame,
    pathology_df: pd.DataFrame,
    missing_df: pd.DataFrame,
    required_surgery_types: List[str],
) -> pd.DataFrame:
    """按月份统计漏报趋势。

    统计每个月度的：总手术数、必须送检数、漏报数、漏报率。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame
        missing_df: 漏报手术记录 DataFrame
        required_surgery_types: 必须送检的术式清单

    Returns:
        DataFrame，列为：月份、总手术数、必须送检数、漏报数、漏报率
    """
    if surgery_df.empty:
        return pd.DataFrame(
            columns=["月份", "总手术数", "必须送检数", "漏报数", "漏报率"]
        )

    # 添加月份列
    surgery_with_month = surgery_df.copy()
    surgery_with_month["月份"] = surgery_with_month["surgery_date"].dt.to_period("M")

    # 筛选必须送检的术式
    required_mask = surgery_with_month["surgery_type"].isin(required_surgery_types)
    required_df = surgery_with_month[required_mask].copy()

    # 创建匹配 key
    def make_key(df):
        return df["patient_id"].astype(str) + "_" + df["surgery_date"].dt.strftime("%Y-%m-%d")

    pathology_keys = set(make_key(pathology_df))

    # 按月份统计
    results = []
    all_months = sorted(surgery_with_month["月份"].unique())

    for month in all_months:
        month_total = len(surgery_with_month[surgery_with_month["月份"] == month])
        month_required = len(required_df[required_df["月份"] == month])

        if month_required == 0:
            continue

        month_required_df = required_df[required_df["月份"] == month]
        month_keys = set(make_key(month_required_df))
        matched = len(month_keys & pathology_keys)
        missing = month_required - matched
        rate = (missing / month_required * 100) if month_required > 0 else 0.0

        results.append({
            "月份": str(month),
            "总手术数": month_total,
            "必须送检数": month_required,
            "漏报数": missing,
            "漏报率": round(rate, 2),
        })

    result_df = pd.DataFrame(results)
    if not result_df.empty:
        result_df = result_df.sort_values("月份").reset_index(drop=True)

    return result_df


def doctor_stats(
    surgery_df: pd.DataFrame,
    pathology_df: pd.DataFrame,
    missing_df: pd.DataFrame,
    required_surgery_types: List[str],
) -> pd.DataFrame:
    """按主刀医生统计漏报分布。

    统计每位主刀医生的：总手术数、必须送检数、漏报数、漏报率。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame
        missing_df: 漏报手术记录 DataFrame
        required_surgery_types: 必须送检的术式清单

    Returns:
        DataFrame，列为：主刀医生、总手术数、必须送检数、漏报数、漏报率
    """
    if surgery_df.empty:
        return pd.DataFrame(
            columns=["主刀医生", "总手术数", "必须送检数", "漏报数", "漏报率"]
        )

    # 筛选必须送检的术式
    required_mask = surgery_df["surgery_type"].isin(required_surgery_types)
    required_df = surgery_df[required_mask].copy()

    # 创建匹配 key
    def make_key(df):
        return df["patient_id"].astype(str) + "_" + df["surgery_date"].dt.strftime("%Y-%m-%d")

    pathology_keys = set(make_key(pathology_df))

    # 按医生统计
    results = []
    all_doctors = sorted(surgery_df["doctor"].unique())

    for doctor in all_doctors:
        doctor_total = len(surgery_df[surgery_df["doctor"] == doctor])
        doctor_required = len(required_df[required_df["doctor"] == doctor])

        if doctor_required == 0:
            continue

        doctor_required_df = required_df[required_df["doctor"] == doctor]
        doctor_keys = set(make_key(doctor_required_df))
        matched = len(doctor_keys & pathology_keys)
        missing = doctor_required - matched
        rate = (missing / doctor_required * 100) if doctor_required > 0 else 0.0

        results.append({
            "主刀医生": doctor,
            "总手术数": doctor_total,
            "必须送检数": doctor_required,
            "漏报数": missing,
            "漏报率": round(rate, 2),
        })

    result_df = pd.DataFrame(results)
    if not result_df.empty:
        result_df = result_df.sort_values("漏报率", ascending=False).reset_index(drop=True)

    return result_df

"""关联检测引擎：关联手术记录与病理送检记录，检测漏报。"""

import pandas as pd
from typing import List, Tuple


def match_surgery_with_pathology(
    surgery_df: pd.DataFrame, pathology_df: pd.DataFrame
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """将手术记录与病理送检记录进行关联。

    以 patient_id + surgery_date（日期）为主键进行匹配。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame

    Returns:
        元组 (matched_df, unmatched_surgery_df):
        - matched_df: 有关联病理记录的成功匹配手术记录
        - unmatched_surgery_df: 无法关联病理的手术记录
    """
    if surgery_df.empty:
        return pd.DataFrame(), pd.DataFrame()
    if pathology_df.empty:
        return pd.DataFrame(), surgery_df.copy()

    # 标准化日期为字符串（去掉时间部分），用于匹配
    surgery_key = (
        surgery_df["patient_id"].astype(str) + "_" +
        surgery_df["surgery_date"].dt.strftime("%Y-%m-%d")
    )
    pathology_key = (
        pathology_df["patient_id"].astype(str) + "_" +
        pathology_df["surgery_date"].dt.strftime("%Y-%m-%d")
    )

    # 创建病理记录的 key 集合
    pathology_keys = set(pathology_key)

    # 判断每条手术记录是否有关联病理
    matched_mask = surgery_key.isin(pathology_keys)

    matched_df = surgery_df[matched_mask].copy()
    unmatched_df = surgery_df[~matched_mask].copy()

    return matched_df, unmatched_df


def find_missing_pathology(
    surgery_df: pd.DataFrame,
    pathology_df: pd.DataFrame,
    required_surgery_types: List[str],
) -> pd.DataFrame:
    """找出必须送检但漏报病理的手术记录。

    仅关注 required_surgery_types 列表中的术式，
    在这些术式中，查找没有关联到病理送检记录的手术。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame
        required_surgery_types: 必须送检的术式清单

    Returns:
        漏报病理的手术记录 DataFrame（仅包含必须送检的术式）
    """
    if surgery_df.empty:
        return pd.DataFrame()
    if not required_surgery_types:
        return pd.DataFrame()

    # 筛选出必须送检的手术记录
    required_mask = surgery_df["surgery_type"].isin(required_surgery_types)
    required_surgeries = surgery_df[required_mask].copy()

    if required_surgeries.empty:
        return pd.DataFrame()

    # 获取无法关联病理的手术记录
    _, unmatched = match_surgery_with_pathology(required_surgeries, pathology_df)

    return unmatched

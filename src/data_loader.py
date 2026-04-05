"""数据加载模块：从 CSV 文件加载手术记录和病理送检记录。"""

import pandas as pd
from pathlib import Path
from typing import Union


def load_surgery_records(path: Union[str, Path]) -> pd.DataFrame:
    """加载手术记录 CSV 文件。

    Args:
        path: CSV 文件路径

    Returns:
        包含手术记录的 DataFrame，列为 patient_id, surgery_date, surgery_type, doctor, surgery_id
    """
    df = pd.read_csv(path)

    # 确保日期列为 datetime 类型
    if "surgery_date" in df.columns:
        df["surgery_date"] = pd.to_datetime(df["surgery_date"], errors="coerce")

    return df


def load_pathology_records(path: Union[str, Path]) -> pd.DataFrame:
    """加载病理送检记录 CSV 文件。

    Args:
        path: CSV 文件路径

    Returns:
        包含病理送检记录的 DataFrame，列为 patient_id, surgery_date, surgery_type, doctor, pathology_id, specimen_type
    """
    df = pd.read_csv(path)

    # 确保日期列为 datetime 类型
    if "surgery_date" in df.columns:
        df["surgery_date"] = pd.to_datetime(df["surgery_date"], errors="coerce")

    return df

"""报告生成模块：生成文字统计摘要报告。"""

import pandas as pd

from . import statistics
from . import rules_config


def generate_summary_text(
    surgery_df: pd.DataFrame,
    pathology_df: pd.DataFrame,
    missing_df: pd.DataFrame,
) -> str:
    """生成统计摘要文本报告。

    包含漏报率、趋势分析、高风险术式清单等综合信息。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame
        missing_df: 漏报手术记录 DataFrame

    Returns:
        格式化的中文统计摘要文本
    """
    if surgery_df.empty:
        return "无手术记录数据"

    required_types = rules_config.get_required_pathology_types()

    # 计算基础统计
    total_surgeries = len(surgery_df)
    required_count = len(surgery_df[surgery_df["surgery_type"].isin(required_types)])
    covered_count = len(pathology_df)
    missing_count = len(missing_df)
    missing_rate = (missing_count / required_count * 100) if required_count > 0 else 0.0

    # 高风险术式清单
    config = rules_config.load_config()
    risk_class = config.get("risk_classification", {})
    high_risk_types = risk_class.get("高风险", [])

    # 各术式漏报率
    type_stats = statistics.surgery_type_stats(
        surgery_df, pathology_df, missing_df, required_types
    )

    # 月度趋势
    monthly_stats = statistics.monthly_trend_stats(
        surgery_df, pathology_df, missing_df, required_types
    )

    # 医生统计
    doctor_stats_df = statistics.doctor_stats(
        surgery_df, pathology_df, missing_df, required_types
    )

    lines = []
    lines.append("=" * 60)
    lines.append("术式-病理送检一致性检测报告")
    lines.append("=" * 60)

    # 基础统计
    lines.append("\n【基础统计】")
    lines.append(f"  总手术记录数: {total_surgeries}")
    lines.append(f"  必须送检手术数: {required_count}")
    lines.append(f"  已送检数: {covered_count}")
    lines.append(f"  漏报数: {missing_count}")
    lines.append(f"  漏报率: {missing_rate:.2f}%")

    # 风险等级分布
    if not missing_df.empty:
        # 获取高风险术式列表
        high_risk_missing = []
        medium_risk_missing = []
        low_risk_missing = []

        for _, row in missing_df.iterrows():
            surgery_type = row["surgery_type"]
            if surgery_type in high_risk_types:
                high_risk_missing.append(surgery_type)
            elif surgery_type in risk_class.get("中风险", []):
                medium_risk_missing.append(surgery_type)
            else:
                low_risk_missing.append(surgery_type)

        lines.append("\n【漏报风险分布】")
        lines.append(f"  高风险: {len(high_risk_missing)} 例")
        if high_risk_missing:
            lines.append(f"    术式: {', '.join(set(high_risk_missing))}")
        lines.append(f"  中风险: {len(medium_risk_missing)} 例")
        if medium_risk_missing:
            lines.append(f"    术式: {', '.join(set(medium_risk_missing))}")
        lines.append(f"  低风险: {len(low_risk_missing)} 例")
        if low_risk_missing:
            lines.append(f"    术式: {', '.join(set(low_risk_missing))}")

    # 高风险术式清单
    if high_risk_types:
        lines.append("\n【高风险术式清单（须送病理）】")
        for st in high_risk_types:
            lines.append(f"  - {st}")

    # 术式漏报率详情
    if not type_stats.empty:
        lines.append("\n【各术式漏报率】")
        lines.append(f"  {'术式':<20} {'总手术':>6} {'已送检':>6} {'漏报':>6} {'漏报率':>8}")
        lines.append(f"  {'-'*20} {'-'*6} {'-'*6} {'-'*6} {'-'*8}")
        for _, row in type_stats.iterrows():
            lines.append(
                f"  {row['术式']:<20} {row['总手术数']:>6} "
                f"{row['已送检数']:>6} {row['漏报数']:>6} {row['漏报率']:>7.2f}%"
            )

    # 月度趋势
    if not monthly_stats.empty:
        lines.append("\n【月度漏报趋势】")
        lines.append(f"  {'月份':<10} {'总手术':>6} {'必须送检':>8} {'漏报':>6} {'漏报率':>8}")
        lines.append(f"  {'-'*10} {'-'*6} {'-'*8} {'-'*6} {'-'*8}")
        for _, row in monthly_stats.iterrows():
            lines.append(
                f"  {row['月份']:<10} {row['总手术数']:>6} "
                f"{row['必须送检数']:>8} {row['漏报数']:>6} {row['漏报率']:>7.2f}%"
            )

    # 医生漏报分布
    if not doctor_stats_df.empty:
        # 只显示有漏报的医生
        doctors_with_missing = doctor_stats_df[doctor_stats_df["漏报数"] > 0]
        if not doctors_with_missing.empty:
            lines.append("\n【医生漏报分布（有漏报）】")
            lines.append(f"  {'主刀医生':<10} {'总手术':>6} {'必须送检':>8} {'漏报':>6} {'漏报率':>8}")
            lines.append(f"  {'-'*10} {'-'*6} {'-'*8} {'-'*6} {'-'*8}")
            for _, row in doctors_with_missing.iterrows():
                lines.append(
                    f"  {row['主刀医生']:<10} {row['总手术数']:>6} "
                    f"{row['必须送检数']:>8} {row['漏报数']:>6} {row['漏报率']:>7.2f}%"
                )

    # 整改建议
    lines.append("\n【整改建议】")
    if missing_count > 0:
        if high_risk_missing:
            lines.append("  1. 高风险术式漏报须立即核查，优先处理！")
        if medium_risk_missing:
            lines.append("  2. 中风险术式漏报须在一周内完成整改。")
        lines.append("  3. 请核实漏报原因：标本丢失、送检延误、记录错误等。")
        lines.append("  4. 建议医务科联合病理科进行专项整改。")
    else:
        lines.append("  本周期无漏报情况继续保持。")

    lines.append("\n" + "=" * 60)

    return "\n".join(lines)


def generate_short_summary(
    surgery_df: pd.DataFrame,
    pathology_df: pd.DataFrame,
    missing_df: pd.DataFrame,
) -> str:
    """生成简短摘要文本（用于 Web 显示）。

    Args:
        surgery_df: 手术记录 DataFrame
        pathology_df: 病理送检记录 DataFrame
        missing_df: 漏报手术记录 DataFrame

    Returns:
        简短格式的统计摘要
    """
    if surgery_df.empty:
        return "无数据"

    required_types = rules_config.get_required_pathology_types()
    total_surgeries = len(surgery_df)
    required_count = len(surgery_df[surgery_df["surgery_type"].isin(required_types)])
    missing_count = len(missing_df)
    missing_rate = (missing_count / required_count * 100) if required_count > 0 else 0.0

    return (
        f"总手术: {total_surgeries} | "
        f"必须送检: {required_count} | "
        f"漏报: {missing_count} ({missing_rate:.1f}%)"
    )

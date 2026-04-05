"""CLI 入口：命令行工具，支持检测漏报和统计汇总。"""
import click
import sys
import logging
from pathlib import Path
import pandas as pd

# 添加 src 目录到路径，以便导入模块
sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader import load_surgery_records, load_pathology_records
from src.rules_config import get_required_pathology_types
from src.matcher import find_missing_pathology
from src.ledger_generator import generate_ledger
from src.statistics import surgery_type_stats, monthly_trend_stats, doctor_stats
from src.logger import setup_logger
from src.data_validator import validate_surgery_csv, validate_pathology_csv, DataValidationError
from src.report_generator import generate_summary_text


@click.group()
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    default=False,
    help="开启详细日志（DEBUG 级别）",
)
@click.version_option(version="1.0.0")
def cli(verbose):
    """术式-病理送检一致性Ledger CLI工具。

    关联手术室手术记录与病理科标本送检记录，检测活检漏报。
    """
    # 配置日志级别
    if verbose:
        log_level = logging.DEBUG
    else:
        log_level = logging.WARNING

    # 初始化日志
    setup_logger(level=log_level)
    logger = logging.getLogger("biopsy_specimen_ledger")
    logger.debug("CLI 启动，日志级别: DEBUG" if verbose else "CLI 启动，日志级别: INFO")


@cli.command()
@click.option(
    "--surgery",
    "-s",
    type=click.Path(exists=True),
    required=True,
    help="手术记录 CSV 文件路径",
)
@click.option(
    "--pathology",
    "-p",
    type=click.Path(exists=True),
    required=True,
    help="病理送检记录 CSV 文件路径",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    default=None,
    help="配置文件路径（默认为 data/config.json）",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default=None,
    help="输出 CSV 文件路径（默认为输出到标准输出）",
)
@click.option(
    "--start-date",
    type=click.DateTime(formats=["%Y-%m-%d"]),
    default=None,
    help="过滤起始日期（格式：YYYY-MM-DD）",
)
@click.option(
    "--end-date",
    type=click.DateTime(formats=["%Y-%m-%d"]),
    default=None,
    help="过滤结束日期（格式：YYYY-MM-DD）",
)
@click.option(
    "--surgery-type",
    "-t",
    multiple=True,
    default=None,
    help="仅检测指定术式（可指定多次）",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["csv", "json"], case_sensitive=False),
    default="csv",
    help="输出格式（csv 或 json，默认为 csv）",
)
def detect(surgery, pathology, config, output, start_date, end_date, surgery_type, format):
    """检测漏报病理的手术记录，输出 Ledger CSV。

    关联手术记录与病理送检记录，找出必须送检但漏报的手术。
    """
    logger = logging.getLogger("biopsy_specimen_ledger")
    try:
        logger.debug(f"开始检测，输入文件: surgery={surgery}, pathology={pathology}")
        if start_date:
            logger.debug(f"起始日期过滤: {start_date}")
        if end_date:
            logger.debug(f"结束日期过滤: {end_date}")
        if surgery_type:
            logger.debug(f"术式过滤: {surgery_type}")

        # 数据验证
        logger.debug("验证手术记录 CSV...")
        surgery_errors = validate_surgery_csv(surgery)
        if surgery_errors:
            raise DataValidationError(surgery_errors)

        logger.debug("验证病理送检记录 CSV...")
        pathology_errors = validate_pathology_csv(pathology)
        if pathology_errors:
            raise DataValidationError(pathology_errors)

        logger.debug("数据验证通过")

        # 加载手术记录
        logger.debug("加载手术记录...")
        surgery_df = load_surgery_records(surgery)
        logger.info(f"已加载 {len(surgery_df)} 条手术记录")

        # 按日期范围过滤
        if start_date:
            surgery_df = surgery_df[surgery_df["surgery_date"] >= pd.Timestamp(start_date)]
        if end_date:
            surgery_df = surgery_df[surgery_df["surgery_date"] <= pd.Timestamp(end_date)]
        if surgery_type:
            surgery_df = surgery_df[surgery_df["surgery_type"].isin(surgery_type)]

        logger.debug(f"过滤后剩余 {len(surgery_df)} 条手术记录")

        # 加载病理送检记录
        logger.debug("加载病理送检记录...")
        pathology_df = load_pathology_records(pathology)
        logger.info(f"已加载 {len(pathology_df)} 条病理送检记录")

        # 加载配置
        if config:
            import json
            with open(config, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            required_types = cfg.get("required_pathology_types", [])
            logger.debug(f"从配置文件加载必须送检术式: {required_types}")
        else:
            required_types = get_required_pathology_types()
            logger.debug(f"从默认配置加载必须送检术式: {required_types}")

        # 检测漏报
        logger.debug("开始检测漏报...")
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)
        logger.info(f"检测到 {len(missing_df)} 条漏报记录")

        # 生成 Ledger
        ledger_df = generate_ledger(missing_df)
        logger.debug("Ledger 生成完成")

        # 输出结果
        if output:
            if format.lower() == "json":
                ledger_df.to_json(output, orient="records", force_ascii=False, indent=2)
                logger.info(f"Ledger (JSON) 已保存到: {output}")
                click.echo(f"Ledger (JSON) 已保存到: {output}")
            else:
                ledger_df.to_csv(output, index=False, encoding="utf-8-sig")
                logger.info(f"Ledger (CSV) 已保存到: {output}")
                click.echo(f"Ledger (CSV) 已保存到: {output}")
        else:
            if ledger_df.empty:
                click.echo("未发现漏报记录。")
            else:
                if format.lower() == "json":
                    click.echo(ledger_df.to_json(orient="records", force_ascii=False, indent=2))
                else:
                    click.echo(ledger_df.to_string(index=False))

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        click.echo(f"错误: 文件未找到 - {e}", err=True)
        sys.exit(1)
    except Exception as e:
        logger.error(f"检测过程出错: {e}")
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--surgery",
    "-s",
    type=click.Path(exists=True),
    required=True,
    help="手术记录 CSV 文件路径",
)
@click.option(
    "--pathology",
    "-p",
    type=click.Path(exists=True),
    required=True,
    help="病理送检记录 CSV 文件路径",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    default=None,
    help="配置文件路径（默认为 data/config.json）",
)
@click.option(
    "--by-surgery-type",
    is_flag=True,
    default=False,
    help="按术式统计漏报率",
)
@click.option(
    "--by-month",
    is_flag=True,
    default=False,
    help="按月份统计漏报趋势",
)
@click.option(
    "--by-doctor",
    is_flag=True,
    default=False,
    help="按主刀医生统计漏报分布",
)
def stats(surgery, pathology, config, by_surgery_type, by_month, by_doctor):
    """输出统计摘要：总手术数、必须送检数、已送检数、漏报数、漏报率。

    按术式分类显示统计信息。
    """
    logger = logging.getLogger("biopsy_specimen_ledger")
    try:
        logger.debug(f"开始统计，输入文件: surgery={surgery}, pathology={pathology}")

        # 加载手术记录
        logger.debug("加载手术记录...")
        surgery_df = load_surgery_records(surgery)
        total_surgeries = len(surgery_df)
        logger.info(f"已加载 {total_surgeries} 条手术记录")

        # 加载病理送检记录
        logger.debug("加载病理送检记录...")
        pathology_df = load_pathology_records(pathology)
        logger.info(f"已加载 {len(pathology_df)} 条病理送检记录")

        # 加载配置
        if config:
            import json
            with open(config, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            required_types = cfg.get("required_pathology_types", [])
            logger.debug(f"从配置文件加载必须送检术式: {required_types}")
        else:
            required_types = get_required_pathology_types()
            logger.debug(f"从默认配置加载必须送检术式: {required_types}")

        # 统计必须送检的手术数
        required_mask = surgery_df["surgery_type"].isin(required_types)
        required_count = required_mask.sum()

        # 检测漏报
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)
        missing_count = len(missing_df)
        logger.debug(f"检测到 {missing_count} 条漏报记录")

        # 已送检数
        submitted_count = required_count - missing_count

        # 漏报率
        if required_count > 0:
            missing_rate = missing_count / required_count * 100
        else:
            missing_rate = 0.0

        # 输出统计摘要
        click.echo("=" * 50)
        click.echo("术式-病理送检一致性统计摘要")
        click.echo("=" * 50)
        click.echo(f"总手术记录数:      {total_surgeries}")
        click.echo(f"必须送检手术数:    {required_count}")
        click.echo(f"已送检手术数:      {submitted_count}")
        click.echo(f"漏报手术数:        {missing_count}")
        click.echo(f"漏报率:            {missing_rate:.1f}%")
        click.echo("=" * 50)

        # 按术式分类统计
        if missing_count > 0:
            click.echo("\n漏报复级分布:")
            risk_stats = missing_df.groupby("surgery_type").size().reset_index(name="漏报数")
            for _, row in risk_stats.iterrows():
                click.echo(f"  - {row['surgery_type']}: {row['漏报数']} 例")

        # 按术式详细统计
        if by_surgery_type:
            logger.debug("执行按术式统计...")
            click.echo("\n" + "=" * 50)
            click.echo("按术式统计漏报率")
            click.echo("=" * 50)
            type_df = surgery_type_stats(surgery_df, pathology_df, missing_df, required_types)
            if type_df.empty:
                click.echo("无必须送检术式记录")
            else:
                click.echo(f"{'术式':<20} {'总手术数':>8} {'已送检数':>8} {'漏报数':>8} {'漏报率':>8}")
                click.echo("-" * 60)
                for _, row in type_df.iterrows():
                    click.echo(f"{row['术式']:<20} {row['总手术数']:>8} {row['已送检数']:>8} {row['漏报数']:>8} {row['漏报率']:>7.2f}%")

        # 按月份统计趋势
        if by_month:
            logger.debug("执行按月份统计...")
            click.echo("\n" + "=" * 50)
            click.echo("按月份统计漏报趋势")
            click.echo("=" * 50)
            month_df = monthly_trend_stats(surgery_df, pathology_df, missing_df, required_types)
            if month_df.empty:
                click.echo("无必须送检术式记录")
            else:
                click.echo(f"{'月份':<10} {'总手术数':>8} {'必须送检数':>10} {'漏报数':>8} {'漏报率':>8}")
                click.echo("-" * 52)
                for _, row in month_df.iterrows():
                    click.echo(f"{row['月份']:<10} {row['总手术数']:>8} {row['必须送检数']:>10} {row['漏报数']:>8} {row['漏报率']:>7.2f}%")

        # 按主刀医生统计
        if by_doctor:
            logger.debug("执行按主刀医生统计...")
            click.echo("\n" + "=" * 50)
            click.echo("按主刀医生统计漏报分布")
            click.echo("=" * 50)
            doctor_df = doctor_stats(surgery_df, pathology_df, missing_df, required_types)
            if doctor_df.empty:
                click.echo("无必须送检术式记录")
            else:
                click.echo(f"{'主刀医生':<10} {'总手术数':>8} {'必须送检数':>10} {'漏报数':>8} {'漏报率':>8}")
                click.echo("-" * 52)
                for _, row in doctor_df.iterrows():
                    click.echo(f"{row['主刀医生']:<10} {row['总手术数']:>8} {row['必须送检数']:>10} {row['漏报数']:>8} {row['漏报率']:>7.2f}%")

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        click.echo(f"错误: 文件未找到 - {e}", err=True)
        sys.exit(1)
    except Exception as e:
        logger.error(f"统计过程出错: {e}")
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--surgery",
    "-s",
    type=click.Path(exists=True),
    required=True,
    help="手术记录 CSV 文件路径",
)
@click.option(
    "--pathology",
    "-p",
    type=click.Path(exists=True),
    required=True,
    help="病理送检记录 CSV 文件路径",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    default=None,
    help="配置文件路径（默认为 data/config.json）",
)
def report(surgery, pathology, config):
    """生成完整的统计摘要报告。

    包含基础统计、漏报风险分布、高风险术式清单、整改建议等。
    """
    logger = logging.getLogger("biopsy_specimen_ledger")
    try:
        logger.debug(f"开始生成报告，输入文件: surgery={surgery}, pathology={pathology}")

        # 加载手术记录
        logger.debug("加载手术记录...")
        surgery_df = load_surgery_records(surgery)
        logger.info(f"已加载 {len(surgery_df)} 条手术记录")

        # 加载病理送检记录
        logger.debug("加载病理送检记录...")
        pathology_df = load_pathology_records(pathology)
        logger.info(f"已加载 {len(pathology_df)} 条病理送检记录")

        # 加载配置
        if config:
            import json
            with open(config, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            required_types = cfg.get("required_pathology_types", [])
            logger.debug(f"从配置文件加载必须送检术式: {required_types}")
        else:
            required_types = get_required_pathology_types()
            logger.debug(f"从默认配置加载必须送检术式: {required_types}")

        # 检测漏报
        logger.debug("开始检测漏报...")
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)
        logger.info(f"检测到 {len(missing_df)} 条漏报记录")

        # 生成报告
        report_text = generate_summary_text(surgery_df, pathology_df, missing_df)
        click.echo(report_text)

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        click.echo(f"错误: 文件未找到 - {e}", err=True)
        sys.exit(1)
    except Exception as e:
        logger.error(f"报告生成过程出错: {e}")
        click.echo(f"错误: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()

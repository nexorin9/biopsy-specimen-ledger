"""Flask Web 应用：术式-病理送检一致性Ledger Web界面。"""
import os
import sys
from pathlib import Path

from flask import Flask, render_template, request, send_file, jsonify
import pandas as pd

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader import load_surgery_records, load_pathology_records
from src.matcher import find_missing_pathology
from src.ledger_generator import generate_ledger
from src.rules_config import get_required_pathology_types
from src.statistics import surgery_type_stats
from src.data_validator import (
    validate_surgery_csv,
    validate_pathology_csv,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 最大上传 16MB
app.config["UPLOAD_FOLDER"] = "data/uploads"
app.config["ALLOWED_EXTENSIONS"] = {"csv"}

# 确保上传目录存在
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def allowed_file(filename: str) -> bool:
    """检查文件扩展名是否允许。"""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]


@app.route("/")
def index():
    """首页：文件上传页面。"""
    return render_template("index.html")


@app.route("/result", methods=["POST"])
def result():
    """处理上传的文件，检测漏报并展示结果。"""
    try:
        # 获取上传的文件
        surgery_file = request.files.get("surgery")
        pathology_file = request.files.get("pathology")

        if not surgery_file or not pathology_file:
            return render_template("error.html", error="请同时上传手术记录和病理送检记录两个CSV文件。")

        if surgery_file.filename == "" or pathology_file.filename == "":
            return render_template("error.html", error="请选择有效的CSV文件。")

        if not (allowed_file(surgery_file.filename) and allowed_file(pathology_file.filename)):
            return render_template("error.html", error="只支持CSV格式的文件。")

        # 保存上传的文件到临时目录
        surgery_path = os.path.join(app.config["UPLOAD_FOLDER"], "surgery_upload.csv")
        pathology_path = os.path.join(app.config["UPLOAD_FOLDER"], "pathology_upload.csv")

        surgery_file.save(surgery_path)
        pathology_file.save(pathology_path)

        # 验证上传的文件
        surgery_errors = validate_surgery_csv(surgery_path)
        if surgery_errors:
            error_lines = ["手术记录文件验证失败："]
            for e in surgery_errors[:10]:  # 最多显示10条错误
                error_lines.append(f"  - {e}")
            if len(surgery_errors) > 10:
                error_lines.append(f"  - ... 还有 {len(surgery_errors) - 10} 条错误")
            return render_template("error.html", error="\n".join(error_lines))

        pathology_errors = validate_pathology_csv(pathology_path)
        if pathology_errors:
            error_lines = ["病理送检记录文件验证失败："]
            for e in pathology_errors[:10]:
                error_lines.append(f"  - {e}")
            if len(pathology_errors) > 10:
                error_lines.append(f"  - ... 还有 {len(pathology_errors) - 10} 条错误")
            return render_template("error.html", error="\n".join(error_lines))

        # 加载数据
        surgery_df = load_surgery_records(surgery_path)
        pathology_df = load_pathology_records(pathology_path)

        # 获取必须送检的术式列表
        required_types = get_required_pathology_types()

        # 检测漏报
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)

        # 生成 Ledger
        ledger_df = generate_ledger(missing_df)

        # 转换为字典列表
        if ledger_df.empty:
            ledger = []
            surgery_types = []
        else:
            ledger = ledger_df.to_dict(orient="records")
            surgery_types = sorted(ledger_df["术式"].unique().tolist())

        # 计算统计数据
        total_surgeries = len(surgery_df)
        required_count = len(surgery_df[surgery_df["surgery_type"].isin(required_types)])
        covered_count = required_count - len(missing_df)
        missing_count = len(missing_df)
        missing_rate = (missing_count / required_count * 100) if required_count > 0 else 0.0

        stats = {
            "total_surgeries": total_surgeries,
            "required_count": required_count,
            "covered_count": covered_count,
            "missing_count": missing_count,
            "missing_rate": round(missing_rate, 2),
            "high_risk": sum(1 for r in ledger if r.get("风险等级") == "高风险"),
            "medium_risk": sum(1 for r in ledger if r.get("风险等级") == "中风险"),
            "low_risk": sum(1 for r in ledger if r.get("风险等级") == "低风险"),
        }

        # 计算各术式漏报率
        type_stats_df = surgery_type_stats(surgery_df, pathology_df, missing_df, required_types)
        if type_stats_df.empty:
            type_stats = []
        else:
            type_stats = type_stats_df.to_dict(orient="records")

        # 保存结果数据到 session（简化处理，实际生产环境应使用 session）
        # 这里直接渲染模板，数据在模板中显示

        return render_template(
            "ledger.html",
            ledger=ledger,
            stats=stats,
            surgery_types=surgery_types,
            type_stats=type_stats,
        )

    except pd.errors.EmptyDataError:
        return render_template("error.html", error="CSV文件为空或格式不正确。")
    except Exception as e:
        return render_template("error.html", error=f"处理数据时出错：{str(e)}")


@app.route("/export")
def export():
    """导出 Ledger CSV 文件。"""
    try:
        surgery_path = os.path.join(app.config["UPLOAD_FOLDER"], "surgery_upload.csv")
        pathology_path = os.path.join(app.config["UPLOAD_FOLDER"], "pathology_upload.csv")

        if not os.path.exists(surgery_path) or not os.path.exists(pathology_path):
            return render_template("error.html", error="没有可导出的数据，请先上传文件。")

        # 重新加载数据并检测
        surgery_df = load_surgery_records(surgery_path)
        pathology_df = load_pathology_records(pathology_path)
        required_types = get_required_pathology_types()
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)
        ledger_df = generate_ledger(missing_df)

        # 保存到临时文件
        export_path = os.path.join(app.config["UPLOAD_FOLDER"], "ledger_export.csv")
        ledger_df.to_csv(export_path, index=False, encoding="utf-8-sig")

        return send_file(
            export_path,
            mimetype="text/csv",
            as_attachment=True,
            download_name="术式病理送检Ledger.csv",
        )

    except Exception as e:
        return render_template("error.html", error=f"导出时出错：{str(e)}")


@app.route("/sample")
def sample():
    """使用示例数据进行演示。"""
    try:
        # 使用 data 目录下的示例数据
        data_dir = Path(__file__).parent / "data"
        surgery_path = data_dir / "surgery_records.csv"
        pathology_path = data_dir / "pathology_records.csv"

        # 加载数据
        surgery_df = load_surgery_records(str(surgery_path))
        pathology_df = load_pathology_records(str(pathology_path))

        # 获取必须送检的术式列表
        required_types = get_required_pathology_types()

        # 检测漏报
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)

        # 生成 Ledger
        ledger_df = generate_ledger(missing_df)

        # 转换为字典列表
        if ledger_df.empty:
            ledger = []
            surgery_types = []
        else:
            ledger = ledger_df.to_dict(orient="records")
            surgery_types = sorted(ledger_df["术式"].unique().tolist())

        # 计算统计数据
        total_surgeries = len(surgery_df)
        required_count = len(surgery_df[surgery_df["surgery_type"].isin(required_types)])
        covered_count = required_count - len(missing_df)
        missing_count = len(missing_df)
        missing_rate = (missing_count / required_count * 100) if required_count > 0 else 0.0

        stats = {
            "total_surgeries": total_surgeries,
            "required_count": required_count,
            "covered_count": covered_count,
            "missing_count": missing_count,
            "missing_rate": round(missing_rate, 2),
            "high_risk": sum(1 for r in ledger if r.get("风险等级") == "高风险"),
            "medium_risk": sum(1 for r in ledger if r.get("风险等级") == "中风险"),
            "low_risk": sum(1 for r in ledger if r.get("风险等级") == "低风险"),
        }

        # 计算各术式漏报率
        type_stats_df = surgery_type_stats(surgery_df, pathology_df, missing_df, required_types)
        if type_stats_df.empty:
            type_stats = []
        else:
            type_stats = type_stats_df.to_dict(orient="records")

        return render_template(
            "ledger.html",
            ledger=ledger,
            stats=stats,
            surgery_types=surgery_types,
            type_stats=type_stats,
        )

    except Exception as e:
        return render_template("error.html", error=f"处理示例数据时出错：{str(e)}")


@app.route("/api/ledger")
def api_ledger():
    """JSON API：返回 Ledger 数据，支持 AJAX 调用。

    查询参数:
        source: 数据源类型，可选 'upload'（已上传文件）或 'sample'（示例数据）
               默认为 'sample'

    返回:
        JSON 格式的 Ledger 数据，包含 ledger、stats、surgery_types、type_stats
    """
    try:
        source = request.args.get("source", "sample")

        if source == "upload":
            # 使用已上传的文件
            surgery_path = os.path.join(app.config["UPLOAD_FOLDER"], "surgery_upload.csv")
            pathology_path = os.path.join(app.config["UPLOAD_FOLDER"], "pathology_upload.csv")

            if not os.path.exists(surgery_path) or not os.path.exists(pathology_path):
                return jsonify({
                    "success": False,
                    "error": "没有可用的上传数据，请先上传文件或使用示例数据。"
                }), 400

            surgery_df = load_surgery_records(surgery_path)
            pathology_df = load_pathology_records(pathology_path)
        else:
            # 使用示例数据
            data_dir = Path(__file__).parent / "data"
            surgery_path = data_dir / "surgery_records.csv"
            pathology_path = data_dir / "pathology_records.csv"

            surgery_df = load_surgery_records(str(surgery_path))
            pathology_df = load_pathology_records(str(pathology_path))

        # 获取必须送检的术式列表
        required_types = get_required_pathology_types()

        # 检测漏报
        missing_df = find_missing_pathology(surgery_df, pathology_df, required_types)

        # 生成 Ledger
        ledger_df = generate_ledger(missing_df)

        # 转换为字典列表
        if ledger_df.empty:
            ledger = []
            surgery_types = []
        else:
            ledger = ledger_df.to_dict(orient="records")
            surgery_types = sorted(ledger_df["术式"].unique().tolist())

        # 计算统计数据
        total_surgeries = len(surgery_df)
        required_count = len(surgery_df[surgery_df["surgery_type"].isin(required_types)])
        covered_count = required_count - len(missing_df)
        missing_count = len(missing_df)
        missing_rate = (missing_count / required_count * 100) if required_count > 0 else 0.0

        stats = {
            "total_surgeries": total_surgeries,
            "required_count": required_count,
            "covered_count": covered_count,
            "missing_count": missing_count,
            "missing_rate": round(missing_rate, 2),
            "high_risk": sum(1 for r in ledger if r.get("风险等级") == "高风险"),
            "medium_risk": sum(1 for r in ledger if r.get("风险等级") == "中风险"),
            "low_risk": sum(1 for r in ledger if r.get("风险等级") == "低风险"),
        }

        # 计算各术式漏报率
        type_stats_df = surgery_type_stats(surgery_df, pathology_df, missing_df, required_types)
        if type_stats_df.empty:
            type_stats = []
        else:
            type_stats = type_stats_df.to_dict(orient="records")

        return jsonify({
            "success": True,
            "ledger": ledger,
            "stats": stats,
            "surgery_types": surgery_types,
            "type_stats": type_stats
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"处理数据时出错：{str(e)}"
        }), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

# 运行说明

本项目为**术式-病理送检一致性Ledger**，用于关联手术室手术记录与病理科标本送检记录，检测活检漏报。

## 环境要求

- Python 3.8 或更高版本
- pip 包管理器

## 安装依赖

```bash
cd biopsy-specimen-ledger
pip install -r requirements.txt
```

依赖包含：
- pandas>=1.5.0 - 数据处理
- click>=8.0.0 - CLI 命令行界面
- flask>=2.0.0 - Web 应用框架
- jinja2>=3.0.0 - 模板引擎

## 命令行界面（CLI）

### 检测漏报

检测必须送检但漏报病理的手术记录：

```bash
# 基本用法（使用示例数据检测）
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv

# 指定输出文件
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --output data/output_ledger.csv

# JSON 格式输出
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --format json

# 日期范围过滤
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --start-date 2026-01-01 --end-date 2026-01-31

# 术式过滤（可指定多个）
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --surgery-type "胆囊切除术" --surgery-type "甲状腺切除术"

# 详细日志
python -m cli --verbose detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv
```

### 统计摘要

输出统计摘要信息：

```bash
# 基本统计
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv

# 按术式统计漏报率
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-surgery-type

# 按月份统计趋势
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-month

# 按主刀医生统计分布
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-doctor

# 组合使用
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-surgery-type --by-month --by-doctor
```

### 生成完整报告

生成包含详细统计和整改建议的报告：

```bash
python -m cli report --surgery data/surgery_records.csv --pathology data/pathology_records.csv
```

## Web 界面

### 启动 Web 服务

```bash
cd biopsy-specimen-ledger
python app.py
```

服务启动后访问 http://localhost:5000

### Web 功能

- **首页** (`/`)：上传手术记录和病理送检记录 CSV 文件
- **示例演示** (`/sample`)：使用内置示例数据演示功能
- **导出 CSV** (`/export`)：导出 Ledger 为 CSV 文件
- **JSON API** (`/api/ledger?source=sample`)：返回 JSON 格式数据

### 上传数据格式

上传的 CSV 文件需包含以下字段：

**手术记录 (surgery_records.csv)**
| 字段名 | 说明 | 示例 |
|--------|------|------|
| patient_id | 患者ID | P001 |
| surgery_date | 手术日期 | 2026-01-15 |
| surgery_type | 术式 | 子宫切除术 |
| doctor | 主刀医生 | 张三 |
| surgery_id | 手术ID | S001 |

**病理送检记录 (pathology_records.csv)**
| 字段名 | 说明 | 示例 |
|--------|------|------|
| patient_id | 患者ID | P001 |
| surgery_date | 手术日期 | 2026-01-15 |
| surgery_type | 术式 | 子宫切除术 |
| doctor | 主刀医生 | 张三 |
| pathology_id | 病理ID | PATH001 |
| specimen_type | 标本类型 | 切除标本 |

## 配置文件

配置文件位于 `data/config.json`，可修改必须送检的术式清单：

```json
{
  "required_pathology_types": [
    "子宫切除术",
    "结肠切除术",
    "乳腺切除术",
    "胃癌根治术",
    "直肠癌根治术",
    "乳腺癌改良根治术",
    "甲状腺切除术",
    "胆囊切除术",
    "胰腺癌根治术",
    "子宫内膜癌分期手术"
  ],
  "risk_classification": {
    "high_risk": ["胃癌根治术", "直肠癌根治术", "乳腺癌改良根治术", "胰腺癌根治术"],
    "medium_risk": ["子宫切除术", "结肠切除术", "乳腺切除术", "甲状腺切除术", "胆囊切除术", "子宫内膜癌分期手术"],
    "low_risk": ["诊断性活检", "穿刺活检"]
  }
}
```

## CSV 字段验证

CLI 在检测时会自动验证输入数据：

**手术记录必填字段**：patient_id, surgery_date, surgery_type, doctor, surgery_id

**病理送检记录必填字段**：patient_id, surgery_date, surgery_type, doctor, pathology_id

**日期格式支持**：YYYY-MM-DD, YYYY/MM/DD, YYYYMMDD

## 日志

详细日志帮助排查问题：

```bash
# 开启 DEBUG 日志
python -m cli --verbose detect ...
```

日志文件保存在 `logs/biopsy_specimen_ledger.log`

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 查看统计摘要
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv

# 3. 检测漏报并输出
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv

# 4. 启动 Web 界面
python app.py
# 然后访问 http://localhost:5000
```

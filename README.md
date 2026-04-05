# 术式-病理送检一致性Ledger

**biopsy-specimen-ledger** —— 关联手术室手术记录与病理科标本送检记录，检测活检漏报，输出Ledger式清单，供医务科和病理科核查整改。

## 项目简介

本工具用于核对手术记录与病理送检记录的一致性，基于纯规则引擎实现，无LLM幻觉风险，适合医院质控场景使用。

### 核心功能

- **关联检测**：以患者ID + 手术日期为主键，关联手术记录与病理送检记录
- **漏报检测**：自动识别应送检但未送检的手术记录
- **Ledger清单**：生成结构化整改清单，含患者ID、手术日期、术式、主刀医生、缺失原因、风险等级
- **风险分级**：根据术式风险等级（高/中/低）标注漏报记录优先级
- **统计分析**：支持按术式、月份、主刀医生等多个维度统计漏报率
- **双入口**：CLI命令行 + Flask Web界面

### 适用场景

- 医务科/病理科月度核查
- 等级评审材料准备
- 手术质量持续改进

## 技术栈

- Python 3.10+
- pandas（数据处理）
- Click（CLI）
- Flask（Web界面）
- Jinja2（模板渲染）
- Bootstrap 5（UI样式）

## 目录结构

```
biopsy-specimen-ledger/
├── README.md
├── buymeacoffee.png
├── .gitignore
├── requirements.txt
├── app.py              # Flask Web入口
├── cli.py              # CLI入口
├── data/
│   ├── config.json     # 必须送检术式配置
│   ├── surgery_records.csv    # 手术记录示例
│   └── pathology_records.csv  # 病理送检记录示例
├── templates/
│   └── ledger.html     # Ledger展示模板
└── src/
    ├── __init__.py
    ├── __main__.py
    ├── models.py           # 数据模型
    ├── data_loader.py      # 数据加载
    ├── matcher.py          # 关联检测引擎
    ├── ledger_generator.py # Ledger生成
    ├── rules_config.py     # 规则配置
    ├── statistics.py       # 统计分析
    ├── report_generator.py # 报告生成
    ├── data_validator.py   # 数据验证
    ├── config_validator.py # 配置验证
    └── logger.py           # 日志配置
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### CLI 使用

```bash
# 检测漏报并输出CSV
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --output data/output_ledger.csv

# 输出统计摘要
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv

# 分组统计
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-surgery-type
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-doctor

# 带时间范围过滤
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --start-date 2024-01-01 --end-date 2024-12-31

# JSON格式输出
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --format json --output ledger.json

# 生成文字报告
python -m cli report --surgery data/surgery_records.csv --pathology data/pathology_records.csv
```

### Web 界面

```bash
python app.py
```

然后访问 http://127.0.0.1:5000 ，上传手术记录CSV和病理送检CSV即可查看Ledger结果。

## 数据格式

### 手术记录 CSV

| 字段 | 说明 |
|------|------|
| patient_id | 患者ID |
| surgery_date | 手术日期（YYYY-MM-DD） |
| surgery_type | 术式名称 |
| doctor | 主刀医生 |
| surgery_id | 手术记录ID |

### 病理送检记录 CSV

| 字段 | 说明 |
|------|------|
| patient_id | 患者ID |
| surgery_date | 手术日期（YYYY-MM-DD） |
| surgery_type | 术式名称 |
| doctor | 主刀医生 |
| pathology_id | 病理记录ID |
| specimen_type | 标本类型 |

## 配置说明

`data/config.json` 中定义必须送检的术式清单和风险等级分类：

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
    "高风险": ["胃癌根治术", "直肠癌根治术", "乳腺癌改良根治术", "胰腺癌根治术"],
    "中风险": ["子宫切除术", "结肠切除术", "乳腺切除术", "甲状腺切除术", "胆囊切除术", "子宫内膜癌分期手术"],
    "低风险": ["诊断性活检", "穿刺活检"]
  }
}
```

## Web 界面

启动服务后访问 http://127.0.0.1:5000：

- **首页** (`/`)：上传手术记录和病理送检记录 CSV 文件，支持拖拽上传
- **示例演示** (`/sample`)：使用内置示例数据直接演示功能，无需上传文件
- **结果页** (`/result`，POST)：上传两个 CSV 后展示 Ledger 表格，含统计摘要、风险分级高亮、筛选和分页
- **导出** (`/export`)：下载 Ledger CSV 文件
- **JSON API** (`/api/ledger?source=sample`)：返回 JSON 格式数据，支持 AJAX 调用，`source` 可选 `upload`（已上传文件）或 `sample`（示例数据）

### Web 功能特性

- Bootstrap 5 响应式 UI，DataTables 分页
- 按术式、风险等级筛选，按日期范围过滤
- 风险等级颜色高亮（高风险红色、中风险橙色、低风险绿色）
- 一键导出 CSV / 打印

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |

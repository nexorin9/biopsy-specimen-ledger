# Surgery-Pathology Specimen Consistency Ledger

**biopsy-specimen-ledger** — Associates operating room surgery records with pathology specimen submission records, detects missed biopsy reports, and outputs ledger-style checklists for medical affairs and pathology departments to verify and correct.

## Project Overview

This tool checks consistency between surgery records and pathology submission records. Based on a pure rule engine implementation, it has no LLM hallucination risk and is suitable for hospital quality control scenarios.

### Core Features

- **Association Detection**: Uses patient ID + surgery date as the primary key to associate surgery records with pathology submission records
- **Missed Report Detection**: Automatically identifies surgery records that should have been submitted but were not
- **Ledger Checklist**: Generates structured correction checklists containing patient ID, surgery date, procedure type, lead surgeon, missing reason, and risk level
- **Risk Classification**: Labels missed report records by priority based on procedure risk level (high/medium/low)
- **Statistical Analysis**: Supports missed report rate statistics by procedure type, month, lead surgeon, and multiple other dimensions
- **Dual Entry Points**: CLI command line + Flask Web interface

### Applicable Scenarios

- Monthly verification by medical affairs/pathology departments
- Grade review material preparation
- Continuous improvement of surgical quality

## Tech Stack

- Python 3.10+
- pandas (data processing)
- Click (CLI)
- Flask (Web interface)
- Jinja2 (template rendering)
- Bootstrap 5 (UI styling)

## Directory Structure

```
biopsy-specimen-ledger/
├── README.md
├── buymeacoffee.png
├── .gitignore
├── requirements.txt
├── app.py              # Flask Web entry point
├── cli.py              # CLI entry point
├── data/
│   ├── config.json     # Required pathology submission procedure config
│   ├── surgery_records.csv    # Surgery records sample
│   └── pathology_records.csv  # Pathology submission records sample
├── templates/
│   └── ledger.html     # Ledger display template
└── src/
    ├── __init__.py
    ├── __main__.py
    ├── models.py           # Data models
    ├── data_loader.py      # Data loading
    ├── matcher.py          # Association detection engine
    ├── ledger_generator.py # Ledger generation
    ├── rules_config.py     # Rules configuration
    ├── statistics.py       # Statistical analysis
    ├── report_generator.py # Report generation
    ├── data_validator.py   # Data validation
    ├── config_validator.py # Config validation
    └── logger.py           # Logging configuration
```

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### CLI Usage

```bash
# Detect missed reports and output CSV
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --output data/output_ledger.csv

# Output statistical summary
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv

# Grouped statistics
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-surgery-type
python -m cli stats --surgery data/surgery_records.csv --pathology data/pathology_records.csv --by-doctor

# With date range filter
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --start-date 2024-01-01 --end-date 2024-12-31

# JSON format output
python -m cli detect --surgery data/surgery_records.csv --pathology data/pathology_records.csv --format json --output ledger.json

# Generate text report
python -m cli report --surgery data/surgery_records.csv --pathology data/pathology_records.csv
```

### Web Interface

```bash
python app.py
```

Then visit http://127.0.0.1:5000, upload surgery records CSV and pathology submission CSV to view Ledger results.

## Data Format

### Surgery Records CSV

| Field | Description |
|-------|-------------|
| patient_id | Patient ID |
| surgery_date | Surgery date (YYYY-MM-DD) |
| surgery_type | Procedure name |
| doctor | Lead surgeon |
| surgery_id | Surgery record ID |

### Pathology Submission Records CSV

| Field | Description |
|-------|-------------|
| patient_id | Patient ID |
| surgery_date | Surgery date (YYYY-MM-DD) |
| surgery_type | Procedure name |
| doctor | Lead surgeon |
| pathology_id | Pathology record ID |
| specimen_type | Specimen type |

## Configuration

`data/config.json` defines the list of procedures that require pathology submission and risk level classification:

```json
{
  "required_pathology_types": [
    "Hysterectomy",
    "Colectomy",
    "Mastectomy",
    "Radical gastrectomy",
    "Radical rectal cancer surgery",
    "Modified radical mastectomy",
    "Thyroidectomy",
    "Cholecystectomy",
    "Radical pancreatectomy",
    "Endometrial cancer staging surgery"
  ],
  "risk_classification": {
    "High Risk": ["Radical gastrectomy", "Radical rectal cancer surgery", "Modified radical mastectomy", "Radical pancreatectomy"],
    "Medium Risk": ["Hysterectomy", "Colectomy", "Mastectomy", "Thyroidectomy", "Cholecystectomy", "Endometrial cancer staging surgery"],
    "Low Risk": ["Diagnostic biopsy", "Needle biopsy"]
  }
}
```

## Web Interface

After starting the service, visit http://127.0.0.1:5000:

- **Home** (`/`): Upload surgery records and pathology submission CSV files, supports drag-and-drop upload
- **Sample Demo** (`/sample`): Uses built-in sample data to demonstrate features directly, no file upload required
- **Results Page** (`/result`, POST): After uploading two CSVs, displays Ledger table with statistical summary, risk level highlighting, filtering, and pagination
- **Export** (`/export`): Download Ledger CSV file
- **JSON API** (`/api/ledger?source=sample`): Returns JSON format data, supports AJAX calls, `source` can be `upload` (uploaded files) or `sample` (sample data)

### Web Features

- Bootstrap 5 responsive UI with DataTables pagination
- Filter by procedure type, risk level, and date range
- Risk level color highlighting (high risk: red, medium risk: orange, low risk: green)
- One-click CSV export / print

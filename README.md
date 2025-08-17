# Mutual Fund Holdings Extractor

Extract mutual fund holdings data from PDF statements (Table 2) and convert to clean CSV format.

## Features

- **Table 2 Extraction** - Automatically finds mutual fund holdings table
- **Password Support** - Handles password-protected PDFs
- **Smart Header Detection** - Auto-detects column headers
- **Data Cleaning** - Removes junk rows, filters by Folio No.
- **CSV Output** - Clean data with proper formatting

## Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
# Basic usage
python src/main.py --pdf statement.pdf

# With password
python src/main.py --pdf statement.pdf --password yourpassword
```

## Output

Creates `{filename}_mutual_fund_holdings.csv` with:
- Clean column headers (Folio No., ISIN, Scheme Name, etc.)
- Only rows with valid Folio numbers
- Numeric financial data (Cost Value, Market Value, NAV)

## Example

```
Mutual Fund Helper - Table 2 Extractor
Extracting Table 2 from: statement.pdf
Found header row at index 2
Removed 3 rows before data
Filtered out 5 rows with empty Folio No.
Final mutual fund holdings: 25 rows, 9 columns
✓ Success! Table 2 saved to: statement_mutual_fund_holdings.csv
```

## Requirements

- Python 3.7+
- camelot-py (PDF table extraction)
- pandas (Data processing)
- openpyxl (Excel support)
- pypdf (Password handling)
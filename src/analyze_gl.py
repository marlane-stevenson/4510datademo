import pandas as pd
import os
import sys

def analyze_gl(input_file='je_samples.xlsx', output_dir='output'):
    print(f"Analyzing {input_file}...")

    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        sys.exit(1)

    # Read Excel file
    try:
        df = pd.read_excel(input_file)
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        sys.exit(1)

    # Clean data
    # 'Debit' has '.' which needs to be 0
    if 'Debit' in df.columns:
        df['Debit'] = pd.to_numeric(df['Debit'], errors='coerce').fillna(0)

    # Ensure EffectiveDate is datetime
    if 'EffectiveDate' in df.columns:
        df['EffectiveDate'] = pd.to_datetime(df['EffectiveDate'])

    # Calculations
    total_rows = len(df)

    min_date = df['EffectiveDate'].min() if 'EffectiveDate' in df.columns else None
    max_date = df['EffectiveDate'].max() if 'EffectiveDate' in df.columns else None

    total_debit = df['Debit'].sum() if 'Debit' in df.columns else 0
    total_credit = df['Credit'].sum() if 'Credit' in df.columns else 0

    unique_jes = df['JENumber'].nunique() if 'JENumber' in df.columns else 0
    unique_accounts = df['GLAccountNumber'].nunique() if 'GLAccountNumber' in df.columns else 0

    # Group by Business Unit
    bu_summary = None
    if 'BusinessUnit' in df.columns:
        bu_summary = df.groupby('BusinessUnit').agg(
            EntryCount=('JENumber', 'count'),
            TotalDebit=('Debit', 'sum'),
            TotalCredit=('Credit', 'sum')
        ).reset_index()

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Generate Markdown Report
    report_path = os.path.join(output_dir, 'report.md')
    with open(report_path, 'w') as f:
        f.write("# GL Analysis Report\n\n")
        f.write(f"**Input File:** {input_file}\n\n")
        f.write("## Summary Statistics\n\n")
        f.write(f"* **Total Rows:** {total_rows}\n")
        f.write(f"* **Date Range:** {min_date} to {max_date}\n")
        f.write(f"* **Total Debits:** {total_debit:,.2f}\n")
        f.write(f"* **Total Credits:** {total_credit:,.2f}\n")
        f.write(f"* **Unique Journal Entries:** {unique_jes}\n")
        f.write(f"* **Unique GL Accounts:** {unique_accounts}\n")

        if bu_summary is not None:
            f.write("\n## Business Unit Summary\n\n")
            try:
                f.write(bu_summary.to_markdown(index=False))
            except ImportError:
                 f.write(bu_summary.to_string(index=False))

    print(f"Report generated at {report_path}")

    # Save CSV
    if bu_summary is not None:
        csv_path = os.path.join(output_dir, 'business_unit_summary.csv')
        bu_summary.to_csv(csv_path, index=False)
        print(f"CSV summary generated at {csv_path}")

if __name__ == "__main__":
    analyze_gl()

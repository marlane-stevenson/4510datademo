import pandas as pd
import os
import sys
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def calculate_leading_digits(series):
    """
    Calculates the distribution of the leading digits (1-9) for a given series.
    """
    # Filter for non-zero, numeric values. Take absolute value.
    clean_series = series.dropna()
    clean_series = clean_series[clean_series != 0]

    if len(clean_series) == 0:
        return {}

    def get_first_digit(x):
        try:
            s = str(abs(x))
            for char in s:
                if char in '123456789':
                    return int(char)
        except:
            return None
        return None

    leading_digits = clean_series.apply(get_first_digit).dropna()

    counts = leading_digits.value_counts().sort_index()
    total_count = len(leading_digits)

    distribution = {}
    for digit in range(1, 10):
        count = counts.get(digit, 0)
        percentage = (count / total_count) * 100 if total_count > 0 else 0
        distribution[digit] = percentage

    return distribution

def plot_benford(observed_dist, column_name, output_dir):
    """
    Plots the observed distribution vs Benford's Law expected distribution.
    """
    digits = list(range(1, 10))
    expected_dist = [math.log10(1 + 1/d) * 100 for d in digits]
    observed_values = [observed_dist.get(d, 0) for d in digits]

    plt.figure(figsize=(10, 6))
    plt.bar(digits, observed_values, label='Observed', alpha=0.7, color='skyblue')
    plt.plot(digits, expected_dist, label="Benford's Law", color='red', marker='o', linewidth=2)

    plt.title(f"Benford's Law Analysis - {column_name}")
    plt.xlabel("Leading Digit")
    plt.ylabel("Frequency (%)")
    plt.xticks(digits)
    plt.legend()
    plt.grid(axis='y', linestyle='--', alpha=0.7)

    output_path = os.path.join(output_dir, f"benford_{column_name}.png")
    plt.savefig(output_path)
    plt.close()
    print(f"Benford chart saved to {output_path}")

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

    # 'Credit' might have NaNs
    if 'Credit' in df.columns:
        df['Credit'] = pd.to_numeric(df['Credit'], errors='coerce').fillna(0)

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

    # Benford's Analysis
    benford_columns = ['Debit', 'Credit']
    benford_results = {}

    for col in benford_columns:
        if col in df.columns:
            dist = calculate_leading_digits(df[col])
            if dist:
                plot_benford(dist, col, output_dir)
                benford_results[col] = True
            else:
                 benford_results[col] = False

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

        f.write("\n## Benford's Law Analysis\n\n")
        f.write("Benford's Law states that the leading digit `d` (d ∈ {1, ..., 9}) occurs with probability `P(d) = log10(1 + 1/d)`. Deviations from this distribution *may* indicate anomalies, though legitimate business reasons often exist.\n\n")

        for col in benford_columns:
            if benford_results.get(col):
                f.write(f"### {col} Analysis\n\n")
                f.write(f"![Benford's Law Analysis - {col}](benford_{col}.png)\n\n")

    print(f"Report generated at {report_path}")

    # Save CSV
    if bu_summary is not None:
        csv_path = os.path.join(output_dir, 'business_unit_summary.csv')
        bu_summary.to_csv(csv_path, index=False)
        print(f"CSV summary generated at {csv_path}")

if __name__ == "__main__":
    analyze_gl()

from pathlib import Path
import pandas as pd

data_dir = Path("data/raw")

for file in sorted(data_dir.glob("*.csv")):
    print("\n" + "=" * 80)
    print(f"FILE: {file.name}")

    try:
        df = pd.read_csv(file, nrows=5)
        print("\nFirst 5 rows:")
        print(df.to_string(index=False))
        
        # Read the complete file for basic metadata
        full_df = pd.read_csv(file)
        print("\nShape:", full_df.shape)
        print("Columns:", full_df.columns.tolist())

        print("\nMissing values:")
        print(full_df.isna().sum().to_string())

        print("\nDuplicate rows:", full_df.duplicated().sum())

    except Exception as e:
        print("Could not read file:", e)

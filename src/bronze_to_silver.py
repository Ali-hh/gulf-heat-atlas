import time
from pathlib import Path

import xarray as xr

# ---------- Settings ----------
MONTH = "202407"
BRONZE_DIR = Path("data/bronze")
SILVER_DIR = Path("data/silver")
KELVIN_OFFSET = 273.15


def main():
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()

    # 1. Open both Bronze files and combine them into one dataset
    ds = xr.merge([
        xr.open_dataset(BRONZE_DIR / f"era5_gcc_2t_{MONTH}.nc"),
        xr.open_dataset(BRONZE_DIR / f"era5_gcc_2d_{MONTH}.nc"),
    ])

    # 2. Grid -> table (one row per time x lat x lon, sea rows are NaN)
    df = ds.to_dataframe().reset_index()
    rows_with_sea = len(df)

    # 3. Drop sea rows
    df = df.dropna(subset=["VAR_2T", "VAR_2D"])

    # 4. Kelvin -> Celsius, with clear column names
    df["t2m_c"] = (df["VAR_2T"] - KELVIN_OFFSET).astype("float32")
    df["d2m_c"] = (df["VAR_2D"] - KELVIN_OFFSET).astype("float32")
    df = df[["time", "latitude", "longitude", "t2m_c", "d2m_c"]]

    # 5. Write Parquet
    out_path = SILVER_DIR / f"era5_gcc_{MONTH}.parquet"
    df.to_parquet(out_path, index=False, coerce_timestamps="us")
    seconds = time.perf_counter() - start

    # ---------- Checks ----------
    size_mb = out_path.stat().st_size / 1024**2
    dew_above_temp = (df["d2m_c"] > df["t2m_c"]).mean()

    print(df.head())
    print()
    print(df.dtypes)
    print()
    print(f"Rows before dropping sea: {rows_with_sea:,}")
    print(f"Rows after (land only)  : {len(df):,}")
    print(f"Expected land rows      : {744 * 5854:,}")
    print(f"Rows where dew point > temperature: {dew_above_temp:.4%}")
    print(f"{seconds:.1f} s | {size_mb:.1f} MB -> {out_path}")


if __name__ == "__main__":
    main()
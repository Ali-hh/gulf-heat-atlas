import time
from pathlib import Path

import xarray as xr

# ---------- Settings (change these, not the code below) ----------
MONTH = "202407"

RAW_DIR = Path("data/raw")
BRONZE_DIR = Path("data/bronze")
MASK_FILE = RAW_DIR / "e5.oper.invariant.128_172_lsm.ll025sc.1979010100_1979010100.nc"

LAT_NORTH, LAT_SOUTH = 33.0, 16.0
LON_WEST, LON_EAST = 34.0, 60.0
LAND_THRESHOLD = 0.5

# short name -> (code in the file name, variable name inside the file)
VARIABLES = {
    "2t": ("128_167_2t", "VAR_2T"),
    "2d": ("128_168_2d", "VAR_2D"),
}

BOX = dict(
    latitude=slice(LAT_NORTH, LAT_SOUTH),
    longitude=slice(LON_WEST, LON_EAST),
)


def load_land_mask():
    """2-D True/False grid for the GCC box: True = land."""
    mask_ds = xr.open_dataset(MASK_FILE)
    return mask_ds["LSM"].squeeze(drop=True).sel(**BOX) >= LAND_THRESHOLD


def find_raw_file(month, file_code):
    """Find the raw ERA5 file for one variable and one month."""
    pattern = f"e5.oper.an.sfc.{file_code}.ll025sc.{month}*.nc"
    matches = list(RAW_DIR.glob(pattern))
    return matches[0] if matches else None


def subset_variable(raw_path, var_name, is_land):
    """Cut one variable to the GCC box and set sea points to NaN."""
    ds = xr.open_dataset(raw_path)
    if var_name not in ds:
        raise KeyError(f"{var_name} not in {raw_path.name}. Found: {list(ds.data_vars)}")
    return ds[[var_name]].sel(**BOX).where(is_land)


def main():
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    is_land = load_land_mask()
    print(f"Land points in GCC box: {int(is_land.sum())}")

    for short_name, (file_code, var_name) in VARIABLES.items():
        raw_path = find_raw_file(MONTH, file_code)
        if raw_path is None:
            print(f"[{short_name}] raw file for {MONTH} not found in {RAW_DIR}, skipping")
            continue

        out_path = BRONZE_DIR / f"era5_gcc_{short_name}_{MONTH}.nc"

        start = time.perf_counter()
        subset = subset_variable(raw_path, var_name, is_land)
        subset.to_netcdf(out_path)
        seconds = time.perf_counter() - start

        size_mb = out_path.stat().st_size / 1024**2
        print(
            f"[{short_name}] shape {dict(subset.sizes)} | "
            f"{seconds:.1f} s | {size_mb:.1f} MB -> {out_path}"
        )


if __name__ == "__main__":
    main()
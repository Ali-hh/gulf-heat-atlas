import xarray as xr

MASK_FILE = "data/raw/e5.oper.invariant.128_172_lsm.ll025sc.1979010100_1979010100.nc"

ds = xr.open_dataset(MASK_FILE)
print(ds)
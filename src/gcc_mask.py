import xarray as xr

MASK_FILE = "data/raw/e5.oper.invariant.128_172_lsm.ll025sc.1979010100_1979010100.nc"

# GCC bounding box (degrees)
LAT_NORTH, LAT_SOUTH = 33.0, 16.0
LON_WEST, LON_EAST = 34.0, 60.0
LAND_THRESHOLD = 0.5

ds = xr.open_dataset(MASK_FILE)

# 1. Take the LSM variable and drop the size-1 time dimension
lsm = ds["LSM"].squeeze()

# 2. Cut the GCC box (latitude is north -> south, so 33 first)
gcc = lsm.sel(
    latitude=slice(LAT_NORTH, LAT_SOUTH),
    longitude=slice(LON_WEST, LON_EAST),
)

# 3. True where land, False where sea
is_land = gcc >= LAND_THRESHOLD

n_total = gcc.size
n_land = int(is_land.sum())

print("Box shape (lat, lon):", gcc.shape)
print("First / last latitude :", float(gcc.latitude[0]), "/", float(gcc.latitude[-1]))
print("First / last longitude:", float(gcc.longitude[0]), "/", float(gcc.longitude[-1]))
print("Total points:", n_total)
print("Land points :", n_land)
print(f"Land share  : {n_land / n_total:.1%}")
import xarray as xr

MASK_FILE = "data/raw/e5.oper.invariant.128_172_lsm.ll025sc.1979010100_1979010100.nc"
T2M_FILE = "data/raw/e5.oper.an.sfc.128_167_2t.ll025sc.2024070100_2024073123.nc"

LAT_NORTH, LAT_SOUTH = 33.0, 16.0
LON_WEST, LON_EAST = 34.0, 60.0
LAND_THRESHOLD = 0.5
DAY = "2024-07-01"

BOX = dict(
    latitude=slice(LAT_NORTH, LAT_SOUTH),
    longitude=slice(LON_WEST, LON_EAST),
)

# --- Land mask for the GCC box (2-D: latitude x longitude) ---
mask_ds = xr.open_dataset(MASK_FILE)
is_land = mask_ds["LSM"].squeeze(drop=True).sel(**BOX) >= LAND_THRESHOLD

# --- Temperature file ---
t_ds = xr.open_dataset(T2M_FILE)
print("Variables in file:", list(t_ds.data_vars))

t2m = t_ds["VAR_2T"]

# Cut: GCC box + one day
t2m_day = t2m.sel(**BOX).sel(time=slice(DAY, DAY))

# Keep land only (sea -> NaN)
t2m_land = t2m_day.where(is_land)

# Kelvin -> Celsius
t2m_c = t2m_land - 273.15

print("Shape (time, lat, lon):", t2m_c.shape)
print("First / last hour:", str(t2m_c.time.values[0])[:16], "/", str(t2m_c.time.values[-1])[:16])
print("Land values (non-NaN):", int(t2m_c.notnull().sum()))
print(f"Min  °C: {float(t2m_c.min()):.1f}")
print(f"Mean °C: {float(t2m_c.mean()):.1f}")
print(f"Max  °C: {float(t2m_c.max()):.1f}")
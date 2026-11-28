"""Heat-stress formulas as Spark column expressions."""
from pyspark.sql import functions as F

# ---------- Relative humidity (Magnus) ----------
MAGNUS_A = 17.62
MAGNUS_B = 243.12   # °C
E0 = 6.112          # hPa


def saturation_vp(temp_c):
    """Saturation vapour pressure (hPa) for a temperature column in °C."""
    return E0 * F.exp(MAGNUS_A * temp_c / (MAGNUS_B + temp_c))


def relative_humidity(temp_c, dew_c):
    """Relative humidity (%) from temperature and dew point columns in °C."""
    return 100 * saturation_vp(dew_c) / saturation_vp(temp_c)


# ---------- Unit conversion ----------
def c_to_f(c):
    return c * 9 / 5 + 32


def f_to_c(f):
    return (f - 32) * 5 / 9


# ---------- NWS Heat Index ----------
def heat_index_c(temp_c, rh):
    """NWS Heat Index (°C) from temperature (°C) and relative humidity (%)."""
    t = c_to_f(temp_c)

    # Step 1: simple formula
    simple = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094)

    # Step 2: full Rothfusz regression
    full = (
        -42.379
        + 2.04901523 * t
        + 10.14333127 * rh
        - 0.22475541 * t * rh
        - 0.00683783 * t * t
        - 0.05481717 * rh * rh
        + 0.00122874 * t * t * rh
        + 0.00085282 * t * rh * rh
        - 0.00000199 * t * t * rh * rh
    )

    # Step 3: corrections
    dry_adjust = F.when(
        (rh < 13) & (t >= 80) & (t <= 112),
        ((13 - rh) / 4) * F.sqrt((17 - F.abs(t - 95)) / 17),
    ).otherwise(0)

    humid_adjust = F.when(
        (rh > 85) & (t >= 80) & (t <= 87),
        ((rh - 85) / 10) * ((87 - t) / 5),
    ).otherwise(0)

    hi_f = F.when((simple + t) / 2 < 80, simple).otherwise(
        full - dry_adjust + humid_adjust
    )
    return f_to_c(hi_f)


# ---------- Wet-bulb temperature (Stull 2011) ----------
def wet_bulb_c(temp_c, rh):
    """Wet-bulb temperature (°C) from temperature (°C) and relative humidity (%)."""
    return (
        temp_c * F.atan(0.151977 * F.sqrt(rh + 8.313659))
        + F.atan(temp_c + rh)
        - F.atan(rh - 1.676331)
        + 0.00391838 * F.pow(rh, 1.5) * F.atan(0.023101 * rh)
        - 4.686035
    )
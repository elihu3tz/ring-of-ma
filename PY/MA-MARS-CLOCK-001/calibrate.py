"""Mars clock and experimental spherical transverse Mercator."""
from datetime import datetime, timezone, timedelta
import argparse
import json
import math

RADIUS_M = 3_389_500.0
SOL_RATIO = 1.0274912517  # Earth days / mean Mars sol
UNIX_JD = 2440587.5
MARS24_EPOCH_JD_TT = 2451549.5
MARS24_EPOCH_MSD = 44796.0 - 0.0009626
SITES = {
    "Airy meridian": (0.0, 0.0),  # ideal longitude/time reference, not crater center
    "Jezero / Eye of the Nile": (18.41, 77.69),  # USGS feature center
    "Olympus Mons": (18.65, 226.20),
    "Valles Marineris": (-14.01, 301.41),
    "T1 Ascraeus": (11.92, 255.92),
    "T2 Pavonis": (1.48, 247.04),
    "T3 Arsia": (-8.26, 239.91),
}


def utc_to_jd_tt(utc, tt_minus_utc_s=69.184):
    if utc.tzinfo is None:
        raise ValueError("timezone-aware timestamp required")
    return UNIX_JD + (utc.timestamp() + tt_minus_utc_s) / 86400


def jd_tt_to_msd(jd_tt):
    return (jd_tt - MARS24_EPOCH_JD_TT) / SOL_RATIO + MARS24_EPOCH_MSD


def msd_to_utc(msd, tt_minus_utc_s=69.184):
    jd_tt = (msd - MARS24_EPOCH_MSD) * SOL_RATIO + MARS24_EPOCH_JD_TT
    return datetime.fromtimestamp((jd_tt - UNIX_JD) * 86400 - tt_minus_utc_s, timezone.utc)


def split_clock(day):
    sol = math.floor(day)
    return sol, (day - sol) * 24


def local_clock(msd, lon_east_deg):
    return split_clock(msd + (lon_east_deg % 360) / 360)


def local_to_msd(sol, hour, lon_east_deg):
    if not 0 <= hour < 24:
        raise ValueError("hour outside [0,24)")
    return sol + hour / 24 - (lon_east_deg % 360) / 360


def signed_lon(lon):
    return (lon + 180) % 360 - 180


def mtm_zone(lon):
    return min(60, math.floor((signed_lon(lon) + 180) / 6) + 1)


def central_meridian(zone):
    if not isinstance(zone, int) or not 1 <= zone <= 60:
        raise ValueError("zone must be 1..60")
    return -177 + (zone - 1) * 6


def mtm_forward(lat, lon, zone=None):
    if not -90 < lat < 90:
        raise ValueError("polar points excluded")
    zone = mtm_zone(lon) if zone is None else zone
    phi = math.radians(lat)
    dl_deg = signed_lon(lon - central_meridian(zone))
    if abs(dl_deg) > 3.000000001:
        raise ValueError("longitude outside selected six-degree zone")
    dl = math.radians(dl_deg)
    x = RADIUS_M * math.atanh(math.cos(phi) * math.sin(dl))
    y = RADIUS_M * math.atan2(math.tan(phi), math.cos(dl))
    return zone, x, y


def mtm_inverse(zone, x, y):
    cm = central_meridian(zone)
    q, d = x / RADIUS_M, y / RADIUS_M
    lat = math.degrees(math.asin(math.sin(d) / math.cosh(q)))
    lon = signed_lon(cm + math.degrees(math.atan2(math.sinh(q), math.cos(d))))
    return lat, lon


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--utc", default="2026-11-29T12:00:00Z")
    parser.add_argument("--tt-minus-utc", type=float, default=69.184)
    args = parser.parse_args()
    utc = datetime.fromisoformat(args.utc.replace("Z", "+00:00"))
    msd = jd_tt_to_msd(utc_to_jd_tt(utc,args.tt_minus_utc))
    result = {"utc": utc.isoformat(), "tt_minus_utc_s":args.tt_minus_utc, "msd":msd, "mtc":split_clock(msd), "sites": {}}
    for name, (lat,lon) in SITES.items():
        sol, hour = local_clock(msd,lon)
        z,x,y = mtm_forward(lat,lon)
        result["sites"][name] = {"lat_deg":lat, "lon_east_deg":lon,"local_clock":[sol,hour],"mtm":{"zone":z,"x_m":x,"y_m":y},"recovered":{"msd":local_to_msd(sol,hour,lon),"lat_lon_signed":mtm_inverse(z,x,y)}}
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()

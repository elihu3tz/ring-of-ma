# Mars clock + MTM calibration

Local standard-library Python prototype. No physical presence or live navigation implied.

## Clock
NASA GISS Mars24 algorithm: https://www.giss.nasa.gov/tools/mars24/help/algorithm.html

MSD = (JD_TT - 2451549.5)/1.0274912517 + 44796.0 - 0.0009626.
MTC = 24 × fractional MSD. LMST = 24 × fractional (MSD + east-longitude/360).
The local calendar day is the floor of that expression; it is retained to allow inversion across midnight. Hours are Mars clock units. This is mean solar time, not apparent solar time (equation of time is not applied).

TT−UTC is configurable; default 69.184 Earth seconds assumes TAI−UTC = 37 s (valid from 2017-01-01 until the next leap second). Input timestamps with a different offset must supply the correct value. Python datetime does not parse a leap-second instant. Double precision limits UTC roundtrip precision to tens of microseconds, not physical clock accuracy.

## MTM
Proposed Mars Transverse Mercator, not an official Mars CRS. Spherical radius 3,389,500 m, k0=1, no false easting or northing, signed latitude and positive-east longitude relative to central meridian. Six-degree zones numbered from −180° eastward; central meridians −177°, −171°, ..., 177°. Poles excluded. For use across different zones first invert to areographic coordinates, not direct x/y subtraction.

For latitude φ and central-meridian difference λ:
x = R atanh(cos φ sin λ)
y = R atan2(tan φ,cos λ)
Inverse:
φ = asin(sin(y/R)/cosh(x/R))
λ = atan2(sinh(x/R),cos(y/R))

Reference radius: NASA/JPL planetary physical parameters https://ssd.jpl.nasa.gov/planets/phys_par.html (mean radius, approximate).
Projection formula reference: Snyder, Map Projections—A Working Manual, USGS Professional Paper 1395, spherical Transverse Mercator https://pubs.usgs.gov/pp/1395/report.pdf.

## Anchors
Tharsis feature-center coordinates are from the project's DOT geography record (commit 4fe9ffb70f494f919955f2ebe658324444484c62); source links:
- https://planetarynames.wr.usgs.gov/Feature/417
- https://planetarynames.wr.usgs.gov/Feature/4620
- https://planetarynames.wr.usgs.gov/Feature/394

Jezero/Eye of the Nile uses the USGS feature center (18.41° N,77.69° E): https://planetarynames.wr.usgs.gov/Feature/14300
Olympus Mons uses the polygon-based center (18.65° N,226.20° E): https://planetarynames.wr.usgs.gov/Feature/4453
Valles Marineris uses the polygon-based center (14.01° S,301.41° E, converted from 58.59° W): https://planetarynames.wr.usgs.gov/Feature/6288
Airy meridian uses longitude 0°, latitude 0° as an ideal clock/projection datum, not the actual Airy-0 crater position.

USGS feature entries for Jezero, Olympus, and Valles were checked, as was the Mars24 documented mean-time formula. Independent Mars24 output comparison remains pending.

## Reproduce

    python -m unittest -v
    python calibrate.py --utc 2026-11-29T12:00:00Z > example.json

Tests check published epoch formula, local-calendar day carry and inversion, UTC inversion, known longitude offsets, MTM inverse/forward for all sites and zone/polar boundary cases. Not a comparison against geodetic survey data. Synthetic flow is intentionally independent of this geography.

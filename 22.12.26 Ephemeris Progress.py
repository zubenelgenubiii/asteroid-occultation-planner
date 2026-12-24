import csv
import math
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from astroquery.jplhorizons import Horizons
from astroquery.gaia import Gaia
from astropy.coordinates import SkyCoord
from astropy.time import Time
import astropy.units as u

# Silence repetitive "INFO: Query finished" logs
logging.getLogger('astroquery').setLevel(logging.WARNING)
Gaia.ROW_LIMIT = 5000

auckland = {'lon': 174.7633, 'lat': -36.8485, 'elevation': 0.05}
nz_tz = ZoneInfo("Pacific/Auckland")

targets = {
    '1;': 'Ceres',
    '2;': 'Pallas',
    '3;': 'Juno',
    '4;': 'Vesta',
    '5;': 'Astraea',
    '6;': 'Hebe',
    '7;': 'Iris',
    '8;': 'Flora',
    '9;': 'Metis',
    '10;': 'Hygiea',
    '15;': 'Eunomia',
    '16;': 'Psyche',
    '18;': 'Melpomene',
    '20;': 'Massalia',
    '29;': 'Amphitrite',
    '45;': 'Eugenia',
    '52;': 'Europa',
    '87;': 'Sylvia',
    '433;': 'Eros',
    '6516;': 'Gruss'
}

min_altitude = 25.0
min_elongation = 45.0
ntp_uncertainty = 0.025
max_star_mag = 15.0
max_sep_arcsec = 10.0  # Flag approaches closer than 10 arcseconds

today_utc = datetime.now(timezone.utc).date()
start_time = f"{today_utc} 08:00"
stop_time = f"{today_utc} 17:00"

csv_rows = [[
    'ID', 'Name', 'Local_Time', 'Altitude_deg', 'Ast_Mag',
    'Speed_km_s', 'NTP_Margin_m', 'Gaia_ID', 'Star_Mag', 'Sep_arcsec'
]]

print(f"Scanning Auckland dark-sky targets ({start_time} to {stop_time} UTC)...\n")

for ast_id, name in targets.items():
    print(f"Scanning ({ast_id}) {name}...", end="\r")  # Live progress indicator

    obj = Horizons(
        id=ast_id,
        location=auckland,
        epochs={'start': start_time, 'stop': stop_time, 'step': '5m'}  # 5-min steps to catch real events
    )
    eph = obj.ephemerides(quantities='1,3,4,9,20,23', skip_daylight=True)

    # Filter valid dark-sky rows first
    dark_rows = [
        r for r in eph
        if r['EL'] >= min_altitude and r['elong'] >= min_elongation and str(r['V']) != '--'
    ]
    if not dark_rows:
        continue

    # 1. Build the asteroid's path for tonight
    ast_coords = SkyCoord(
        ra=[r['RA'] for r in dark_rows] * u.deg,
        dec=[r['DEC'] for r in dark_rows] * u.deg
    )

    # 2. Query Gaia ONCE for the whole path instead of 100+ times
    center = SkyCoord(ra=ast_coords.ra.mean(), dec=ast_coords.dec.mean())
    radius = ast_coords.separation(center).max() + (1 * u.arcmin)

    try:
        stars = Gaia.cone_search_async(center, radius=radius).get_results()
        stars = stars[stars['phot_g_mean_mag'] < max_star_mag]
    except Exception as e:
        print(f"\n[Gaia busy for {name}, skipping: {e}]")
        continue

    if len(stars) == 0:
        continue

    # 3. Cross-match all 5-minute steps locally in milliseconds
    star_coords = SkyCoord(ra=stars['ra'], dec=stars['dec'], unit=u.deg)
    idx, sep2d, _ = ast_coords.match_to_catalog_sky(star_coords)

    valid_rows = []
    for i, row in enumerate(dark_rows):
        sep_arcsec = sep2d[i].arcsec
        if sep_arcsec <= max_sep_arcsec:
            closest = stars[idx[i]]
            gaia_id = closest['source_id']
            star_mag = f"{closest['phot_g_mean_mag']:.1f}"

            t_utc = Time(row['datetime_jd'], format='jd', scale='utc')
            nzdt_str = t_utc.to_datetime(timezone=nz_tz).strftime('%Y-%b-%d %H:%M %Z')

            ang_rate = math.hypot(row['RA_rate'], row['DEC_rate'])
            ang_rate_rad_s = (ang_rate * u.arcsec / u.hour).to(u.rad / u.s).value
            distance_km = (row['delta'] * u.au).to(u.km).value
            speed_km_s = ang_rate_rad_s * distance_km
            ntp_margin_m = speed_km_s * ntp_uncertainty * 1000
            mag_clean = f"{float(row['V']):.1f}"

            valid_rows.append(
                f"  Local: {nzdt_str:<22} | "
                f"Alt: {row['EL']:>5.1f}° | "
                f"AstMag: {mag_clean:>4} | "
                f"Star: {star_mag:>4} mag ({sep_arcsec:>4.1f}\" away) | "
                f"NTP: ± {ntp_margin_m:>3.0f} m | "
                f"Gaia ID: {gaia_id}"
            )

            csv_rows.append([
                ast_id, name, nzdt_str, round(row['EL'], 1), mag_clean,
                round(speed_km_s, 2), round(ntp_margin_m), gaia_id, star_mag, round(sep_arcsec, 1)
            ])

    if valid_rows:
        print(f"=== ({ast_id}) {name} ===                    ")
        for line in valid_rows:
            print(line)
        print()

with open('observing_plan.csv', mode='w', newline='') as f:
    csv.writer(f).writerows(csv_rows)

print("Done! Saved to observing_plan.csv!                    ")

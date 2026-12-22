import csv  # this loads Python's built-in tool for saving data into spreadsheets.
import math  # this loads math functions, like hypotenuse, to calculate speed.
from datetime import datetime, timezone, timedelta  # this loads clock and calendar tools to find today's date.
from zoneinfo import ZoneInfo  # this loads world timezone rules to convert UTC to local NZ time.
from astroquery.jplhorizons import Horizons  # this loads the NASA JPL tool that fetches asteroid positions.
from astropy.time import Time  # this loads astronomical time tools to read Julian Dates.
import astropy.units as u  # this loads physical units (AU, km, arcsec) for safe unit conversions.

auckland = {'lon': 174.7633, 'lat': -36.8485, 'elevation': 0.05}  # this sets your observing coordinates (East lon, lat, height in km).
nz_tz = ZoneInfo("Pacific/Auckland")  # this sets your local New Zealand timezone.

# this creates a dictionary pairing each asteroid's NASA ID number with its name.
# make sure to use semicolons [;] to access minor planets, as per JPL formatting. 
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

min_altitude = 25.0      # this sets the minimum height (degrees) above the horizon for a clear view.
min_elongation = 45.0    # this sets the minimum angle (degrees) away from the Sun to avoid twilight glare.
ntp_uncertainty = 0.025  # this is your laptop's typical internet clock jitter (25 milliseconds).

# this automatically calculates tonight's UTC observing window.
today_utc = datetime.now(timezone.utc).date()  # this grabs today's UTC date from your computer's clock.
start_time = f"{today_utc} 08:00"  # this sets start time to 08:00 UTC (9:00 PM NZDT tonight).
stop_time = f"{today_utc} 17:00"  # this sets end time to 17:00 UTC tomorrow (6:00 AM NZDT).

# this creates a list to hold your spreadsheet rows, starting with the column titles.
csv_rows = [['ID', 'Name', 'Local_Time', 'Altitude_deg', 'Mag', 'Speed_km_s', 'NTP_Margin_m']]

print(f"Scanning Auckland dark-sky targets ({start_time} to {stop_time} UTC)...\n")  # Prints a startup message.

for ast_id, name in targets.items():  # this loops through each asteroid in your dictionary one by one.
    obj = Horizons(  # this prepares a query to NASA JPL for this specific asteroid.
        id=ast_id,  # this passes the asteroid's NASA ID number.
        location=auckland,  # this passes your Auckland coordinates.
        epochs={'start': start_time, 'stop': stop_time, 'step': '1h'}  # this asks for hourly positions across tonight.
    )

    # this fetches the data table from NASA (3=Rates, 4=Az/El, 9=Mag, 20=Distance, 23=Elongation).
    eph = obj.ephemerides(quantities='3,4,9,20,23', skip_daylight=True)  # this automatically skips daytime hours.
    valid_rows = []  # this creates an empty list to store good observing hours for this asteroid.
    
    for row in eph:  # this loops through each hourly timestamp returned by NASA.
        mag_str = str(row['V'])  # this converts the visual brightness value into plain text to check it safely.
        
        # this keeps only rows that are high enough, far enough from the Sun, and have a valid brightness.
        if row['EL'] >= min_altitude and row['elong'] >= min_elongation and mag_str != '--':
            t_utc = Time(row['datetime_jd'], format='jd', scale='utc')  # this reads NASA's Julian Date timestamp in UTC.
            nzdt_str = t_utc.to_datetime(timezone=nz_tz).strftime('%Y-%b-%d %H:%M %Z')  # this converts UTC to local NZDT text.

            ang_rate = math.hypot(row['RA_rate'], row['DEC_rate'])  # this combines RA and Dec movement into total sky speed (arcsec/hr).
            ang_rate_rad_s = (ang_rate * u.arcsec / u.hour).to(u.rad / u.s).value  # this converts sky speed to radians per second.
            distance_km = (row['delta'] * u.au).to(u.km).value  # this converts the asteroid's distance from AU to kilometres.
            speed_km_s = ang_rate_rad_s * distance_km  # this multiplies angular speed by distance to get shadow speed in km/s.
            ntp_margin_m = speed_km_s * ntp_uncertainty * 1000  # this calculates how many meters the shadow moves during 25 ms clock jitter.

            mag_clean = f"{float(mag_str):.1f}"  # this formats the brightness number cleanly to 1 decimal place.
            
            valid_rows.append(  # this adds a neatly aligned text line to your display list.
                f"  Local: {nzdt_str:<22} | "  # this prints local NZDT time padded to 22 spaces.
                f"Alt: {row['EL']:>5.1f}° | "  # this prints altitude rounded to 1 decimal place.
                f"Mag: {mag_clean:>4} | "  # this prints brightness aligned to 4 spaces.
                f"Speed: {speed_km_s:>5.2f} km/s | "  # this prints shadow speed rounded to 2 decimal places.
                f"NTP: ± {ntp_margin_m:>3.0f} m"  # this prints your NTP error margin in whole metres.
            )
            
            # this saves this exact row's numbers into your spreadsheet list.
            csv_rows.append([ast_id, name, nzdt_str, round(row['EL'], 1), mag_clean, round(speed_km_s, 2), round(ntp_margin_m)])

    # this only prints the asteroid header if it actually has at least one observable window tonight.
    if valid_rows:  # this checks if the list is not empty.
        print(f"=== ({ast_id}) {name} ===")  # this prints the asteroid's ID and name as a title.
        for line in valid_rows:  # this loops through each saved text line.
            print(line)  # this prints the formatted row to the screen.
        print()  # this prints a blank line for spacing before the next asteroid.

# this writes all saved spreadsheet rows into a real CSV file at the very end.
with open('observing_plan.csv', mode='w', newline='') as f:  # this creates (or overwrites) observing_plan.csv in your folder.
    csv.writer(f).writerows(csv_rows)  # this dumps all rows from csv_rows into the file at once.

print("Saved to observing_plan.csv!")  # this prints a final confirmation message.

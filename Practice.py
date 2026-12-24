### KEY SKILLS PRACTICE ###

# 1. Using list comprehension to keep only bright, high-altitude asteroids, referencing dictionary mock_rows.

mock_rows = [
    {'name': 'Ceres', 'EL': 42.5, 'V': '8.2'},
    {'name': 'Vesta', 'EL': 18.0, 'V': '7.1'},
    {'name': 'Gruss', 'EL': 31.2, 'V': '--'},
    {'name': 'Pallas', 'EL': 55.0, 'V': '9.4'},
]

good_targets = [r for r in mock_rows if r['EL'] >= 25.0 and r['V'] != '--']
for target in good_targets:
    print(target['name'], target['EL']) # using key access

# 2. Converting rates to different units and calculating apparent asteroid speed in km/s using astropy.units and math.hypot. 

import math
import astropy.units as u
ra_rate = 32.5     # arcseconds per hour
dec_rate = -14.2   # arcseconds per hour
distance_au = 1.85 # AU
ang_rate = math.hypot(ra_rate, dec_rate)
ang_rate_rad_s = (ang_rate * u.arcsec / u.hour).to(u.rad/u.s).value
distance_km = (distance_au * u.au).to(u.km).value 
speed_km_s = ang_rate_rad_s * distance_km
print(f"Asteroid speed: {speed_km_s:.2f} km/s")
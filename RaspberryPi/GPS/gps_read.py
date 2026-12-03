import gps
import time

# Initialiser GPS-sessionen
session = gps.gps(mode=gps.WATCH_ENABLE)

print("Søger efter GPS-data... (Tryk Ctrl+C for at stoppe)")

try:
    while True:
        report = session.next()
        
        # TPV (Time Position Velocity) indeholder lokationsdata
        if report['class'] == 'TPV':
            lat = getattr(report, 'lat', None)
            lon = getattr(report, 'lon', None)
            
            if lat and lon:
                print(f"Lat: {lat}, Lon: {lon}")
        
        time.sleep(1)

except KeyError:
    # Håndterer tilfælde hvor 'class' ikke findes i rapporten
    pass
except KeyboardInterrupt:
    print("\nProgrammet blev stoppet af brugeren.")
    quit()
except StopIteration:
    print("GPSD stoppede med at sende data.")

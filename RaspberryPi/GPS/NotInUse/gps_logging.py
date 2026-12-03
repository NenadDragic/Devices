import gps
import time
import math
import os
import csv
from datetime import datetime

# --- KONFIGURATION ---
DATA_DIR = "/home/admina/GPS"                  # data folder (not in Git)
BASE_DIR = os.path.join(DATA_DIR, "logs")
CRASH_LOG = os.path.join(DATA_DIR, "crash_log.txt")
DEFAULT_LAT = 56.078441667
DEFAULT_LON = 12.445576667
SPOOFING_THRESHOLD_METERS = 500 
CSV_INTERVAL = 1          
MD_INTERVAL = 3600        
MAX_MD_ROWS = 500  # Max antal målinger i Markdown-tabellen

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def get_paths():
    date_str = datetime.now().strftime('%Y-%m-%d')
    return {
        "csv": os.path.join(BASE_DIR, "csv", f"GPS_Data_{date_str}.csv"),
        "md": os.path.join(BASE_DIR, "markdown", "GPS_Status_Rapport.md")
    }

def init_files():
    paths = get_paths()
    os.makedirs(os.path.join(BASE_DIR, "csv"), exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "markdown"), exist_ok=True)
    
    if not os.path.exists(paths["csv"]):
        with open(paths["csv"], "w", newline='', encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "Latitude", "Longitude", "Dist_to_Default", "Status"])
            
    if not os.path.exists(paths["md"]):
        with open(paths["md"], "w", encoding="utf-8") as f:
            f.write("# Live GPS Overvågningsrapport\n\n")
            f.write(f"**Reference Punkt:** `{DEFAULT_LAT}, {DEFAULT_LON}` (Hornbæk)\n\n")
            f.write("## Definitioner og Parametre\n")
            f.write("- **GPS Jamming:** Detekteres via tab af satellit-fix eller kritisk lav signalstyrke.\n")
            f.write("- **GPS Spoofing:** Detekteres ved fysisk umulige spring i position (>500m/s).\n")
            f.write(f"- **Logning:** CSV logger alt per sekund. Markdown viser de seneste {MAX_MD_ROWS} hændelser.\n\n")
            f.write("## Hændelseslog (Nyeste øverst)\n")
            f.write("| Dato og Tid | Latitude | Longitude | Afvigelse | Status |\n")
            f.write("| :--- | :--- | :--- | :--- | :--- |\n")

def log_to_csv(lat, lon, dist, status):
    path = get_paths()["csv"]
    try:
        with open(path, "a", newline='', encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now().strftime('%Y-%m-%d %H:%M:%S'), lat, lon, f"{dist:.2f}", status])
    except Exception as e:
        pass

def log_to_markdown(lat, lon, dist, status, is_event=False):
    path = get_paths()["md"]
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    is_diff = abs(lat - DEFAULT_LAT) > 1e-7 or abs(lon - DEFAULT_LON) > 1e-7
    lat_str = f"**{lat:.8f}**" if is_diff and lat != 0 else f"{lat:.8f}"
    lon_str = f"**{lon:.8f}**" if is_diff and lon != 0 else f"{lon:.8f}"
    status_fmt = f"**{status}**" if is_event else status
    
    new_line = f"| {now_str} | {lat_str} | {lon_str} | {dist:.2f}m | {status_fmt} |\n"
    
    try:
        if not os.path.exists(path): init_files()
        
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        # Find start på tabeldata (linjen efter | :--- |)
        header_idx = -1
        for i, line in enumerate(lines):
            if "| :--- |" in line:
                header_idx = i
                break
        
        if header_idx != -1:
            # Indsæt ny måling øverst i tabellen
            lines.insert(header_idx + 1, new_line)
            
            # Tjek om vi har overskredet MAX_MD_ROWS
            # Tabellen starter efter header_idx + 1. 
            data_start = header_idx + 1
            current_rows = len(lines) - data_start
            
            if current_rows > MAX_MD_ROWS:
                lines = lines[:data_start + MAX_MD_ROWS] # Behold kun de øverste 500 rækker
                
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(lines)
    except Exception as e:
        with open(CRASH_LOG, "a") as err_f:
            err_f.write(f"MD Error: {str(e)}\n")

# --- HOVEDPROGRAM ---
session = gps.gps(mode=gps.WATCH_ENABLE)
last_lat, last_lon = None, None
last_csv_time = 0
last_md_time = 0
first_run = True

init_files()

try:
    while True:
        report = session.next()
        current_time = time.time()
        
        if report['class'] == 'TPV':
            lat = getattr(report, 'lat', 0.0)
            lon = getattr(report, 'lon', 0.0)
            dist_to_def = haversine(DEFAULT_LAT, DEFAULT_LON, lat, lon)
            
            # 1. CSV Log (Hvert sekund - ny fil hver dag)
            if current_time - last_csv_time >= CSV_INTERVAL:
                log_to_csv(lat, lon, dist_to_def, "OK")
                last_csv_time = current_time

            # 2. Hændelse detektering
            is_event = False
            status = "OK"
            if last_lat is not None and lat != 0:
                if haversine(last_lat, last_lon, lat, lon) > SPOOFING_THRESHOLD_METERS:
                    status = "⚠️ ALARM: SPOOFING"
                    is_event = True

            # 3. Markdown Log (Time-basis eller hændelse)
            if first_run or is_event or (current_time - last_md_time >= MD_INTERVAL):
                log_to_markdown(lat, lon, dist_to_def, "System Start" if first_run else status, is_event or first_run)
                last_md_time = current_time
                first_run = False

            last_lat, last_lon = lat, lon

        if report['class'] == 'SKY':
            sats = getattr(report, 'satellites', [])
            if len(sats) < 3 and not first_run:
                log_to_markdown(0, 0, 0, "📡 ADVARSEL: Jamming mistænkt", True)
                log_to_csv(0, 0, 0, "JAMMING_WARNING")

        time.sleep(0.1)

except Exception as e:
    with open(CRASH_LOG, "a") as f:
        f.write(f"{datetime.now()}: {str(e)}\n")

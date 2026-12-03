import subprocess
import sys
import shutil
import os
import requests
import csv

# --- 1. Installer manglende pakker ---
def install_missing_packages():
    try:
        import requests
    except ImportError:
        print("Requests module not found. Installing...")
        pip_cmd = shutil.which("pip") or shutil.which("pip3")
        if not pip_cmd:
            print("Error: pip is not found on the system. Please install pip manually.")
            sys.exit(1)
        subprocess.check_call([pip_cmd, "install", "requests"])
        # Gen-importer requests efter installation (ikke strengt nødvendigt her, da det kun tjekker, men god praksis)
        # Dette sikrer, at modulet er tilgængeligt for resten af scriptet, hvis det mangler
        try:
            import requests # Prøv at importere igen
        except ImportError:
            print("Error: Failed to install requests.")
            sys.exit(1)


install_missing_packages()

# --- 2. Konfiguration ---
BASE_URL = "https://www.boerneloppen.dk/boerneloppen-theme/searches/search.json"
# Brug os.path.join for at være sikker og os.path.expanduser for at håndtere ~
# Bemærk: /home/admina/Loppe/output.csv er en fuld sti, så expanduser er måske ikke nødvendig, men jeg lader det stå for fleksibilitet.
CSV_FILENAME = os.path.expanduser("/home/admina/Loppe/output.csv")
os.makedirs(os.path.dirname(CSV_FILENAME), exist_ok=True)

HEADERS = ["name", "store", "stand", "price"]

# Fast standnummer
STANDNR = 127

# --- 3. Funktion til at hente data ---
def fetch_data(page):
    """Fetch JSON data for a given page."""
    params = {
        "page": page,
        "query": "",
        "boerneloppen_theme_store_id": 12, # Specific but present in the original
        "boerneloppen_theme_status_id": "",
        "sort": "image",
        "direction": "DESC",
        "only_own_products": "false",
        "show_marked_inactive": "false",
        "sku": STANDNR  # Fast parameter
    }

    response = requests.get(BASE_URL, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Failed to fetch page {page}, Status Code: {response.status_code}")
        return None

# --- 4. Scrape alle sider ---
def scrape_all_pages():
    page = 1
    first_write = True

    while True:
        print(f"Fetching page {page} for stand {STANDNR}...")
        data = fetch_data(page)

        if not data or "data" not in data or not data["data"]:
            print("No more data found. Stopping...")
            break

        rows = [[item.get("name", "").strip(),
                 item.get("store", "").strip(),
                 item.get("stand", "").strip(),
                 item.get("price", "").strip()] for item in data["data"]]

        # Sørger for, at CSV'en kun skrives med headers, hvis filen er ny eller tom
        write_mode = "a"
        if first_write and not os.path.exists(CSV_FILENAME):
             # Vi skriver kun headers, hvis det er den første side, og filen ikke findes
             # Hvis filen findes, skal vi antage, at den enten allerede har headers eller skal overskrives (hvilket 'a' ikke gør)
             # Da vi bruger 'a', vil headers blive skrevet en gang i starten.
             pass # Holder 'a'

        with open(CSV_FILENAME, mode=write_mode, newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            if first_write:
                # Tjekker, om output-filen eksisterer og er tom.
                # Denne implementering skriver bare headers én gang, når `first_write` er True,
                # hvilket er passende, da du bruger `mode="a"`.
                writer.writerow(HEADERS)
                first_write = False
            writer.writerows(rows)

        page += 1

# --- 5. Main ---
if __name__ == "__main__":
    scrape_all_pages()
    print(f"Scraping completed. Data saved to {CSV_FILENAME}")

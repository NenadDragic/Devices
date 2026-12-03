import os
import csv
# locale-modulet er ikke længere nødvendigt for formatering

def process_file(filename, target_stand):
    """
    Behandler en CSV-fil, ignorerer headeren og beregner den samlede pris 
    for en bestemt stand. Priser i dansk format ('XX,YY kr.') behandles korrekt.
    """
    total_price = 0.0
    line_count = 0

    try:
        with open(filename, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            
            # SPRING HEADER-LINJEN OVER
            try:
                next(reader) 
            except StopIteration:
                return 0.0, 0

            for fields in reader:
                if len(fields) >= 4:
                    stand_str = fields[2].strip()
                    price_str = fields[3].strip()

                    # --- Pris-parsing ---
                    # 1. Fjern " kr.", whitespace og evt. anførselstegn
                    price_str = price_str.replace(' kr.', '').strip().replace('"', '')

                    # 2. VIGTIGT: Fjern tusindtals-separator (punktum) FØRst
                    price_str = price_str.replace('.', '')

                    # 3. Erstat decimal-komma med punktum
                    price_str = price_str.replace(',', '.')
                    try:
                        price = float(price_str)
                    except ValueError:
                        print(f"Fejl: Kunne ikke konvertere pris til tal: {price_str} i filen {filename}")
                        continue
                    
                    # --- Stand-check ---
                    if stand_str.isdigit():
                        stand = int(stand_str)
                    else:
                        print(f"Fejl: Stand er ikke et tal: {stand_str} i filen {filename}")
                        continue

                    # Tjek om standen matcher den søgte stand
                    if stand == target_stand:
                        line_count += 1
                        total_price += price
                else:
                    print(f"Fejl: Linje har ikke nok felter: {fields} i filen {filename}")

    except FileNotFoundError:
        print(f"Fejl: Filen blev ikke fundet: {filename}")
        return 0.0, 0
    except Exception as e:
        print(f"En uventet fejl opstod under behandling af {filename}: {e}")
        return 0.0, 0

    return total_price, line_count

# --- Funktion til platformsuafhængig dansk valutaformatering ---
def format_currency_da(amount):
    """
    Formaterer et float-tal til dansk standard (f.eks. 12.345,67).
    """
    # 1. Formater med standard engelsk tusindtalsseparator (komma) og 2 decimaler
    s = f"{amount:,.2f}"
    
    # 2. Erstat de engelske tegn for at opnå dansk format:
    # Midlertidigt bytte det engelske tusindtalskomma med 'X'
    s = s.replace(",", "X")
    # Konverter det engelske decimalpunktum til dansk decimal-komma
    s = s.replace(".", ",")
    # Konverter 'X' (det oprindelige tusindtalskomma) til dansk tusindtalspunktum
    return s.replace("X", ".")


def process_folder(folder_path, target_stand):
    """
    Finder og behandler alle .csv-filer i en mappe og viser status 
    med korrekt dansk valutaformatering uden brug af locale.
    """
    # Find alle .csv filer i mappen
    try:
        csv_files = [f for f in os.listdir(folder_path) if f.endswith('.csv')]
    except FileNotFoundError:
        print(f"Fejl: Mappen blev ikke fundet: {folder_path}")
        return
    except Exception as e:
        print(f"En uventet fejl opstod under læsning af mappen: {e}")
        return

    if not csv_files:
        print(f"Ingen .csv-filer fundet i mappen: {folder_path}")
        return

    # Sorter filer efter ændringstid (nyeste først)
    csv_files.sort(key=lambda f: os.path.getmtime(os.path.join(folder_path, f)), reverse=True)

    print(f"Behandler {len(csv_files)} .csv-filer i mappen: {folder_path}")

    # Behandl hver fil og vis status
    for csv_file in csv_files:
        file_path = os.path.join(folder_path, csv_file)
        total_price, line_count = process_file(file_path, target_stand)
        
        # Brug den platformsuafhængige formatering
        formatted_price = format_currency_da(total_price)
        
        print(f"Status for {csv_file}: Antal fundet: {line_count} | Total beløb: {formatted_price} kr.")

# --- Eksempel på brug ---

# Erstat med stien til mappen, der indeholder .csv-filer
folder_path = '/home/admina/Loppe' 
# Standnummeret, du vil søge efter
target_stand = 127

process_folder(folder_path, target_stand)

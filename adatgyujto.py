import os
import csv
import sys
import subprocess
import requests
from datetime import datetime

# Automatikus BeautifulSoup4 telepítés, ha hiányozna a környezetből
try:
    from bs4 import BeautifulSoup
except ModuleNotFoundError:
    print("BeautifulSoup4 nem található, automatikus telepítés...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "beautifulsoup4"])
    from bs4 import BeautifulSoup

# Időpontok meghatározása
ma = datetime.now()
honap_neve = ma.strftime("%Y-%m")
mai_nap = str(ma.day)
csv_fajlnev = f"{honap_neve}.csv"

url = "https://kovizig.hu"
print(f"Adatok letöltése: {url}")

try:
    # 1. HTML letöltése és feldolgozása BeautifulSoup-pal
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Megkeressük a táblázat összes sorát
    rows = soup.find_all('tr')
    
    uj_adatok = {}
    nem_kivant = ['Állomás neve', 'Csapadék', 'nan', 'Címünk:', 'Telefon:', 'Körös-vidéki', 'Napi hidrometeorológiai']
    
    for row in rows:
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        if len(cols) >= 4:
            telepules = cols[0]
            csapadek = cols[3] # 24 órás csapadék oszlop
            
            # Szűrések alkalmazása
            if (telepules and 
                not any(szoveg in telepules for szoveg in nem_kivant) and 
                not any(szoveg in telepules for szoveg in ['Központi', 'Városház', 'Igazgatóság'])):
                uj_adatok[telepules] = csapadek

    # 2. Meglévő CSV beolvasása (ha létezik)
    matricak = {}
    fejlec = ['Település']
    
    if os.path.exists(csv_fajlnev):
        with open(csv_fajlnev, mode='r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            regi_fejlec = next(reader, None)
            if regi_fejlec:
                fejlec = regi_fejlec
                for row in reader:
                    if row:
                        matricak[row[0]] = row[1:]
                        
        # Ha a mai nap még nincs a fejlécben, hozzáadjuk
        if mai_nap not in fejlec:
            fejlec.append(mai_nap)
            # Minden meglévő sor végére teszünk egy üres értéket az új napnak
            for t in matricak:
                matricak[t].append('')
    else:
        fejlec.append(mai_nap)

    # Mai nap oszlopindexének meghatározása a fejlécben
    mai_index = fejlec.index(mai_nap) - 1

    # Frissítjük a meglévő és az új adatokat a szótárban
    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            # Új település esetén feltöltjük üres értékekkel a korábbi napokat
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    # 3. Mentés új vagy frissített CSV fájlba
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(fejlec)
        for telepules, adatsor in sorted(matricak.items()):
            writer.writerow([telepules] + adatsor)

    print("Sikeres mentés és fájlfrissítés!")

except Exception as e:
    print(f"Hiba történt: {e}")
    exit(1)

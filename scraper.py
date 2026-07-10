import os
import csv
import sys
import subprocess
import requests
import urllib3
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    from bs4 import BeautifulSoup
except ModuleNotFoundError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "beautifulsoup4"])
    from bs4 import BeautifulSoup

ma = datetime.now()
honap_neve = ma.strftime("%Y-%m")
mai_nap = str(ma.day)
csv_fajlnev = f"{honap_neve}.csv"

url = "https://kovizig.hu"
print(f"Adatok letöltése: {url}")

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    
    rows = soup.find_all('tr')
    uj_adatok = {}
    
    for row in rows:
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        
        if len(cols) >= 2 and cols[0]:
            telepules = cols[0]
            csapadek = cols[3] if len(cols) >= 4 else cols[-1]
            
            # 0.0 vagy 0 értékek lecserélése egyetlen pontra (.)
            if csapadek == '0.0' or csapadek == '0':
                csapadek = '.'
            
            # Kiszűrjük a fejléceket ÉS a felesleges "nappal/este" vagy "nappal / este" sort is
            kihagyando_szovegek = ['Állomás neve', 'Címünk:', 'Telefon:', 'Napi hidrometeorológiai', 'nappal', 'este']
            if not any(szoveg in telepules.lower() for szoveg in kihagyando_szovegek):
                uj_adatok[telepules] = csapadek

    # Meglévő adatok betöltése
    matricak = {}
    fejlec = ['Település']
    
    if os.path.exists(csv_fajlnev):
        with open(csv_fajlnev, mode='r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            regi_fejlec = next(reader, None)
            if regi_fejlec:
                fejlec = regi_fejlec
                for r in reader:
                    if r:
                        matricak[r[0]] = r[1:]
                        
        if mai_nap not in fejlec:
            fejlec.append(mai_nap)
            for t in matricak:
                matricak[t].append('')
    else:
        fejlec.append(mai_nap)

    mai_index = fejlec.index(mai_nap) - 1

    # Adatok összefésülése az eredeti sorrend megtartásával
    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    # Mentés CSV fájlba (eredeti sorrendben, sorted NÉLKÜL)
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(fejlec)
        for telepules, adatsor in matricak.items():
            writer.writerow([telepules] + adatsor)

    print(f"Sikeres mentés! Feldolgozott állomások száma: {len(uj_adatok)}")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

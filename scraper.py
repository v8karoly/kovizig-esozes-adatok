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

url = "https://intranet.kovizig.hu/napi_hidrometeorologiai_adatok.php"
print(f"Adatok letöltése: {url}")

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    
    rows = soup.find_all('tr')
    uj_adatok = {}
    
    for row in rows:
        # Összegyűjtjük a sor celláit
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        
        # A valódi adatsorok a KÖVIZIG-nél mindig hosszúak (11 oszlopból állnak)
        # Ezzel automatikusan kiszűrjük a rövid felesleges sorokat, mint a nappal/este
        if len(cols) >= 4:
            telepules = cols[0]
            csapadek = cols[2] # A 24 óra alatt leesett csapadék a 3. oszlop (0-tól számolva a 2-es index)
            
            # Csak akkor foglalkozunk vele, ha nem a fejléc szövege és nem üres
            if telepules and telepules != 'Állomás neve' and 'Napi hidrometeorológiai' not in telepules:
                
                # Ha a csapadék értéke 0, 0.0 vagy üres, akkor egy pontot (.) teszünk be
                if csapadek in ['0', '0.0', '0,0', '']:
                    csapadek = '.'
                
                uj_adatok[telepules] = csapadek

    # Meglévő CSV adatok beolvasása (ha már van ilyen fájl)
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

    # Új adatok hozzáadása (megtartva a weboldal EREDETI sorrendjét)
    # Ha teljesen új a CSV, akkor a weboldal sorrendjében épül fel a szótár
    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    # Mentés CSV fájlba (Szigorúan az EREDETI sorrendben, rendezés nélkül)
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(fejlec)
        
        # Ha a fájl már létezett, a meglévő kulcsok sorrendjében írunk.
        # Ha új, akkor az uj_adatok (azaz a weboldal) sorrendjét követjük.
        sorrend = list(matricak.keys()) if os.path.exists(csv_fajlnev) else list(uj_adatok.keys())
        
        for telepules in sorrend:
            if telepules in matricak:
                writer.writerow([telepules] + matricak[telepules])

    print(f"Sikeres mentés! Feldolgozott állomások száma: {len(uj_adatok)}")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

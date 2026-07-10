import os
import csv
import sys
import subprocess
import requests
import urllib3
from datetime import datetime

# Letiltjuk az SSL figyelmeztetések kiírását, hogy tiszta legyen a naplónk
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Ha hiányzik a bs4, a Python itt helyben telepíti
try:
    from bs4 import BeautifulSoup
except ModuleNotFoundError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "beautifulsoup4"])
    from bs4 import BeautifulSoup

ma = datetime.now()
honap_neve = ma.strftime("%Y-%m")
mai_nap = str(ma.day)
csv_fajlnev = f"{honap_neve}.csv"

# Pontos teljes intranet URL használata
url = "https://kovizig.hu"
print(f"Adatok letöltése: {url}")

try:
    # A verify=False kikapcsolja a szigorú SSL igazolás-ellenőrzést
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    
    rows = soup.find_all('tr')
    uj_adatok = {}
    nem_kivant = ['Állomás neve', 'Csapadék', 'nan', 'Címünk:', 'Telefon:', 'Körös-vidéki', 'Napi hidrometeorológiai']
    
    for row in rows:
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        if len(cols) >= 4:
            telepules = cols[0]
            csapadek = cols[3]
            
            if (telepules and 
                not any(szoveg in telepules for szoveg in nem_kivant) and 
                not any(szoveg in telepules for szoveg in ['Központi', 'Városház', 'Igazgatóság'])):
                uj_adatok[telepules] = csapadek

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

    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(fejlec)
        for telepules, adatsor in sorted(matricak.items()):
            writer.writerow([telepules] + adatsor)

    print("Sikeres mentés!")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

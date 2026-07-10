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
        # Összegyűjtjük a sorban lévő összes cellát (td és th elemeket is)
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        
        # Ha a sor üres, vagy kevesebb mint 4 elem van benne, átugorjuk
        if len(cols) < 4:
            continue
            
        telepules = cols[0]
        # A 24 óra alatt leesett csapadék a 4. oszlopban van (3-as index)
        csapadek_nyers = cols[3]
        
        # Szigorú szűrés a felesleges technikai sorok és fejlécek kiszűrésére
        szoveg_kisbetu = telepules.lower()
        kihagyando = ['állomás neve', 'napi hidrometeorológiai', 'nappal', 'éjszaka', '24 óra', 'címünk:', 'telefon:', 'leválogatott']
        
        if telepules and not any(szzo in szoveg_kisbetu for szzo in kihagyando):
            
            # Formázzuk a csapadék adatot a kérésed szerint
            if csapadek_nyers in ['0', '0.0', '0,0']:
                csapadek_vegleges = '.'
            elif csapadek_nyers == '':
                csapadek_vegleges = ''
            else:
                csapadek_vegleges = csapadek_nyers
            
            uj_adatok[telepules] = csapadek_vegleges

    # Meglévő CSV adatok beolvasása (ha már létezik a havi fájl)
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

    # Új napi adatok hozzáadása (megtartva a weboldal EREDETI sorrendjét)
    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    # Mentés CSV fájlba (Szigorúan az EREDETI sorrendben, rendezés nélkül)
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(fejlec)
        
        # Ha a fájl már létezett, a korábbi sorrendet tartjuk meg.
        # Ha teljesen új, akkor a weboldal aktuális sorrendjét követjük.
        sorrend = list(matricak.keys()) if os.path.exists(csv_fajlnev) else list(uj_adatok.keys())
        
        for telepules in sorrend:
            if telepules in matricak:
                writer.writerow([telepules] + matricak[telepules])

    print(f"Sikeres mentés! Feldolgozott állomások száma: {len(uj_adatok)}")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

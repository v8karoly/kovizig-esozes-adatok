import os
import re
import csv
import requests
import urllib3
from datetime import datetime
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 1. Magyar idő szerinti ellenőrzés: 08:00 előtt ne fusson
magyar_ido = datetime.now(ZoneInfo("Europe/Budapest"))
if magyar_ido.hour < 8:
    print(f"Még túl korán van ({magyar_ido.strftime('%H:%M')}), futás kihagyva.")
    exit(0)

url = "https://intranet.kovizig.hu/napi_hidrometeorologiai_adatok.php"
print(f"Adatok letöltése: {url}")

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    # 2. A valódi dátum kiolvasása a weboldalról ("Leválogatott időpont: 2026.12.10.")
    szoveg = soup.get_text()
    datum_talalat = re.search(r"Leválogatott időpont:\s*(\d{4})\.(\d{2})\.(\d{2})\.", szoveg)

    if datum_talalat:
        ev, honap, nap = datum_talalat.groups()
        honap_neve = f"{ev}-{honap}"
        mai_nap = str(int(nap))  # pl. "09" helyett "9"
    else:
        print("Nem található a leválogatott időpont az oldalon (még nincs frissítve?).")
        exit(0)

    csv_fajlnev = f"{honap_neve}.csv"

    # 3. Ellenőrzés: ha ez a nap már létezik a CSV-ben, kilépünk (elkerüljük az esti duplázást)
    matricak = {}
    fejlec = ['Település']
    fajl_letezett = os.path.exists(csv_fajlnev)

    if fajl_letezett:
        with open(csv_fajlnev, mode='r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            regi_fejlec = next(reader, None)
            if regi_fejlec:
                fejlec = regi_fejlec
                if mai_nap in fejlec:
                    print(f"A(z) {honap_neve}-{mai_nap} napi adat már mentve van. Nincs teendő.")
                    exit(0)
                for r in reader:
                    if r:
                        matricak[r[0]] = r[1:]

    # 4. Adatok feldolgozása
    rows = soup.find_all('tr')
    uj_adatok = {}

    for row in rows:
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        if len(cols) < 4:
            continue

        telepules = cols[0]
        csapadek_nyers = cols[3]

        szoveg_kisbetu = telepules.lower()
        kihagyando = ['állomás neve', 'napi hidrometeorológiai', 'nappal', 'éjszaka', '24 óra', 'címünk:', 'telefon:', 'leválogatott']

        if telepules and not any(szo in szoveg_kisbetu for szo in kihagyando):
            if csapadek_nyers in ['0', '0.0', '0,0']:
                csapadek_vegleges = '.'
            elif csapadek_nyers == '':
                csapadek_vegleges = ''
            else:
                csapadek_vegleges = csapadek_nyers

            uj_adatok[telepules] = csapadek_vegleges

    if not uj_adatok:
        print("Nem találhatók feldolgozható adatok az oldalon.")
        exit(0)

    # Új oszlop hozzáadása a meglévő sorokhoz
    fejlec.append(mai_nap)
    for t in matricak:
        matricak[t].append('')

    mai_index = fejlec.index(mai_nap) - 1

    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    # 5. Mentés CSV fájlba
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(fejlec)
        sorrend = list(matricak.keys()) if fajl_letezett else list(uj_adatok.keys())
        for telepules in sorrend:
            if telepules in matricak:
                writer.writerow([telepules] + matricak[telepules])

    print(f"Sikeres mentés ({honap_neve}-{mai_nap})! Feldolgozott állomások: {len(uj_adatok)}")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

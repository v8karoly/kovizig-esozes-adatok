import os
import re
import csv
import requests
import urllib3
from datetime import datetime
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

magyar_ido = datetime.now(ZoneInfo("Europe/Budapest"))
if magyar_ido.hour < 8:
    print(f"Még túl korán van ({magyar_ido.strftime('%H:%M')}), futás kihagyva.")
    exit(0)

url = "https://kovizig.hu"
print(f"Adatok letöltése: {url}")

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    response.encoding = response.apparent_encoding
    soup = BeautifulSoup(response.text, 'html.parser')

    # Valódi dátum kiolvasása (pl. 2026.12.15. -> 2026-12.csv, oszlop: 15)
    szoveg = soup.get_text()
    datum_talalat = re.search(r"Leválogatott időpont:\s*(\d{4})\.(\d{2})\.(\d{2})\.", szoveg)

    if datum_talalat:
        ev, honap, nap = datum_talalat.groups()
        honap_neve = f"{ev}-{honap}"
        mai_nap = str(int(nap))
    else:
        print("Nem található a leválogatott időpont az oldalon.")
        exit(0)

    csv_fajlnev = f"{honap_neve}.csv"

    # Weboldal adatainak kinyerése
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

    # Meglévő ÉÉÉÉ-HH.csv beolvasása
    matricak = {}
    fejlec = ['Település']
    elvalaszto = ','
    fajl_letezett = os.path.exists(csv_fajlnev)

    if fajl_letezett:
        with open(csv_fajlnev, mode='r', encoding='utf-8-sig') as f:
            minta = f.read(1024)
            if ';' in minta and minta.count(';') > minta.count(','):
                elvalaszto = ';'
            f.seek(0)

            reader = csv.reader(f, delimiter=elvalaszto)
            regi_fejlec = next(reader, None)
            if regi_fejlec:
                fejlec = [col.strip() for col in regi_fejlec]
                for r in reader:
                    if r:
                        matricak[r[0].strip()] = r[1:]

    # Ha a mai nap oszlopa még nincs a fejlécben, hozzáfűzi az utolsó oszlopként
    if mai_nap not in fejlec:
        fejlec.append(mai_nap)

    mai_index = fejlec.index(mai_nap) - 1

    # Sorok hosszának kiegészítése az új oszlopig
    for t in matricak:
        while len(matricak[t]) < len(fejlec) - 1:
            matricak[t].append('')

    # Napi csapadékadatok beírása az utolsó (mai) oszlopba
    for telepules, csapadek in uj_adatok.items():
        if telepules not in matricak:
            matricak[telepules] = [''] * (len(fejlec) - 1)
        matricak[telepules][mai_index] = csapadek

    # Mentés az ÉÉÉÉ-HH.csv fájlba
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=elvalaszto)
        writer.writerow(fejlec)
        sorrend = list(matricak.keys()) if fajl_letezett else list(uj_adatok.keys())
        for telepules in sorrend:
            if telepules in matricak:
                writer.writerow([telepules] + matricak[telepules])

    print(f"Sikeres mentés: {csv_fajlnev} -> '{mai_nap}' oszlop frissítve.")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

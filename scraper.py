import os
import re
import csv
import calendar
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

url = "https://kovizig.hu"
print(f"Adatok letöltése: {url}")

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    # 2. A valódi dátum kiolvasása a weboldalról ("Leválogatott időpont: 2026.12.15.")
    szoveg = soup.get_text()
    datum_talalat = re.search(r"Leválogatott időpont:\s*(\d{4})\.(\d{2})\.(\d{2})\.", szoveg)

    if datum_talalat:
        ev, honap, nap = datum_talalat.groups()
        ev_szam = int(ev)
        honap_szam = int(honap)
        honap_neve = f"{ev}-{honap}"
        mai_nap = str(int(nap))
    else:
        print("Nem található a leválogatott időpont az oldalon (még nincs frissítve?).")
        exit(0)

    csv_fajlnev = f"{honap_neve}.csv"

    # Hónap napjainak meghatározása (pl. 2026 december -> 1..31)
    _, napok_szama = calendar.monthrange(ev_szam, honap_szam)
    teljes_fejlec = ['Település'] + [str(n) for n in range(1, napok_szama + 1)]

    # 3. Meglévő adatok beolvasása napokhoz rendelve
    # Struktúra: { 'Település': {'2': '.', '15': '1.0', ...} }
    adat_matrix = {}
    sorrend = []
    fajl_letezett = os.path.exists(csv_fajlnev)

    if fajl_letezett:
        with open(csv_fajlnev, mode='r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            regi_fejlec = next(reader, None)
            if regi_fejlec:
                for r in reader:
                    if not r:
                        continue
                    telepules = r[0]
                    if telepules not in adat_matrix:
                        adat_matrix[telepules] = {}
                        sorrend.append(telepules)
                    for idx, ertek in enumerate(r[1:], start=1):
                        if idx < len(regi_fejlec):
                            nap_kulcs = regi_fejlec[idx].strip()
                            # Korábbi "Nyom" bejegyzések egységesítése "Ny"-re
                            if ertek.strip().lower() == 'nyom':
                                ertek = 'Ny'
                            adat_matrix[telepules][nap_kulcs] = ertek

    # Ha a mai nap cellái már ki vannak töltve legalább egy állomásnál, kilépünk
    if any(mai_nap in napok and napok[mai_nap] != '' for napok in adat_matrix.values()):
        print(f"A(z) {honap_neve}-{mai_nap} napi adat már mentve van. Nincs teendő.")
        exit(0)

    # 4. Weboldal adatainak feldolgozása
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
            elif csapadek_nyers.lower() == 'nyom':
                csapadek_vegleges = 'Ny'
            elif csapadek_nyers == '':
                csapadek_vegleges = ''
            else:
                csapadek_vegleges = csapadek_nyers

            uj_adatok[telepules] = csapadek_vegleges

    if not uj_adatok:
        print("Nem találhatók feldolgozható adatok az oldalon.")
        exit(0)

    # Új adatok beillesztése a mai nap alá
    for telepules, csapadek in uj_adatok.items():
        if telepules not in adat_matrix:
            adat_matrix[telepules] = {}
            sorrend.append(telepules)
        adat_matrix[telepules][mai_nap] = csapadek

    # 5. Mentés CSV fájlba a teljes hónap oszlopaival (1..napok_szama)
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(teljes_fejlec)
        for telepules in sorrend:
            sor = [telepules] + [adat_matrix[telepules].get(str(n), '') for n in range(1, napok_szama + 1)]
            writer.writerow(sor)

    print(f"Sikeres mentés ({honap_neve}-{mai_nap})! Feldolgozott állomások: {len(uj_adatok)}")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

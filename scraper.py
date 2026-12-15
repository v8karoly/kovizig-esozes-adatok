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

alap = "https://intranet." + "kovizig.hu/"
oldal = "napi_hidrometeorologiai_adatok.php"
url = alap + oldal
print(f"Adatok letöltése: {url}")

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    # 2. A valódi dátum kiolvasása (ha az oldal épp hibás, az aktuális dátumot használja)
    szoveg = soup.get_text()
    datum_talalat = re.search(r"Leválogatott időpont:\s*(\d{4})\.(\d{2})\.(\d{2})\.", szoveg)

    if datum_talalat:
        ev, honap, nap = datum_talalat.groups()
        ev_szam = int(ev)
        honap_szam = int(honap)
        honap_neve = f"{ev}-{honap}"
        mai_nap = str(int(nap))
    else:
        ev_szam = magyar_ido.year
        honap_szam = magyar_ido.month
        honap_neve = magyar_ido.strftime("%Y-%m")
        mai_nap = str(magyar_ido.day)
        print(f"Dátum nem olvasható az oldalról, rendszerdátum használata: {honap_neve}-{mai_nap}")

    csv_fajlnev = f"{honap_neve}.csv"

    # Hónap napjainak meghatározása + összegző oszlop a végén
    _, napok_szama = calendar.monthrange(ev_szam, honap_szam)
    osszeg_oszlop_neve = "Havi összeg (mm)"
    teljes_fejlec = ['Település'] + [str(n) for n in range(1, napok_szama + 1)] + [osszeg_oszlop_neve]

    # 3. Meglévő adatok beolvasása
    adat_matrix = {}
    sorrend = []
    fajl_letezett = os.path.exists(csv_fajlnev)

    if fajl_letezett:
        with open(csv_fajlnev, mode='r', encoding='utf-8-sig') as f:
            minta = f.read(1024)
            elvalaszto = ';' if minta.count(';') > minta.count(',') else ','
            f.seek(0)

            reader = csv.reader(f, delimiter=elvalaszto)
            regi_fejlec = next(reader, None)
            if regi_fejlec:
                for r in reader:
                    if not r:
                        continue
                    telepules = r[0].strip()
                    if telepules not in adat_matrix:
                        adat_matrix[telepules] = {}
                        sorrend.append(telepules)
                    for idx, ertek in enumerate(r[1:], start=1):
                        if idx < len(regi_fejlec):
                            nap_kulcs = regi_fejlec[idx].strip()
                            if nap_kulcs == osszeg_oszlop_neve:
                                continue
                            ertek = ertek.strip()
                            if ertek.lower() == 'nyom':
                                ertek = 'Ny'
                            adat_matrix[telepules][nap_kulcs] = ertek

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

    # Ha nincs új adat az oldalon és a CSV sem létezett még, kilépünk
    if not uj_adatok and not fajl_letezett:
        print("Nincs új adat az oldalon és meglévő CSV sem található.")
        exit(0)

    # Új adatok beillesztése a mai nap alá (ha sikerült letölteni őket)
    for telepules, csapadek in uj_adatok.items():
        if telepules not in adat_matrix:
            adat_matrix[telepules] = {}
            sorrend.append(telepules)
        adat_matrix[telepules][mai_nap] = csapadek

    # 5. Mentés CSV fájlba + havi összeg kiszámítása minden sorra
    with open(csv_fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=',')
        writer.writerow(teljes_fejlec)
        for telepules in sorrend:
            napi_ertekek = [adat_matrix[telepules].get(str(n), '') for n in range(1, napok_szama + 1)]

            osszeg = 0.0
            volt_adat = False
            for ertek in napi_ertekek:
                if ertek != '':
                    volt_adat = True
                if ertek not in ['', '.', 'Ny', 'ny']:
                    try:
                        osszeg += float(ertek.replace(',', '.'))
                    except ValueError:
                        pass

            havi_osszeg_str = f"{osszeg:.1f}" if volt_adat else ""
            sor = [telepules] + napi_ertekek + [havi_osszeg_str]
            writer.writerow(sor)

    print(f"Sikeres mentés és összegzés: {csv_fajlnev} (új adatok: {len(uj_adatok)} állomás)")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

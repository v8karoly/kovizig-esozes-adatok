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

def formaz_ertek(nyers):
    if nyers in ['0', '0.0', '0,0']:
        return '.'
    elif nyers.lower() == 'nyom':
        return 'Ny'
    elif nyers == '':
        return ''
    return nyers

def csv_frissites(fajlnev, uj_adatok, ev_szam, honap_szam, mai_nap, osszeg_tipus):
    _, napok_szama = calendar.monthrange(ev_szam, honap_szam)
    osszeg_oszlop_neve = "Havi összeg (mm)" if osszeg_tipus == "sum" else "Havi max (cm)"
    teljes_fejlec = ['Település'] + [str(n) for n in range(1, napok_szama + 1)] + [osszeg_oszlop_neve]

    adat_matrix = {}
    sorrend = []
    fajl_letezett = os.path.exists(fajlnev)

    if fajl_letezett:
        with open(fajlnev, mode='r', encoding='utf-8-sig') as f:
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

    if not uj_adatok and not fajl_letezett:
        return

    for telepules, ertek in uj_adatok.items():
        if telepules not in adat_matrix:
            adat_matrix[telepules] = {}
            sorrend.append(telepules)
        adat_matrix[telepules][mai_nap] = ertek

    with open(fajlnev, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=',')
        writer.writerow(teljes_fejlec)
        for telepules in sorrend:
            napi_ertekek = [adat_matrix[telepules].get(str(n), '') for n in range(1, napok_szama + 1)]

            ertekek_szamkent = []
            volt_adat = False
            for ertek in napi_ertekek:
                if ertek != '':
                    volt_adat = True
                if ertek not in ['', '.', 'Ny', 'ny']:
                    try:
                        ertekek_szamkent.append(float(ertek.replace(',', '.')))
                    except ValueError:
                        pass

            if not volt_adat:
                vegso_mutato = ""
            elif osszeg_tipus == "sum":
                vegso_mutato = f"{sum(ertekek_szamkent):.1f}"
            else:
                max_ho = max(ertekek_szamkent) if ertekek_szamkent else 0.0
                vegso_mutato = f"{int(max_ho)}" if max_ho.is_integer() else f"{max_ho:.1f}"

            writer.writerow([telepules] + napi_ertekek + [vegso_mutato])

try:
    response = requests.get(url, timeout=30, verify=False)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')

    # 2. A valódi dátum kiolvasása a weboldalról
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

    # 3. Weboldal adatainak feldolgozása (Csapadék: cols[3], Reggeli hó: cols[5])
    rows = soup.find_all('tr')
    uj_csapadek = {}
    uj_ho = {}

    for row in rows:
        cols = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
        if len(cols) < 6:
            continue

        telepules = cols[0]
        szoveg_kisbetu = telepules.lower()
        kihagyando = ['állomás neve', 'napi hidrometeorológiai', 'nappal', 'éjszaka', '24 óra', 'címünk:', 'telefon:', 'leválogatott']

        if telepules and not any(szo in szoveg_kisbetu for szo in kihagyando):
            uj_csapadek[telepules] = formaz_ertek(cols[3])
            uj_ho[telepules] = formaz_ertek(cols[5])

    # 4. Mindkét CSV fájl frissítése
    csapadek_fajl = f"{honap_neve}.csv"
    ho_fajl = f"{honap_neve}-ho.csv"

    csv_frissites(csapadek_fajl, uj_csapadek, ev_szam, honap_szam, mai_nap, osszeg_tipus="sum")
    csv_frissites(ho_fajl, uj_ho, ev_szam, honap_szam, mai_nap, osszeg_tipus="max")

    print(f"Sikeres mentés: {csapadek_fajl} és {ho_fajl} ({honap_neve}-{mai_nap})")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

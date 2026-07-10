import os
import requests
import pandas as pd
from datetime import datetime

# 1. Mai dátum és időpont meghatározása
ma = datetime.now()
honap_neve = ma.strftime("%Y-%m") # Pl: 2026-07
mai_nap = str(ma.day) # Pl: 10

csv_fajlnev = f"{honap_neve}.csv"
url = "https://intranet.kovizig.hu/napi_hidrometeorologiai_adatok.php"

print(f"Adatok letöltése innen: {url}")

try:
    # 2. Weboldal letöltése és a táblázat beolvasása
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    
    # A Pandas beolvassa a HTML táblázatokat
    tables = pd.read_html(response.text)
    df_web = tables[0] # Az első táblázat az oldalon
    
    # Kitakarítjuk a felesleges többszintes fejléceket, ha vannak, és elnevezzük az oszlopokat
    # A KÖVIZIG táblázat felépítése alapján: 1. oszlop Állomás, 4. oszlop a 24 órás csapadék
    df_clean = pd.DataFrame()
    df_clean['Település'] = df_web.iloc[:, 0].astype(str).str.strip()
    df_clean[mai_nap] = df_web.iloc[:, 3].astype(str).str.strip() # 24 órás csapadék oszlop
    
    # Eltávolítjuk a táblázat fejléc/lábléc sorait ha bekerültek volna szövegként
    df_clean = df_clean[~df_clean['Település'].isin(['Állomás neve', 'Csapadék', 'nan', 'Címünk:', 'Telefon:'])]
    df_clean = df_clean.dropna(subset=['Település'])

    # 3. CSV fájl kezelése (Létrehozás vagy bővítés új oszloppal)
    if os.path.exists(csv_fajlnev):
        print(f"Létező fájl frissítése: {csv_fajlnev}")
        df_meglevo = pd.read_csv(csv_fajlnev, check_ crayons=False if 'check_crayons' in locals() else True)
        
        # Ha a mai nap oszlopa már létezik, felülírjuk, ha nem, hozzáadjuk
        # Összefésüljük a meglévőt az új napi adattal a 'Település' alapján
        if mai_nap in df_meglevo.columns:
            df_meglevo = df_meglevo.drop(columns=[mai_nap])
            
        df_frissitett = pd.merge(df_meglevo, df_clean, on='Település', how='outer')
    else:
        print(f"Új havi fájl létrehozása: {csv_fajlnev}")
        df_frissitett = df_clean

    # Sorba rendezzük az oszlopokat: először a Település, utána a napok számsorrendben
    nap_oszlopok = sorted([col for col in df_frissitett.columns if col != 'Település'], key=int)
    df_frissitett = df_frissitett[['Település'] + nap_oszlopok]

    # Mentés CSV formátumba
    df_frissitett.to_csv(csv_fajlnev, index=False, encoding='utf-8-sig')
    print("Sikeres mentés!")

except Exception as e:
    print(f"Hiba történt a futás során: {e}")
    exit(1)


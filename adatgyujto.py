import os
import sys
import requests
import pandas as pd
from datetime import datetime

# 1. Dátumok meghatározása
ma = datetime.now()
honap_neve = ma.strftime("%Y-%m")  # Pl: 2026-07
mai_nap = str(ma.day)             # Pl: 10

csv_fajlnev = f"{honap_neve}.csv"
url = "https://kovizig.hu"

print(f"Adatok letöltése innen: {url}")

try:
    # 2. Weboldal letöltése
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    
    # HTML táblázatok beolvasása
    tables = pd.read_html(response.text)
    if not tables:
        raise ValueError("Nem található táblázat a weboldalon!")
        
    df_web = tables[0]
    
    # Új adatok előkészítése
    df_clean = pd.DataFrame()
    df_clean['Település'] = df_web.iloc[:, 0].astype(str).str.strip()
    df_clean[mai_nap] = df_web.iloc[:, 3].astype(str).str.strip()
    
    # Tisztítás: szűrjük ki a felesleges sorokat
    nem_kivant_szovegek = ['Állomás neve', 'Csapadék', 'nan', 'Címünk:', 'Telefon:', 'Talaj-', 'Nappal', 'Éjszaka', '24 óra alatt']
    df_clean = df_clean[~df_clean['Település'].isin(nem_kivant_szovegek)]
    df_clean = df_clean[~df_clean['Település'].str.contains('Igazgatóság|Központi|Telefon', na=False)]
    df_clean = df_clean.dropna(subset=['Település'])
    df_clean = df_clean[df_clean['Település'] != '']

    # 3. CSV fájl frissítése vagy létrehozása
    if os.path.exists(csv_fajlnev):
        print(f"Létező fájl frissítése: {csv_fajlnev}")
        df_meglevo = pd.read_csv(csv_fajlnev)
        
        # Ha a mai nap oszlopa már létezik, töröljük a frissítés előtt
        if mai_nap in df_meglevo.columns:
            df_meglevo = df_meglevo.drop(columns=[mai_nap])
            
        # Összefésülés a meglévő adatokkal
        df_frissitett = pd.merge(df_meglevo, df_clean, on='Település', how='outer')
    else:
        print(f"Új havi fájl létrehozása: {csv_fajlnev}")
        df_frissitett = df_clean

    # Oszlopok sorbarendezése (Település az első, utána a napok számsorrendben)
    nap_oszlopok = sorted([col for col in df_frissitett.columns if col != 'Település'], key=int)
    df_frissitett = df_frissitett[['Település'] + nap_oszlopok]

    # Mentés meghajtóra
    df_frissitett.to_csv(csv_fajlnev, index=False, encoding='utf-8-sig')
    print("Sikeres mentés és frissítés!")

except Exception as e:
    print(f"HIBA TÖRTÉNT: {e}", file=sys.stderr)
    sys.exit(1)

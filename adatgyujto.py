import os
import requests
import pandas as pd
from datetime import datetime

# Mai dátum és időpont meghatározása
ma = datetime.now()
honap_neve = ma.strftime("%Y-%m") # Pl: 2026-07
mai_nap = str(ma.day) # Pl: 10

csv_fajlnev = f"{honap_neve}.csv"
url = "https://kovizig.hu"

print(f"Adatok letöltése innen: {url}")

try:
    # Weboldal letöltése
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    
    # Táblázat beolvasása a HTML-ből
    tables = pd.read_html(response.text)
    df_web = tables[0]
    
    # Új tiszta táblázat létrehozása a szükséges oszlopokkal
    df_clean = pd.DataFrame()
    df_clean['Település'] = df_web.iloc[:, 0].astype(str).str.strip()
    df_clean[mai_nap] = df_web.iloc[:, 3].astype(str).str.strip() # 24 órás csapadék oszlop
    
    # Felesleges sorok (fejlécek, üres vagy összegző sorok) szűrése
    nem_kivant_szovegek = ['Állomás neve', 'Csapadék', 'nan', 'Címünk:', 'Telefon:', 'Körös-vidéki', 'Napi hidrometeorológiai']
    df_clean = df_clean[~df_clean['Település'].isin(nem_kivant_szovegek)]
    df_clean = df_clean[~df_clean['Település'].str.contains('Központi|Városház|Igazgatóság', na=False)]
    df_clean = df_clean.dropna(subset=['Település'])
    df_clean = df_clean[df_clean['Település'] != '']

    # CSV fájl kezelése
    if os.path.exists(csv_fajlnev):
        print(f"Létező fájl frissítése: {csv_fajlnev}")
        # Beolvassuk a már meglévő havi adatokat
        df_meglevo = pd.read_csv(csv_fajlnev)
        
        # Ha a mai nap oszlopa már benne van (pl. kézi újraindítás miatt), töröljük a régit
        if mai_nap in df_meglevo.columns:
            df_meglevo = df_meglevo.drop(columns=[mai_nap])
            
        # Összefésüljük a meglévő és az új adatokat a 'Település' oszlop alapján
        df_frissitett = pd.merge(df_meglevo, df_clean, on='Település', how='outer')
    else:
        print(f"Új havi fájl létrehozása: {csv_fajlnev}")
        df_frissitett = df_clean

    # Oszlopok sorbarendezése: Település, majd a napok növekvő sorrendben
    nap_oszlopok = [col for col in df_frissitett.columns if col != 'Település']
    nap_oszlopok = sorted(nap_oszlopok, key=lambda x: int(x) if x.isdigit() else 999)
    df_frissitett = df_frissitett[['Település'] + nap_oszlopok]

    # Mentés Excel-kompatibilis UTF-8-sig CSV formátumba
    df_frissitett.to_csv(csv_fajlnev, index=False, encoding='utf-8-sig')
    print("Sikeres mentés és fájlfrissítés!")

except Exception as e:
    print(f"Hiba történt a futás során: {e}")
    exit(1)

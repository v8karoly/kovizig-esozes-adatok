import os
import requests
import pandas as pd
from datetime import datetime

# Mai dátum meghatározása
ma = datetime.now()
honap_neve = ma.strftime("%Y-%m") 
mai_nap = str(ma.day) 

csv_fajlnev = f"{honap_neve}.csv"
url = "https://kovizig.hu"

print(f"Adatok letöltése: {url}")

try:
    # Weboldal letöltése és beolvasása
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    
    tables = pd.read_html(response.text)
    df_web = tables[0]
    
    # Új napi adatok előkészítése
    df_clean = pd.DataFrame()
    df_clean['Település'] = df_web.iloc[:, 0].astype(str).str.strip()
    df_clean[mai_nap] = df_web.iloc[:, 3].astype(str).str.strip()
    
    # Szűrések
    nem_kivant = ['Állomás neve', 'Csapadék', 'nan', 'Címünk:', 'Telefon:', 'Körös-vidéki', 'Napi hidrometeorológiai']
    df_clean = df_clean[~df_clean['Település'].isin(nem_kivant)]
    df_clean = df_clean[~df_clean['Település'].str.contains('Központi|Városház|Igazgatóság', na=False)]
    df_clean = df_clean.dropna(subset=['Település'])
    df_clean = df_clean[df_clean['Település'] != '']

    # Fájl mentése/frissítése
    if os.path.exists(csv_fajlnev):
        print(f"Frissítés: {csv_fajlnev}")
        df_meglevo = pd.read_csv(csv_fajlnev)
        
        if mai_nap in df_meglevo.columns:
            df_meglevo = df_meglevo.drop(columns=[mai_nap])
            
        df_frissitett = pd.merge(df_meglevo, df_clean, on='Település', how='outer')
    else:
        print(f"Új fájl: {csv_fajlnev}")
        df_frissitett = df_clean

    # Oszlopok sorbarendezése
    napok = [col for col in df_frissitett.columns if col != 'Település']
    napok = sorted(napok, key=lambda x: int(x) if x.isdigit() else 999)
    df_frissitett = df_frissitett[['Település'] + napok]

    # Mentés CSV-be
    df_frissitett.to_csv(csv_fajlnev, index=False, encoding='utf-8-sig')
    print("Sikeres mentés!")

except Exception as e:
    print(f"Hiba: {e}")
    exit(1)

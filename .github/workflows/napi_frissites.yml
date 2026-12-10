name: KÖVIZIG Napi Adatgyűjtő

on:
  schedule:
    - cron: '17 8 * * *'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  run-scraper:
    runs-on: ubuntu-latest

    steps:
    - name: Repozitórium másolása
      uses: actions/checkout@v4

    - name: Python környezet beállítása
      uses: actions/setup-python@v5
      with:
        python-version: '3.10'

    - name: Szükséges Python csomagok telepítése
      run: |
        python -m pip install --upgrade pip
        pip install requests beautifulsoup4

    - name: Adatgyűjtő szkript futtatása
      run: python scraper.py

    - name: Változások mentése a GitHubra
      run: |
        git config --global user.name "GitHub Actions Bot"
        git config --global user.email "actions@github.com"
        git add *.csv
        git diff --quiet && git diff --staged --quiet || (git commit -m "Napi csapadékadatok frissítve" && git push)

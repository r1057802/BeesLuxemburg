import os
import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt
from fpdf import FPDF


def zoek_soort_id(soortnaam):
    """Zoekt het soort-ID en de url van de soort op"""
    zoek_url = f"https://waarnemingen.be/species/search/?q={soortnaam}"
    response = requests.get(zoek_url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    links = soupeke.select("a[href^='/species/']")
    for link in links:
        if soortnaam.lower() in link.get_text(strip=True).lower():
            href = link['href']
            soort_id = href.split('/')[2]
            url = "https://waarnemingen.be" + href
            return soort_id, url
    if links:
        href = links[0]['href']
        soort_id = href.split('/')[2]
        url = "https://waarnemingen.be" + href
        return soort_id, url
    return None, None


def q_paginas(soort_id, jaar, country_division="26"):
    """Bepaalt het aantal pagina's om te scrape"""
    date_after = f"{jaar}-01-01"
    date_before = f"{jaar}-12-31"
    url = (
        f"https://waarnemingen.be/species/{soort_id}/observations/"
        f"?date_after={date_after}&date_before={date_before}&country_division={country_division}&page=1"
    )
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    paginatie = soupeke.find("ul", class_="pagination")
    tabel = soupeke.find("table", class_="table-bordered")
    if paginatie:
        pagina = paginatie.find_all("a")
        L_pagina = max([int(p.get_text())
                       for p in pagina if p.get_text().isdigit()])
        return L_pagina
    elif tabel:
        return 1
    return 0


def scrape_waarnemingen(soort_id, jaar, country_division="26"):
    """Scrapet alle waarnemingen van een soort voor een jaar"""
    aantal_paginas = q_paginas(soort_id, jaar, country_division)
    alle_waarnemingen = []
    for page in range(1, aantal_paginas + 1):
        date_after = f"{jaar}-01-01"
        date_before = f"{jaar}-12-31"
        url = (
            f"https://waarnemingen.be/species/{soort_id}/observations/"
            f"?date_after={date_after}&date_before={date_before}"
            f"&country_division={country_division}&page={page}"
        )
        response = requests.get(url)
        soupeke = BeautifulSoup(response.text, "html.parser")
        table = soupeke.find("table", class_="table-bordered")
        for row in table.find("tbody").find_all("tr"):
            cellen = row.find_all("td")
            datum = cellen[0].get_text(strip=True).split(" ")[0]
            datum = datetime.strptime(datum, "%Y-%m-%d").date()
            aantal_raw = cellen[1].get_text(" ", strip=True)
            match = re.search(r"[\d.,]+", aantal_raw)
            aantal = int(round(float(match.group().replace(
                ".", "").replace(",", ".")))) if match else None
            locatie = cellen[2].get_text(strip=True)
            alle_waarnemingen.append((datum, aantal, locatie))
    return alle_waarnemingen


def bepaal_seizoen(datum):
    """Bepaalt het seizoen van een gegeven datum"""
    maand_dag = datum.month * 100 + datum.day
    if 321 <= maand_dag <= 620:
        return "Lente"
    elif 621 <= maand_dag <= 920:
        return "Zomer"
    elif 921 <= maand_dag <= 1220:
        return "Herfst"
    else:
        return "Winter"


def waarnemingen_csv(df, bestandsnaam):
    """CSV-bestand"""
    df.to_csv(bestandsnaam, index=False)
    print(f"CSV bestand '{bestandsnaam}' aangemaakt.")


def laad_en_prepareer_csv(bestandsnaam):
    """Leest waarnemingen uit CSV en voegt een seizoenskolom toe"""
    df = pd.read_csv(bestandsnaam)
    df["Datum"] = pd.to_datetime(df["Datum"])
    df['Seizoen'] = df['Datum'].apply(bepaal_seizoen)
    return df


def conversation_llama(soort, seizoen, timeout=60):
    """Stelt een AI-vraag over (waarom er minder waarnemingen zijn in een seizoen)"""
    url = "https://open-ai21.p.rapidapi.com/conversationllama"
    headers = {
        "Content-Type": "application/json",
        "x-rapidapi-host": "open-ai21.p.rapidapi.com",
        "x-rapidapi-key": os.environ.get("RAPIDAPI_KEY", "")
    }
    vraag = (f"Waarom worden er minder {soort.lower()} waargenomen in de {seizoen.lower()}? "
             "Geef een kort, helder antwoord van maximaal 5 zinnen.")
    data = {
        "messages": [
            {"role": "user", "content": vraag}
        ],
        "web_access": False
    }
    response = requests.post(url, headers=headers, json=data, timeout=timeout)
    antwoord = response.json()
    try:
        return antwoord['result'][0]['generated_text']
    except Exception:
        return str(antwoord)


def pdf2(df, soort, jaar, pdf_bestandsnaam="seizoensgrafiek.pdf", vraag=None, uitleg=None):
    """Maakt een PDF met een grafiek van waarnemingen per seizoen met AI uitleg"""
    pdf_pad = pdf_bestandsnaam
    seizoens_data = (
        df.groupby('Seizoen')['Aantal']
        .sum()
        .reindex(['Winter', 'Lente', 'Zomer', 'Herfst'])
        .fillna(0)
        .astype(int)
    )
    # Maak staafdiagram
    plt.figure(figsize=(10, 6))
    seizoens_data.plot(kind='bar', color='forestgreen')
    plt.title(f"Aantal waarnemingen per seizoen ({soort}, {jaar})")
    plt.xlabel("Seizoen")
    plt.ylabel("Aantal waarnemingen")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("temp_grafiek.png")
    plt.close()

    # Nieuwe pdf met title
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(
        0, 10, f"Aantal waarnemingen per seizoen ({soort}, {jaar})", ln=True, align="C")
    pdf.ln(5)

    # voeg grafiek toe
    pdf.image("temp_grafiek.png", x=30, w=150)
    pdf.ln(10)

    # Voeg AI-vraag tooe
    pdf.set_font("Arial", '', 12)
    if vraag and uitleg:
        pdf.multi_cell(
            0, 10, f"Vraag aan AI:\n{vraag}\n\nAI-antwoord:\n{uitleg}")

    # Sla PDF op
    pdf.output(pdf_pad)
    print(f"PDF rapport opgeslagen als {pdf_pad}")

    # Verwijder verander de tijdelijke
    if os.path.exists("temp_grafiek.png"):
        os.remove("temp_grafiek.png")


def main(soort, jaar, bestandsnaam=None, pdf_bestandsnaam=None):
    """Hoofdfunctie voor volledige seizoensanalyse: scrape, csv en PDF."""
    os.makedirs(os.path.join("data", "csv"), exist_ok=True)
    os.makedirs(os.path.join("data", "pdfs"), exist_ok=True)

    if bestandsnaam is None:
        bestandsnaam = os.path.join("data", "csv", f"waarnemingen_seizoen.csv")
    if pdf_bestandsnaam is None:
        pdf_bestandsnaam = f"seizoensgrafiek_{soort}_{jaar}.pdf"
    soort_id, url = zoek_soort_id(soort)
    if not soort_id:
        print(f"Soort '{soort}' niet gevonden.")
        return
    waarnemingen = scrape_waarnemingen(soort_id, jaar)
    if not waarnemingen:
        print("Geen waarnemingen gevonden.")
        return

    df = pd.DataFrame(waarnemingen, columns=["Datum", "Aantal", "Locatie"])
    waarnemingen_csv(df, bestandsnaam)  # sla dataframe op
    df = laad_en_prepareer_csv(bestandsnaam)

    seizoens_data = (
        df.groupby('Seizoen')['Aantal']
        .sum()
        .reindex(['Winter', 'Lente', 'Zomer', 'Herfst'])
        .fillna(0)
        .astype(int)
    )
    minst_seizoen = seizoens_data.idxmin()
    print(f"In de {minst_seizoen} werd de soort {soort} het minst waargenomen.")
    vraag = (
        f"Waarom worden er minder {soort.lower()} waargenomen in de {minst_seizoen.lower()}? "

    )

    uitleg = conversation_llama(soort, minst_seizoen)

    print(f"\nVraag aan AI: {vraag}")
    print(f"AI-uitleg: {uitleg}")

    pdf_pad = os.path.join("data", "pdfs", pdf_bestandsnaam)
    pdf2(df, soort, jaar, pdf_pad, vraag=vraag, uitleg=uitleg)

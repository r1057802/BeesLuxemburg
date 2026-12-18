from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import csv
from fpdf import FPDF
from collections import defaultdict
import operator
import os


def normaliseer_datum(datum_string):
    """Zet een ingevoerde datum om naar YYYY-MM-DD"""
    maanden = {
        'januari': '01', 'februari': '02', 'maart': '03', 'april': '04', 'mei': '05',
        'juni': '06', 'juli': '07', 'augustus': '08', 'september': '09',
        'oktober': '10', 'november': '11', 'december': '12'
    }
    if not datum_string or datum_string.strip() == "":
        return datetime.now().strftime('%Y-%m-%d')
    s = datum_string.strip().lower()
    for nl_maand, maandnr in maanden.items():
        if nl_maand in s:
            s = s.replace(nl_maand, maandnr)
    s = s.replace('.', '-').replace('/', '-').replace(' ', '-')
    for fmt in ["%d-%m-%Y", "%Y-%m-%d", "%d-%m-%y", "%Y%m%d"]:
        try:
            return datetime.strptime(s, fmt).strftime('%Y-%m-%d')
        except ValueError:
            continue
    raise ValueError("Onbekend datumformaat.")


def scrape_msl(datum=None):
    """Scrapet alle bijen, wespen en mieren waarnemingen van een dag"""
    datum_norm = normaliseer_datum(datum)
    url = (
        f"https://waarnemingen.be/fieldwork/observations/daylist/"
        f"?date={datum_norm}&species_group=17&country_division=26&page=1"
    )
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    tabel = soupeke.find("table", class_="table")
    if not tabel:
        return []
    resultaten = []
    rijen = tabel.find("tbody").find_all("tr")
    for row in rijen:
        cols = row.find_all("td")
        if len(cols) < 5:
            continue
        max_ = cols[1].get_text(strip=True)
        soort = cols[3].get_text(strip=True)
        locatie = cols[4].get_text(strip=True)
        resultaten.append({
            "datum": datum_norm,
            "max": max_,
            "soort": soort,
            "locatie": locatie
        })
    return resultaten


def scrape_zeldzame_waarnemingen(datum=None):
    """Scrape de zeer zeldzame waarnemingen voor een dag"""
    datum_norm = normaliseer_datum(datum)
    url = (
        f"https://waarnemingen.be/fieldwork/observations/daylist/"
        f"?date={datum_norm}&species_group=17&country_division=26&rarity=4&page=1"
    )
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    tabel = soupeke.find("table", class_="table")
    if not tabel:
        return []
    resultaten = []
    rows = tabel.find("tbody").find_all("tr")
    for row in rows:
        cols = row.find_all("td")
        if len(cols) < 5:
            continue
        max_ = cols[1].get_text(strip=True)
        soort = cols[3].get_text(strip=True)
        locatie = cols[4].get_text(strip=True)
        resultaten.append({
            "datum": datum_norm,
            "max": max_,
            "soort": soort,
            "locatie": locatie
        })
    return resultaten


def waarnemingen_mnd_csv(waarnemingen, filename="waarnemingen.csv"):
    """waarnemingen naar CSV-bestand"""
    if not waarnemingen:
        return
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(
            f, fieldnames=["datum", "max", "soort", "locatie"])
        writer.writeheader()
        writer.writerows(waarnemingen)


def waarnemingen_mnd_zeldzaam_csv(dagen):
    alle_zeldzame_waarnemingen = []
    for datum in dagen:
        zeldzaam = scrape_zeldzame_waarnemingen(datum)
        alle_zeldzame_waarnemingen.extend(zeldzaam)
    return alle_zeldzame_waarnemingen


def dagen_van_maand(ingevoerde_maand, ingevoerd_jaar):
    maanden = {
        'januari': 1, 'februari': 2, 'maart': 3, 'april': 4, 'mei': 5,
        'juni': 6, 'juli': 7, 'augustus': 8, 'september': 9,
        'oktober': 10, 'november': 11, 'december': 12
    }
    maand_raw = str(ingevoerde_maand).strip().lower()
    try:
        maand = int(maand_raw)
    except ValueError:
        maand = maanden.get(maand_raw)
        if maand is None:
            raise ValueError("Onbekende maandnaam")
    jaar = int(ingevoerd_jaar)
    eerste_dag = datetime(jaar, maand, 1)
    dagen = []
    dag = eerste_dag
    while dag.month == eerste_dag.month:
        dagen.append(dag.strftime('%d-%m-%Y'))
        dag += timedelta(days=1)
    return dagen, maand, jaar


def sommeer_per_soort(waarnemingen):
    """ totaal aantal waarnemingen per soort"""
    soort_dic = defaultdict(int)
    for row in waarnemingen:
        soort = row["soort"]
        aantal = int(row["max"])
        soort_dic[soort] += aantal
    return soort_dic


def soort_totaal(soort_dic, filename):
    """ totaalaantallen per soort naar CSV-bestand"""
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["soort", "totaal_waarnemingen"])
        for soort, totaal in soort_dic.items():
            writer.writerow([soort, totaal])


def gemiddeld(waarnemingen):
    """Berekent het gemiddelde aantal waarnemingen per dag"""
    unieke_dagen = set(row['datum'] for row in waarnemingen)
    if not unieke_dagen:
        return 0
    return len(waarnemingen) / len(unieke_dagen)


def meest_waargenomen_soort(waarnemingen):
    """Bepaalt de meest waargenomen soort en aantal"""
    totaal_per_soort = defaultdict(int)
    for row in waarnemingen:
        aantal = int(row["max"])
        totaal_per_soort[row["soort"]] += aantal
    if totaal_per_soort:
        return max(totaal_per_soort.items(), key=operator.itemgetter(1))
    else:
        return 0


def verzamel_alle_waarnemingen(dagen):
    """Het totaal aan zeer zeldzame waarnemingen"""
    alle_waarnemingen = []
    totaal_zeldzaam = 0
    for datum in dagen:
        waarnemingen = scrape_msl(datum)
        alle_waarnemingen.extend(waarnemingen)
        for z in scrape_zeldzame_waarnemingen(datum):
            totaal_zeldzaam += int(z["max"])
    return alle_waarnemingen, totaal_zeldzaam


def pdf3(bestandsnaam, maand, jaar, totaal_waarnemingen, totaal_zeldzaam, soort_dict, gem_per_dag, populairste_soort, max_aantal):
    """Genereert PDF met waarnemingen en soortenoverzicht."""
    from fpdf import FPDF
    import operator

    #  nieuw PDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(
        0, 10, f"Waarnemingenrapport {str(maand).zfill(2)}-{jaar}", ln=True, align="C")
    pdf.ln(5)

    # Algemene cijfers tabel
    pdf.set_font("Arial", '', 12)
    pdf.cell(80, 10, "Totaal gevonden waarnemingen:", 1)
    pdf.cell(0, 10, str(totaal_waarnemingen), 1, ln=True)
    pdf.cell(80, 10, "Totaal ZEER ZELDZAME waarnemingen:", 1)
    pdf.cell(0, 10, str(totaal_zeldzaam), 1, ln=True)
    pdf.cell(80, 10, "Gemiddeld aantal waarnemingen per dag:", 1)
    pdf.cell(0, 10, f"{gem_per_dag:.2f}", 1, ln=True)
    pdf.cell(80, 10, "Meest waargenomen soort:", 1)
    pdf.cell(0, 10, f"{populairste_soort} ({max_aantal})", 1, ln=True)

 # Scheidingslijn
    pdf.ln(12)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.7)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(8)

    # Tabelhoofding voor soortenoverzicht
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "Soortenoverzicht", ln=True, align="C")
    pdf.ln(2)
    pdf.set_font("Arial", 'B', 12)
    pdf.set_fill_color(230, 230, 230)
    pdf.cell(90, 10, "Soort", 1, 0, "C", fill=True)
    pdf.cell(0, 10, "Totaal waarnemingen", 1, 1, "C", fill=True)
    pdf.set_font("Arial", '', 12)

    max_length = 40

    # Soorten sorteren op Q afloppende en toevoegen
    for soort, totaal in sorted(soort_dict.items(), key=operator.itemgetter(1), reverse=True):
        display_name = soort if len(
            soort) <= max_length else soort[:max_length-3] + '...'
        pdf.cell(90, 10, display_name, 1)
        pdf.cell(0, 10, str(totaal), 1, ln=True)

    pdf.output(bestandsnaam)


def main():
    os.makedirs(os.path.join("data", "csv"), exist_ok=True)
    os.makedirs(os.path.join("data", "pdfs"), exist_ok=True)
    maand_input = input("Geef een maand op: ").strip()
    jaar_input = input("Geef een jaar op: ").strip()
    if maand_input == "":
        maand_input = str(datetime.now().month)
    if jaar_input == "":
        jaar_input = str(datetime.now().year)
    try:
        dagen, maand, jaar = dagen_van_maand(maand_input, jaar_input)
    except Exception as e:
        print("Fout in maand- of jaarformaat.")
        return

    alle_waarnemingen, totaal_zeldzaam = verzamel_alle_waarnemingen(dagen)
    alle_zeldzame_waarnemingen = waarnemingen_mnd_zeldzaam_csv(dagen)

    if alle_waarnemingen:
        bestandsnaam = os.path.join(
            "data", "csv", f"waarnemingen_biodiversiteit.csv")
        waarnemingen_mnd_csv(alle_waarnemingen, filename=bestandsnaam)

        per_soort_bestandsnaam = os.path.join(
            "data", "csv", f"waarnemingen_per_soort_biodiversiteit.csv")
        soort_dict = sommeer_per_soort(alle_waarnemingen)
        soort_totaal(soort_dict, per_soort_bestandsnaam)

        gem_per_dag = gemiddeld(alle_waarnemingen)
        populairste_soort, max_aantal = meest_waargenomen_soort(
            alle_waarnemingen)

        pdfnaam = os.path.join(
            "data", "pdfs", f"waarnemingen_rapport_{str(maand).zfill(2)}-{jaar}.pdf")
        pdf3(
            pdfnaam,
            maand,
            jaar,
            len(alle_waarnemingen),
            totaal_zeldzaam,
            soort_dict,
            gem_per_dag,
            populairste_soort if populairste_soort else "-",
            max_aantal if populairste_soort else 0
        )
        print(f"PDF-rapport aangemaakt: {pdfnaam}")

        if alle_zeldzame_waarnemingen:
            zeldzame_bestandsnaam = os.path.join(
                "data", "csv", f"zeer_zeldzame_waarnemingen_biodiveriteit.csv")
            waarnemingen_mnd_csv(alle_zeldzame_waarnemingen,
                                 filename=zeldzame_bestandsnaam)

    else:
        print("Geen waarnemingen gevonden voor deze maand.")

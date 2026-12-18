import requests
from bs4 import BeautifulSoup
import re
from fpdf import FPDF
from PIL import Image
from io import BytesIO
import os
import urllib.parse


def safe_text(tekst):
    """Maakt tekst Unicode-safe voor PDF-output"""
    if not tekst:
        return ""
    return tekst.replace("–", "-").encode("latin-1", "replace").decode("latin-1")


def zoek_soort_id(soortnaam):
    """Zoekt de soort-ID en pagina url op voor een gegeven soortnaam"""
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


def control_soortgroep_link(href):
    """Controleert of een href verwijst naar een soortgroep-link op waarnemingen.be"""
    return href is not None and href.startswith("/species/search/?species_group=")


def scrape_soortgroep(url):
    """Haalt de soortgroep op van een soort op waarnemingen.be"""
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    soortgroep_tag = soupeke.find("a", href=control_soortgroep_link)
    return soortgroep_tag.get_text(strip=True) if soortgroep_tag else None


def inaturalist_foto_url(soortnaam):
    """Zoekt het iNaturalist ID en haalt meteen een foto-URL op basis van soortnaam"""
    # Stap 1: zoek ID via de zoek-API
    zoek_url = "https://api.inaturalist.org/v1/taxa"
    response = requests.get(zoek_url, params={"q": soortnaam})
    data = response.json()

    if not data.get("results"):
        return None  # Geen resultaten gevonden

    # Haal het ID van de eerste soort
    tx_id = data["results"][0]["id"]

    # Stap 2: vraag details van deze soort-ID op
    detail_url = f"https://api.inaturalist.org/v1/taxa/{tx_id}"
    response = requests.get(detail_url)
    data = response.json()

    if not data.get("results"):
        return None  # Geen details gevonden

    # Stap 3: haal de eerste foto uit de details
    foto_lijst = data["results"][0].get("taxon_photos", [])
    if foto_lijst:
        return foto_lijst[0]["photo"]["url"].replace("square", "original")

    return None


def scrape_info(soortnaam):
    """Haalt beschrijving, Latijnse naam, zeldzaamheids en foto op voor een soort"""
    soort_id, url = zoek_soort_id(soortnaam)
    if not url:
        return "Soort niet gevonden", None, None, None, None
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")

    soortgroep = scrape_soortgroep(url)
    if soortgroep != "Bijen, wespen en mieren":
        return "Je moet een andere soort invoeren", None, None, None, soort_id

    div = soupeke.select_one("div.app-content-section.js-user-content")
    beschrijving = div.get_text(separator="\n", strip=True) if div else None
    latijn = soupeke.find("i", class_="species-scientific-name")
    zeldzaamheid = soupeke.find("span", class_="hidden-sm")
    afbeelding_url = inaturalist_foto_url(soortnaam)
    return (
        beschrijving,
        latijn.get_text(strip=True) if latijn else None,
        zeldzaamheid.get_text(strip=True) if zeldzaamheid else None,
        afbeelding_url,
        soort_id
    )


def recentste_waarnemingen(soort_id, max_aantal=10):
    """Haalt de recentste waarnemingen van een soort-ID op"""
    url = f"https://waarnemingen.be/species/{soort_id}/observations/?"
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    tabel = soupeke.find("table", class_="table-bordered")
    if not tabel:
        print("Geen waarnemingen-tabel gevonden.")
        return []
    resultaten = []
    for row in tabel.find("tbody").find_all("tr")[:max_aantal]:
        cells = row.find_all("td")
        if len(cells) >= 3:
            datum = cells[0].get_text(strip=True)
            aantal_raw = cells[1].get_text(" ", strip=True)
            match = re.search(r"[\d.,]+", aantal_raw)
            if match:
                getal = match.group().replace(".", "").replace(",", ".")
                aantal = str(round(float(getal)))
            else:
                aantal = ""
            locatie = cells[2].get_text(strip=True)
            resultaten.append((datum, aantal, locatie))
    return resultaten


def genereer_pdf1(soortnaam, beschrijving, latijn, zeldzaamheid, afbeelding_url, waarnemingen):
    """Genereert een PDF met soortinformatie, forto en waarnemingstabel"""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 18)
    pdf.cell(0, 12, safe_text(soortnaam.capitalize()), ln=True, align="C")
    pdf.ln(5)
    # foto
    if afbeelding_url:
        try:
            response = requests.get(afbeelding_url)
            img = Image.open(BytesIO(response.content))
            img_p = f"temp_{soortnaam}.jpg"
            img.save(img_p)
            img_w_mm = 100
            img_w, img_h = img.size
            img_h_mm = img_h * img_w_mm / img_w
            x = (210 - img_w_mm) / 2
            y = pdf.get_y()
            pdf.image(img_p, x=x, y=y, w=img_w_mm)
            os.remove(img_p)
            pdf.set_y(y + img_h_mm + 5)
        except Exception as e:
            pdf.set_font("Arial", 'I', 10)
            pdf.cell(0, 8, "Afbeelding kon niet worden geladen.",
                     ln=True, align="C")
            pdf.ln(5)
    else:
        pdf.set_font("Arial", 'I', 10)
        pdf.cell(0, 8, "Geen afbeelding gevonden.", ln=True, align="C")
        pdf.ln(5)
    # Lat nm en zeldzaamheid
    pdf.set_font("Arial", 'I', 12)
    pdf.cell(0, 8, safe_text(
        f"Latijnse naam: {latijn if latijn else '(niet gevonden)'}"), ln=True, align="C")
    pdf.cell(0, 8, safe_text(
        f"Zeldzaamheidsstatus: {zeldzaamheid if zeldzaamheid else '(niet gevonden)'}"), ln=True, align="C")
    pdf.ln(8)

    # Beschr
    pdf.set_font("Arial", '', 11)
    pdf.multi_cell(0, 6, safe_text(beschrijving))
    pdf.ln(8)

    # Tabelkp
    pdf.set_font("Arial", 'B', 11)
    pdf.cell(40, 8, "Datum", border=1)
    pdf.cell(30, 8, "Aantal", border=1)
    pdf.cell(120, 8, "Locatie", border=1)
    pdf.ln()

    # Tabelinhoud
    pdf.set_font("Arial", '', 10)
    for datum, aantal, locatie in waarnemingen:
        pdf.cell(40, 8, safe_text(datum), border=1)
        pdf.cell(30, 8, safe_text(aantal), border=1)
        pdf.cell(120, 8, safe_text(locatie), border=1)
        pdf.ln()

    # Opslaan
    os.makedirs(os.path.join("data", "pdfs"), exist_ok=True)
    bestandsnaam = os.path.join(
        "data", "pdfs", f"{soortnaam.replace(' ', '_')}.pdf")
    pdf.output(bestandsnaam)
    print(f"PDF opgeslagen als: {bestandsnaam}")


def main(soortnaam, max_waarnemingen=10):
    """Hoofdfunctie om alle info te verzamelen, tonen en PDF te maken voor een soort."""
    beschrijving, latijnse_naam, zeldzaamheid, afbeelding_url, soort_id = scrape_info(
        soortnaam)
    if beschrijving in ["Je moet een andere soort invoeren", "Soort niet gevonden"]:
        print(beschrijving)
        return
    print(f"Naam: {soortnaam}")
    print(f"Latijnse naam: {latijnse_naam}")
    print(f"Zeldzaamheidsstatus: {zeldzaamheid}")
    print(f"Beschrijving:\n{beschrijving[:100]}...")
    print(f"Afbeelding: {afbeelding_url}\n")

    waarnemingen = recentste_waarnemingen(soort_id, max_waarnemingen)
    print(f"{'Datum':<20} | {'Aantal':<6} | {'Plaats'}")
    print("-" * 80)
    for datum, aantal, locatie in waarnemingen:
        print(f"{datum:<20} | {aantal:<6} | {locatie}")
    genereer_pdf1(soortnaam, beschrijving, latijnse_naam,
                  zeldzaamheid, afbeelding_url, waarnemingen)

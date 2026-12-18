from datetime import datetime
import requests
from bs4 import BeautifulSoup
from geopy.geocoders import Nominatim
import time
import folium
from folium.plugins import MarkerCluster
import webbrowser
import random
import os

#  Datum functies


def normaliseer_datum(datum_string):
    """Zet een datum-string om naar formaat YYYY-MM-DD"""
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

#  Geolocatie functies


def get_geolocator():
    """Maakt en retourneert een Nominatim-geolocator-object"""
    return Nominatim(user_agent="waarnemingen_scraper")


def geocode(locatie, geolocator, geocache):
    """
    Zet een locatie-naam om naar GPS-coördinaten met caching.
    Gebruikt bekende kernen als fallback bij mislukte geocoding.
    """

    # Controleer of locatie al in de cache zit
    if locatie in geocache:
        return geocache[locatie]

    # Maak de locatie properr
    locatie_clean = locatie.split(" - ")[0].split("(")[0].strip()

    # Probeer de locatie te geocoderen via Nominatim
    try:
        # Voeg land toe voor duidelijkheid
        locatie_query = f"{locatie_clean}, België"
        loc = geolocator.geocode(locatie_query)     # Doe de geocoding-aanvraag
        if loc:
            # Coördinaten gevonden opslaan in cache
            geocache[locatie] = (loc.latitude, loc.longitude)
            time.sleep(1)
            return (loc.latitude, loc.longitude)
    except:
        pass

    # 4. Fallback
    bekende_kernen = ["Muno", "Herbeumont", "Florenville", "Nisramont"]
    for kern in bekende_kernen:
        if kern.lower() in locatie.lower():
            try:
                fallback_query = f"{kern}, België"
                loc = geolocator.geocode(fallback_query)
                if loc:
                    # Fallback gelukt → opslaan en teruggeven
                    geocache[locatie] = (loc.latitude, loc.longitude)
                    time.sleep(1)
                    return (loc.latitude, loc.longitude)
            except:
                continue  # Bij fout gewoon proberen met volgende kern

    # 5. Als niets lukt: sla 'None' op in de cache en geef 'None' terug
    geocache[locatie] = None
    return None

#  VISUALITAITE FUNCITES


def visualiseer(waarnemingen, geolocator=None, bestandsnaam=None):
    """
    Visualiseert waarnemingen als een interactieve kaart (folium).
    Voegt een legenda toe met kleuren per soort en opent de kaart in de browser.
    """
    if bestandsnaam is None:
        bestandsnaam = os.path.join("data", "kaart", "kaart.html")

    os.makedirs(os.path.join("data", "kaart"), exist_ok=True)

    # Als er nog geen geolocator is meegegeven, maak er een aan
    if not geolocator:
        geolocator = get_geolocator()

    geocache = {}  # caching voor locaties
    kaart = folium.Map(location=[49.8, 5.5],
                       zoom_start=9, tiles="OpenStreetMap")
    cluster = folium.plugins.MarkerCluster().add_to(kaart)

    # Unieke soorten en kleur toewijzen
    unieke_soorten = sorted(set(w["soort"] for w in waarnemingen))
    kleuren_map = genereer_kleuren(unieke_soorten)

    # Voeg per waarneming een marker toe
    for w in waarnemingen:
        coord = geocode(w["locatie"], geolocator, geocache)
        if coord:
            kleur = kleuren_map.get(w["soort"], "gray")
            popup_text = (
                f"<b>Soort:</b> {w['soort']}<br>"
                f"<b>Max:</b> {w['max']}<br>"
                f"<b>Locatie:</b> {w['locatie']}"
            )
            tooltip_text = f"{w['soort']} (max: {w['max']}) – {w['locatie']}"
            folium.Marker(
                location=coord,
                popup=folium.Popup(popup_text, max_width=300),
                tooltip=tooltip_text,
                icon=folium.Icon(color=kleur)
            ).add_to(cluster)

    # Legenda maken
    legende_items = "".join(
        f'<li><span style="background-color:{kleur};'
        f'display:inline-block;width:12px;height:12px;margin-right:8px;border-radius:50%;"></span>{soort}</li>'
        for soort, kleur in kleuren_map.items()
    )

    legende_html = f"""
    <div style="
        position: fixed;
        bottom: 50px;
        left: 50px;
        z-index: 9999;
        background-color: white;
        border: 2px solid grey;
        padding: 10px;
        font-size: 14px;
        max-height: 300px;
        overflow-y: auto;
        box-shadow: 2px 2px 6px rgba(0,0,0,0.3);
        ">
        <b>Legenda per soort:</b>
        <ul style="list-style: none; padding: 0; margin: 0;">
            {legende_items}
        </ul>
    </div>
    """

    kaart.get_root().html.add_child(folium.Element(legende_html))
    kaart.save(bestandsnaam)
    print(f"Kaart opgeslagen als {bestandsnaam}")
    webbrowser.open(bestandsnaam)


def genereer_kleuren(soorten):
    """Kleur van de kaartvisualisatie"""
    kleuren_lijst = [
        "red", "blue", "green", "orange", "purple", "darkred",
        "cadetblue", "darkblue", "darkgreen", "lightgray", "black", "lightblue"
    ]
    kleuren_map = {}
    random.seed(0)
    for i, soort in enumerate(sorted(soorten)):
        kleuren_map[soort] = kleuren_lijst[i % len(kleuren_lijst)]
    return kleuren_map


#  Scraper functies


def scrape_msl(datum=None):
    """
    Scrapet waarnemingen (Bijen, wespen, mieren) een specifieke datum
    Retourneert een lijst met dics (max, soort, locatie)
    """
    datum = normaliseer_datum(datum)
    url = (
        f"https://waarnemingen.be/fieldwork/observations/daylist/"
        f"?date={datum}&species_group=17&country_division=26&page=1"
    )
    response = requests.get(url)
    soupeke = BeautifulSoup(response.text, "html.parser")
    tabel = soupeke.find("table", class_="table")
    if not tabel:
        print("Geen gegevens gevonden.")
        return []
    resultaten = []
    rijen = tabel.find("tbody").find_all("tr")
    for row in rijen:
        kolomen = row.find_all("td")
        max = kolomen[1].get_text(strip=True)
        soort = kolomen[3].get_text(strip=True)
        locatie = kolomen[4].get_text(strip=True)
        resultaten.append({
            "max": max,
            "soort": soort,
            "locatie": locatie
        })
    return resultaten


def main(datum=""):
    datum = input("geef een datum in: ")
    try:
        normale_datum = normaliseer_datum(datum)
    except ValueError as e:
        print(f"Foute datumformat")
        return

    print("Scrapen van waarnemingen ", end="")
    for b in range(3):
        time.sleep(0.5)
        print(".", end="")
    print()
    waarnemingen = scrape_msl(normale_datum)  # <-- DIT is belangrijk!
    print(f"Gevonden waarnemingen: {len(waarnemingen)}")
    if waarnemingen:
        visualiseer(waarnemingen)
    else:
        print("Geen waarnemingen gevonden voor deze dag.")

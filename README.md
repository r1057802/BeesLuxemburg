

# BeesLuxemburg package

Een Python package voor het scrapen, analyseren en visualiseren van waarnemingen van bijen, wespen en mieren uit Luxemburg (België), gebaseerd op data van waarnemingen.be (https://waarnemingen.be/). De modules bevatten functionaliteit voor data extractie, soortinformatie, seizoensanalyse, visualisatie op kaart en rapportages als CSV/PDF.

# Features

* **Scrapen van waarnemingen**: per dag, maand of soort.
* **Seizoensanalyse**: ontdek in welke seizoenen een soort het vaakst of minst wordt waargenomen.
* **Geavanceerde soortinformatie**: inclusief omschrijving, zeldzaamheid, Latijnse naam en (waar mogelijk) foto van iNaturalist.
* **Interactieve kaarten** met waarnemingen en clustering.
* **Rapports in PDF** (overzicht waarnemingen, soorten, grafieken, uitleg door AI).
* **Export naar CSV** voor verdere analyse.

## Installatie

Vereisten:

* Python 3.10 of hoger
* installaties: pip install requests beautifulsoup4 pandas fpdf matplotlib folium geopy pillow


## Structuur

* **biodiveristeit.py** – Scrapen en rapporteren van maandelijkse waarnemingen, csv/pdf-export.
* **observaties.py** – Scrapen en visualiseren van waarnemingen op kaart (met geocodering).
* **seizoensanalyse.py** – Jaarlijkse seizoensanalyse van een soort met grafiek en AI-interpretatie.
* **soort_info.py** – Ophalen van soortinformatie, afbeelding en recente waarnemingen, PDF-fiche.
* **demo.ipynb** – Voorbeeldnotebook voor gebruik.

## uitleg sturctuur

1. **biodiveristeit.py**

**Scrapen en rapporteren van maandelijkse waarnemingen, csv/pdf-export**

* Scrapet alle waarnemingen van bijen, wespen en mieren voor een opgegeven maand en jaar.
* Exporteert deze waarnemingen naar CSV-bestanden:
  * Overzicht van alle waarnemingen.
  * Totaal per soort.
  * Zeer zeldzame waarnemingen.
* Maakt een samenvattend PDF-rapport met statistieken (totaal, zeldzaamheden, gemiddeld per dag, populairste soort, enz.).


2. **observaties.py**

**Scrapen en visualiseren van waarnemingen op kaart (met geocodering)**

* Scrapet alle waarnemingen van één dag.
* Zet de locaties om naar coördinaten (geocoding).
* Visualiseert de waarnemingen op een interactieve kaart van België, met clustering en kleuren per soort.
* Slaat de kaart op als HTML-bestand.


3. **seizoensanalyse.py**

**Jaarlijkse seizoensanalyse van een soort met grafiek en AI-interpretatie**

* Scrapet alle waarnemingen van één soort voor een volledig jaar.
* Analyseert het aantal waarnemingen per seizoen (lente, zomer, herfst, winter).
* Bepaalt in welk seizoen de soort het minst wordt waargenomen.
* Vraagt via AI een korte uitleg voor het minst voorkomende seizoen.
* Exporteert een CSV, grafiek en een PDF-rapport met grafiek en AI-uitleg.


4. **soort_info.py**

**Ophalen van soortinformatie, afbeelding en recente waarnemingen, PDF-fiche**

* Zoekt beschrijving, Latijnse naam en zeldzaamheidsstatus van een soort op.
* Haalt (indien mogelijk) een foto op van iNaturalist.
* Scrapet de 10 meest recente waarnemingen (datum, aantal, locatie).
* Maakt een overzichtelijke PDF-fiche met alle verzamelde informatie.


## Data & bronnen

* **Data**: [waarnemingen.be](https://waarnemingen.be/)
* **Afbeeldingen**: [iNaturalist](https://www.inaturalist.org/)

## Mappenstructuur

Bij gebruik worden automatisch mappen aangemaakt:

* **/data/csv**:     CSV-export van waarnemingen
* **/data/pdfs**:    Rapporten en fiches als PDF
* **/data/kaart**:   HTML-kaarten


## Licentie

MIT License 

## Auteur

Diaz Valencia Nicolas 



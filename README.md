# Kellonäyttö bändiohjelmalle

Tämä pieni Python-sovellus näyttää kokoruudulla kellonajan ja alemmassa puolikkaassa bändin nimen ja soittoajan. Sovellus toimii ilman verkkoyhteyttä.

Ominaisuudet:
- **Kokoruudun näyttö**: Näyttö täyttää koko näytön (Escape sulkee sovelluksen)
- **Kelvollinen offline**: Lataa aikataulun CSV-tiedostosta — ei verkkoyhteyttä tarvitaan
- **Päivän valinta**: Voit valita Perjantain tai Lauantain ohjelman käynnistyessä (tai CLI:llä `--day`)
- **CSV-tuki**: Lataa aikataulun `schedule.csv`-tiedostosta tai vaihtoehtoisesti kuvatiedostosta OCR:llä
- **TRA-bändien erityinen näyttö**: TRA-bändien kohdalla näytetään teksti `TRA-LAVA` (ei bändin nimeä)
- **Kliini näyttö**: Isolla fontilla kellonaika (96pt), bändin nimi (72pt), aloitusaika + kesto + jäljellä (56pt), seuraava bändi alhaalla (18pt)
- **Simulaatiotestaus**: `--simulate HH:MM` näyttää, miltä näkymä näyttää kyseisenä kellonaikana

Asennus:

**Edeltavat**: Tarvitset Python 3.8+ ja tkinter-kirjastojärjestelmän.

Windowsissa tkinter tulee yleensä Python-asennuksen mukana. Jos käytät virallista python.org-asennusta, mitään erillistä tkinter-asennusta ei yleensä tarvita.

Jos et ole vielä asentanut tkinter-bibliotekkaita:

```bash
# Ubuntu/Debian:
sudo apt-get install python3-tk

# macOS (Homebrew):
brew install python-tk

# Windows:
# Asenna Python python.org-sivulta ja varmista, että "tcl/tk and IDLE" on mukana asennuksessa.
```

Luo virtuaaliympäristö ja asenna riippuvuudet:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShellissä:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Windows Command Promptissa:

```bat
py -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

*Valinnaisesti* — jos haluat käyttää OCR-pohjaista lukea kuvatiedostosta, asenna Tesseract:

```bash
# Ubuntu/Debian:
sudo apt install tesseract-ocr

# macOS:
brew install tesseract

# Windows:
# Asenna Tesseract OCR ja lisää tesseract.exe PATHiin, esimerkiksi asennuksen aikana tai järjestelmämuuttujista.
```

Käyttö:

**Peruskäynnistys** — kysyy päivän valinta-ikkunassa (Perjantai/Lauantai):

```bash
python main.py
```

Windowsissa sama komento toimii yleensä sellaisenaan, kun virtuaaliympäristö on aktivoitu:

```powershell
python main.py
```

**Perjantai-ohjelmaine**:

```bash
python main.py --day FR
```

Windowsissa:

```powershell
python main.py --day FR
```

**Lauantai-ohjelmaine**:

```bash
python main.py --day SA
```

Windowsissa:

```powershell
python main.py --day SA
```

**Simulaatiotestaus** (esim. näytä, miltä näkymä näyttää klo 20:00):

```bash
python main.py --simulate 20:00 --day FR
```

Windowsissa:

```powershell
python main.py --simulate 20:00 --day FR
```

**OCR kuvatiedostosta** (esim. `content.png`):

```bash
python main.py --ocr-image content.png --day SA
```

Windowsissa:

```powershell
python main.py --ocr-image content.png --day SA
```

CSV-muoto:

Jokaisella rivillä: **HH:MM,Artist Name,Duration(min)**

Esimerkki:
```
16:30,TRA,25
17:00,FREESI,60
18:00,TRA,25
18:30,LUUVITONEN,75
```

Päivän merkitsemiseksi: Lisää merkitty rivi (`# Perjantai` tai `# Lauantai`), jolloin seuraavat tapahtumat liitetään kyseiselle päivälle:

```
# Perjantai
16:30,TRA,25
17:00,FREESI,60

# Lauantai
14:30,TRA,25
15:00,YELLOW PLAGUE,60
```

Huomautukset:
- TRA-merkinnät näytetään erityisesti: näytössä näkyvät vain `TRA-LAVA` ja soittoaika
- OCR-lukeminen vaatii `pytesseract` + `Pillow` + järjestelmän `tesseract`-komennon
- Sovellus toimii täysin offline-tilassa CSV-aikataulun kanssa

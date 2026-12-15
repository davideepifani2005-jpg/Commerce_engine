# Commerce Engine (Prototyp)

Erstellt Malbuecher (Innen-PDF, Cover, KDP-Upload-Paket), rechnet den Gewinn aus und zeigt alles
in einem Handy-Dashboard. Laeuft kostenlos ueber GitHub (Actions + Pages). Alles ist im Testmodus:
Es wird nichts veroeffentlicht, bestellt oder bezahlt.

## Einrichtung am Handy (einmalig, ca. 15 Minuten)
1. GitHub-App oder github.com im Browser: **New repository** -> Name `commerce-engine` -> **Private** -> erstellen.
2. **Add file -> Upload files**: den entpackten Ordnerinhalt hochladen (auch den versteckten Ordner `.github`,
   falls dein Handy ihn nicht zeigt: Datei `.github/workflows/pipeline.yml` ueber **Add file -> Create new file**
   mit dem Namen `.github/workflows/pipeline.yml` anlegen und den Text einfuegen). Dann **Commit**.
3. **Settings -> Actions -> General -> Workflow permissions -> Read and write permissions** -> Save.
4. **Actions -> pipeline -> Run workflow** (Befehl `run-cycle`). Nach ca. 2 Minuten ist ein Buch erstellt.
5. **Settings -> Pages -> Branch: main, Ordner /docs** -> Save. Die Adresse (https://DEINNAME.github.io/commerce-engine/)
   im Handy-Browser oeffnen, "Zum Home-Bildschirm" waehlen. (Bei privaten Repos braucht Pages je nach Tarif Public-Repo;
   dann das Repo auf Public stellen. Es enthaelt keine Zugangsdaten.)

## Alltag
- **Freigabe:** Dashboard zeigt "Freigaben noetig". Actions -> Run workflow -> Befehl `approve`, Produkt-ID eintragen.
- **Dateien holen:** Im Repo unter `output/` oder im Lauf unter "Artifacts" `produkte` herunterladen (ZIP mit interior.pdf, cover.pdf, kdp_upload.txt).
- **KDP:** kdp.amazon.com -> neues Taschenbuch -> Texte aus `kdp_upload.txt` kopieren, PDFs hochladen, KI-Inhalt angeben. Danach Befehl `mark-live`.
- **Notbremse:** Datei `data/STOP` im Repo anlegen, dann erstellt das System nichts mehr.

## Bilder (Cloudflare Workers AI, kostenlos bis 10.000 Neurons/Tag)
Secrets `CLOUDFLARE_ACCOUNT_ID` und `CLOUDFLARE_API_TOKEN` anlegen und im Workflow beim Schritt
"Befehl ausfuehren" als `env:` durchreichen. Erste echte Antwort der Schnittstelle ist noch ungetestet.

## Stand ehrlich
- Getestet: Finanzrechner, Filter fuer Marken/Figuren, PDF- und Cover-Erzeugung, Qualitaetspruefung, Dashboard (lokal, 5 Tests).
- **Nicht getestet:** der GitHub-Ablauf selbst (Actions, Pages), da ich keinen Zugriff auf dein Konto habe.
- **Bilder sind Platzhalter:** `procedural` erzeugt einfache Muster, nicht verkaufsfaehig. Echte Illustrationen brauchen einen
  Bild-Provider (kostenloses Kontingent, naechster Schritt).
- KDP-Druckkosten/Tantieme sind Richtwerte, immer im KDP-Preisrechner gegenpruefen.
- Marktforschung ist noch nicht gebaut: Themen kommen aus `config.json`, die Nachfrage ist nicht geprueft.
- Printify, Etsy, Pinterest sind noch nicht angebunden. Vor Verkauf: Gewerbe klaeren.

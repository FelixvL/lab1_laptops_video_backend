# LAB-1 Lobby — instructies voor Claude Code

Dit bestand reist mee met de repository, zodat een Claude op een andere computer na een clone
meteen weet wat de bedoeling is, wat er besproken en besloten is, en wat er nog ligt.
Houd het bij: zie "Dit bestand bijhouden" onderaan. Laatst bijgewerkt: 2 december 2026.

## 1. Wat dit is

Filmtheater LAB-1 heeft weggewerkte laptops die elk een scherm aansturen (lobby, hoeken zoals
NINTENDO-CORNER en SCENE-CORNER). Ze speelden films met Media Player Classic en iemand moest
steeds naar de laptop lopen. Dat "steeds de laptop pakken" moet weg.

Deze repository is de **speler**: een Windows-programma (Python, PyQt6, libmpv) dat fullscreen
films uit een lokale map speelt en zich op afstand laat sturen via een **PHP-beheerpaneel** op
internet. Over de film kan de speler het **filmprogramma van LAB-1** tekenen, in de opmaak van
de lobby-website.

```
 laptop (deze repo, player.py)                   webhosting 0111.nl/lab-1/laptops/ (PHP)
 ┌──────────────────────────┐   elke 3 s POST     ┌──────────────────────────────┐
 │ videomap + speellijsten  │ ──status (met id)─▶ │ api.php                      │
 │ mpv  +  tekstlaag        │ ◀──opdracht──────── │   data/players/<id>/*.json   │
 │ instellingenvenster      │                     │ index.php ◀── beheerder      │
 └──────────────────────────┘                     └──────────────────────────────┘
        ▲ leest zelf elke minuut https://www.lab-1.nl/list2 (filmprogramma)
```

- De laptop opent geen poort. Hij vraagt elke 3 seconden om zijn opdracht en meldt zijn status.
- Het paneel is één webpagina voor alle laptops: links kies je de laptop, rechts stuur je hem aan.
- **De PHP-bron van het paneel zit niet in deze repository.** Die staat op de pc van de eigenaar
  (`C:\_CLAUDE_CODE\LAB1VIDEOAPP\php`, een losse git-map zonder remote) en op de hosting. Op een
  andere laptop kun je het paneel dus niet aanpassen; gebruik dan het contract in hoofdstuk 4 en
  `tools/dev_server.py`, dat `api.php` nabootst. Moet het paneel veranderen, zeg dat dan tegen de
  eigenaar: dat gebeurt op zijn pc.

## 2. Zo werk je met de eigenaar (Felix)

- **Taal: Nederlands.** Kort en concreet. Hij is geen fulltime programmeur; leg uit wat iets doet,
  niet hoe de code heet.
- **Hij commit en pusht zelf.** Nooit committen of pushen tenzij hij het uitdrukkelijk vraagt.
- **Hij zet PHP-bestanden zelf op de hosting** (FileZilla) en zegt dan "Gedaan". Dat gaat vaak
  half goed. Controleer daarna altijd zelf met `curl` of de nieuwe versie er echt staat, en zeg
  precies welk bestand achterloopt.
- **Het echte paneel is productie.** Lezen mag (inloggen, `action=players`, `action=status`).
  Stuur er zelf geen opdrachten naar toe; vraag hem te klikken en controleer daarna de status.
- **Hij start de speler vaak zelf vanuit cmd.** Beëindig nooit een speler die jij niet zelf hebt
  gestart. Vraag hem die te sluiten. Start testspelers altijd met een eigen `--settings`-bestand
  en een eigen `player_id`, en ruim ze daarna op.
- **Zet zijn bestanden terug.** `state.json`, `settings.json`, `playlists/` en
  `programma-cache.json` zijn van de laptop. Maak een kopie voor je ermee test en herstel die.
- **De map `NIET_AANRAKEN`** (alleen op zijn pc) is een kopie van de lobby-website: `index.php`,
  `beheer.php`, lettertypen. Alleen lezen. Dat is de bron van de waarheid voor opmaak en gedrag
  van de tekstlaag.
- **Hij wil het echte resultaat zien, geen omweg.** Een oplossing die vraagt om iets aan de
  lobby-website te veranderen of bestanden om te zetten, wijst hij af. Vraag bij twijfel eerst.
- **Meld eerlijk wat niet getest is.** Hij test zelf op de echte laptops en stuurt foto's.
- Geheimen: het paneelwachtwoord en de API-sleutel staan in `php/config.php` (zijn pc) en in
  `settings.json` (per laptop, niet in git). Zet ze nooit in een bestand dat wel in git komt.

## 3. Wat de speler nu kan

- De **videomap** die doorspeelt (zie hieronder), of een **speellijst**: films achter elkaar, daarna opnieuw.
- Per film en per speellijst onthouden waar hij was; verder na wisselen en na een herstart.
- Vanaf het paneel: film of speellijst kiezen, Vorige, Volgende, +30 s, springen naar een tijd in
  de film (in minuten, of m:ss), videomap opnieuw lezen. Het paneel toont de voortgang als balk,
  met de verstreken en de resterende tijd.
- **De map speelt door**: na een film volgt de volgende film in dezelfde map, is die map op dan
  de eerste van de volgende map, na de laatste weer van voren. Kies je op het paneel een film,
  dan begint hij daar. **Bij het opstarten** begint de speler met een willekeurige film (is er een
  speellijst gekozen: een willekeurige film uit die lijst). Volgende/Vorige op het paneel gaan
  uit van de film die echt speelt.
- **Scherm**: de speler komt fullscreen op het scherm uit de instelling `scherm` (instellingenvenster,
  `settings.json` of `--scherm 2`). Automatisch (leeg) = het scherm waar het cmd-venster stond bij
  het starten, anders het hoofdscherm.
- Het paneel toont linksboven de huidige tijd met seconden (van de computer waarop je kijkt).
  Volgorde op het paneel: status, speellijsten, losse films (per map ingeklapt; een map die je
  openklapt blijft open, de map van de film die speelt is gemarkeerd), dan de tekstlaag.
- **Tekstlaag**: uit, aan, of **af en toe** (een aantal seconden de film schoon, dan faadt de
  tekst in, blijft een aantal seconden staan en faadt weer weg, steeds opnieuw; beide aantallen
  stel je in op het paneel, standaard 30 en 30; na het kiezen van een film of speellijst begint
  hij schoon),
  modus (aanstaande film fel, avond, alles even wit), filmgeschiedenis in minuten, en uitlijnen
  van Geheel, Titel en Lijst. De speler stuurt een miniatuur terug. Er ligt geen donkere laag
  over de film: alleen de letters met hun schaduw.
- **Meerdere laptops**: elke speler meldt zich met een naam (`player_id`, standaard de hostnaam).
- **Kruisje** (verschijnt drie seconden bij muisbeweging): stopt de speler en toont een klein
  **instellingenvenster** met videomap, scherm, paneelgegevens, import van speellijsten
  (`.mpcpl` van Media Player Classic, `.m3u`, `.m3u8`, `.pls`) en "Start speler". Ctrl+Q, of dat
  venster sluiten, sluit het programma echt af.
- Start niet vanzelf bij het opstarten van Windows. Dat is zo gevraagd.

## 4. Contract tussen speler en paneel

Alles is JSON. De server bewaart per speler `data/players/<id>/command.json`, `status.json` en
`preview.jpg`. Geen database.

**Speler naar server**, elke `poll_seconds`:
`POST api.php?action=poll`, header `X-Api-Key`, body = de status. Antwoord: `{ok, command, server_time}`.

Status (zie `KioskWindow.status_snapshot`):

| veld | betekenis |
|---|---|
| `id` | naam van de speler |
| `video` | film die nu speelt (pad binnen de videomap), of null |
| `playlist`, `playlist_index`, `playlist_count` | speellijst die speelt en de hoeveelste film |
| `playlists` | lijst `{name, count, missing}` van de speellijsten op deze laptop |
| `videos` | alle films in de videomap, relatieve paden met `/` |
| `position`, `duration`, `paused` | voortgang in seconden |
| `overlay` | stand van de tekstlaag (`aan`, `af_en_toe`, `modus`, …), plus `programma` (ok/fout/laden), `films`, `titel`, `zichtbaar` (staat er nu tekst op het scherm), `klaar` (laag getekend: `rects` en miniatuur kloppen), `fase` en `fase_rest` (alleen bij 'af en toe': verborgen/in/zichtbaar/uit en de seconden tot de volgende fase), `rects`, `preview_at`, en soms `preview` (JPEG in base64) |
| `settings_open` | true als het instellingenvenster open staat |
| `error` | foutmelding voor het paneel, of leeg |
| `hostname`, `version`, `videos_dir`, `seq_applied` | ter informatie |

Opdracht (zie `KioskWindow.apply_command`):

```json
{
  "seq": 41,
  "video": "map/film.mp4",
  "playlist": null,
  "skip": {"n": 0, "delta": 0},
  "seek": {"n": 3, "delta": 30, "naar": null},
  "rescan": 0,
  "overlay": {
    "aan": true, "af_en_toe": false, "ritme": {"tekst": 30, "schoon": 30}, "modus": "highlight", "geschiedenis": 30,
    "uitlijning": {"geheel": {"x": 0, "y": 7, "s": 95}, "titel": {"x": 0, "y": 3, "s": 60}, "lijst": {"x": 1, "y": 0, "s": 55}}
  }
}
```

- `seq` gaat omhoog bij elke klik op het paneel. Een nieuwe `seq` met dezelfde film laadt die
  film opnieuw (hij hervat waar hij was). Uitzondering: een klik die alleen tekstlaag, `seek`,
  `skip` of `rescan` raakte, herstart niets. Dat heet in de code `bijzaak`.
- `video` en `playlist` sluiten elkaar uit; `playlist` wint.
- `seek`, `skip` en `rescan` zijn tellers: de speler handelt als `n` (of het getal) verandert.
  Bij het eerste contact na een start (`state.seq`, `seek_n`, `skip_n` zijn dan -1) neemt hij de
  tellers alleen over, zodat een oude klik niet opnieuw wordt uitgevoerd.
- `seek.naar` (seconden vanaf het begin van de film) is een sprong naar een vast moment; `delta` is
  dan 0. Is `naar` leeg, dan is het een sprong van `delta` seconden. Een speler van vóór `naar`
  doet bij een vaste sprong niets.
- `aan` + `af_en_toe` samen zijn de stand 'af en toe'; `aan` alleen is aan, `aan: false` is uit.
  Zo laat een speler van vóór deze stand de tekst bij 'af en toe' gewoon aan staan, en geeft een
  paneel van ervoor (zonder `af_en_toe`) gewoon aan of uit. Het paneel stuurt bij `cmd: overlay`
  een `stand` (`uit`, `aan` of `af_en_toe`); de server zet dat om naar `aan` en `af_en_toe`.
- `ritme`: bij 'af en toe' het aantal seconden dat de tekst in beeld is (`tekst`) en dat alleen de
  film te zien is (`schoon`), elk 3..3600, standaard 30. Het paneel stuurt `tekst_s` en/of `schoon_s`
  bij `cmd: overlay`. Andere seconden terwijl de tekst staat: die blijft eerst staan (geen schok).
- `modus`: `highlight`, `avond` of `gewoon`. `uitlijning`: x en y in procent van het scherm
  (-60..60), s is schaal in procent (20..400). De standaard is de stand van de lobby-website.

**Paneel naar server** (ingelogde sessie plus CSRF-token, dus niet voor de speler):
`GET api.php?action=players`, `GET api.php?action=status&player=<id>`,
`POST api.php?action=command` met `{csrf, player, cmd, …}` waarbij `cmd` is
`play | playlist | next | prev | seek | rescan | overlay | uitlijnen`, en `GET preview.php?player=<id>`.
`player: "all"` werkt al voor `overlay` en `uitlijnen`; er is nog geen knop voor.

## 5. Bestanden

```
player.py                entry point: PATH voor libmpv, logging, QApplication, KioskWindow
cineplayer/
  config.py              settings.json en state.json, parse_overlay, uitlijning, update_settings
  library.py             videomap inlezen, natuurlijk gesorteerd; resolve_video (geen pad-ontsnapping)
  remote.py              post_status + Poller (QThread) naar api.php
  controller.py          libmpv: play, play_list, step, seek, hervatten, set_overlay
  programma.py           feed lab-1.nl/list2 lezen; lijst, titel en highlight zoals index.php van de site
  overlay.py             tekstlaag tekenen als QImage: Bebas Neue, maten uit de CSS van de site
  tekstlaag.py           tekstlaag bijhouden: feed per minuut, hertekenen, miniatuur, in mpv zetten, faden
  ritme.py               ritme van de stand 'af en toe': fase en dekking op tijdstip t (geen Qt)
  scherm.py              op welk scherm de speler komt: instelling, of waar het cmd-venster stond
  playlists.py           speellijstbestanden lezen, bewaren in playlists/, films opzoeken
  main_window.py         KioskWindow: alles aan elkaar; opdrachten toepassen; status
  settings_window.py     het kleine instellingenvenster na het kruisje
fonts/                   Bebas Neue en Unibody 8 Pro (van de lobby-website)
tools/dev_server.py      bootst api.php na op poort 8765, zonder login, meerdere spelers
tests/                   pytest: library, config, verbinding, programma-logica, speellijsten, tekstlaag, ritme,
                         opdrachten, scherm, kioskvenster met nep-mpv (doorspelen, willekeurige start)
```

Niet in git, per laptop: `settings.json` (kopieer `settings.example.json`), `state.json`,
`player.log`, `programma-cache.json`, `playlists/`, de inhoud van `videos/`, `libmpv-2.dll`.

## 6. Een laptop inrichten

1. Python 3.11 of nieuwer, `pip install -r requirements.txt`.
2. `libmpv-2.dll` in `C:\mpv\` of naast `player.py`
   (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/). Neem de **nieuwste**
   `mpv-dev-x86_64-<datum>-git-<hash>.7z` (de gewone `x86_64`; `v3` vraagt een nieuwere processor,
   `i686` is 32 bits) en pak er `libmpv-2.dll` uit. Een build van 18 juni 2023 liet de speler
   crashen (zie hoofdstuk 8 en 9). Controleer na het kopiëren de datum van het bestand.
3. `copy settings.example.json settings.json` en de API-sleutel invullen. Dat kan ook in het
   instellingenvenster: start de speler, klik het kruisje, vul Paneel in.
4. `python player.py`. De laptop verschijnt links op het paneel onder zijn hostnaam, of onder
   `player_id` als die is ingevuld. De speler begint met een willekeurige film uit de map.
   Komt hij op het verkeerde scherm: kies het scherm in het instellingenvenster (kruisje), of
   start met `python player.py --scherm 2`.
5. Bijwerken later: `git pull` en de speler herstarten.

Bekende spelers: `lp` (ontwikkel-pc van de eigenaar), `NINTENDO-CORNER`, `SCENE-CORNER`.
Op de LAB-1-laptops staat de clone in `C:\Users\LAB-1\Desktop\video_player\lab1_laptops_video_backend`.

## 7. Testen

```bash
python -m pytest tests -q
python tools/dev_server.py
python player.py --windowed --settings <eigen testbestand.json>
```

- Zet in het testbestand `"server_url": "http://127.0.0.1:8765/api.php"`, een eigen `player_id`
  en `"poll_seconds": 1`. Opdrachten geef je met curl; voorbeelden staan boven in `dev_server.py`.
- `--windowed` geeft een gewoon venster in plaats van fullscreen.
- Kijk wat er echt op het scherm staat: maak een schermafbeelding en bekijk die. De status zegt
  alleen wat de speler denkt te doen.
- Een proef met de vensters kan zonder klikken: maak een los script dat `KioskWindow` start en
  met `QTimer.singleShot` `open_settings()`, `settings_win.import_files(...)` en
  `resume_player()` aanroept.
- Er zijn twee testclips van zes seconden in `videos/`. Voor hervatten en springen heb je langere
  clips nodig; maak die met ffmpeg (`testsrc2`, 90 seconden).

## 8. Besluiten en waarom

Deze dingen zijn uitgeprobeerd of besproken. Stel ze niet opnieuw voor zonder nieuwe reden.

- **Geen database, geen open poort.** JSON-bestanden en polling om de 3 seconden zijn genoeg.
- **Geen website-modus meer.** Eerst toonde de speler de lobby-website in een ingebouwde browser
  (QtWebEngine). Die kan geen MP4/H.264 afspelen, dus de achtergrondvideo ontbrak. Een omweg met
  WebM-bestanden wees de eigenaar af. Daarna startte de speler Microsoft Edge in kioskstand. Ook
  dat is op zijn verzoek helemaal gesloopt. Nu tekent de speler de tekst zelf over de film.
- **De tekstlaag is nagetekend van de lobby-website**, niet verzonnen: regels uit `index.php`
  (geschiedenis, programma van morgen als "Tomorrow", modus Avond als "Tonight" vanaf 18:00,
  groepen van tien minuten met tinten 100/45/33/24 procent, lange titels inkorten) en maten uit
  de CSS. De uitlijning komt uit het beheer van die site. Wijzig gedrag alleen als de site het
  ook zo doet of als de eigenaar erom vraagt.
- **Wel overgenomen van `beheer.php`:** modussen, filmgeschiedenis, uitlijnen. **Niet:** de
  effecten (filmkorrel, tv-ruis, Halloween: "hoeven nog niet"), de videokeuze van de site, en de
  iPads bij de zalen ("hoeven we niet in ons beheer").
- **Android-tablets** draaien deze speler niet (PyQt6 en libmpv). De eigenaar regelt tablets zelf
  met PHP en Chrome. Niet aan beginnen tenzij hij het vraagt.
- **Voortgang hoeft niet nauwkeurig.** Elke 15 seconden bewaren is goed.
- **Speellijsten komen van de laptop zelf**, via import in het instellingenvenster. Het oude idee
  "een submap is een speellijst" is niet gebouwd; wel speelt de hele map door (zie hieronder).
- **De map speelt door en de speler start willekeurig** (22 november, gevraagd door de eigenaar):
  "bij het opstarten een random film", en "na het aflopen naar de volgende in de map; is de map
  leeg, dan naar de volgende map". Een losse film in herhaling bestaat niet meer. De volgorde is
  die van `scan_videos`: eerst de hoofdmap, dan de submappen (op diepte, dan op naam).
- **Scherm kiezen** (22 november): de speler kwam altijd op het hoofdscherm; vroeger sleepte de
  eigenaar het cmd-venster naar het scherm waar het moest gebeuren. Daarom is 'automatisch' het
  scherm van het venster waaruit gestart is, en kan het ook vast in de instelling.
- **Een nieuwe laptop erft alleen de tekstlaag-instellingen**, niet de film van een andere laptop.
- **Hardware-decoderen staat uit** (`hwdec="no"` in `controller.py`; commit "hardware uit", 22 november).
  Op een laptop crashte de speler stil, een paar seconden na de start, met een film uit
  `Animations\Cartoons`: `libmpv-2.dll` (build van 18 juni 2023) gaf steeds op hetzelfde adres een
  toegangsschending (0xc0000005). Met hardware-decoderen uit draait dezelfde film goed. Nu decodeert
  de processor: voor gewone 1080p-films geen probleem, bij zware films (4K, HEVC) kan het haperen.
  Terugzetten naar `auto-safe` kan, maar test dat eerst met een recente libmpv op die laptop. Er is
  geen instelling voor; het staat in de code.
- **Geen donkere laag over de film** (22 november, op verzoek van de eigenaar). De lobby-website
  legt 50 % zwart over de film; de speler doet dat niet. De film blijft helemaal schoon en de
  schaduw op de letters geeft de leesbaarheid (`dim=0.0` in `overlay.py`). Gevolg, vooral op een
  lichte film: de gedimde tinten (hl1, hl2 en vooral 'mat': 24 % wit zonder schaduw) zijn zwak.
  Is dat op de echte schermen te weinig, versterk dan de schaduw (nog niet gedaan) en niet de
  donkere laag.
- **Tekstlaag 'af en toe'** (22 november): 30 seconden de film schoon, 1,5 s faden in, 30 seconden
  tekst, 1,5 s faden uit, steeds opnieuw (`ritme.py`). Wordt er een film of speellijst gestart
  (ook: dezelfde film opnieuw gekozen), dan begint het ritme met het schone stuk. Bij de overgang
  naar de volgende film binnen een speellijst en bij het herhalen van een film loopt het ritme
  gewoon door: dat regelt mpv zelf en de tekstlaag merkt er niets van. Zo is het niet gevraagd
  maar ook niet afgewezen. Schakelt het paneel van aan naar 'af en toe', dan blijft de tekst eerst
  30 seconden staan.
  mpv kan een overlay niet doorzichtig maken, dus de speler zet de laag tijdens het faden twintig
  keer per seconde opnieuw neer met een andere dekking. Het faden (1,5 s) is een constante; de
  seconden tekst en schoon zijn sinds 2 december instelbaar op het paneel (gevraagd door de eigenaar).

## 9. Valkuilen in de techniek

- mpv tekent in een eigen native venster en verbergt Qt-widgets die erboven liggen. Daarom is het
  kruisje een los venstertje zonder ouder, en zit de tekst **in mpv zelf** (`overlay-add`, BGRA,
  premultiplied). De `QImage` moet blijven leven zolang mpv hem gebruikt; `PlayerController`
  houdt hem vast en zet hem opnieuw na elke `play`.
- De tekstlaag wordt getekend in **fysieke pixels** van het videovenster (let op schermschaal).
- Een losse film: `loop-file=inf`. Een speellijst: mpv's eigen lijst met `loop-playlist=inf`.
  De lijst wordt gedraaid aangeboden (de film waar hij was eerst), zodat mpv meteen de goede
  laadt; `list_index()` rekent terug naar de echte volgorde.
- Hervatten: laden op pauze, wachten tot de duur bekend is, dan springen. Springen met +30 s
  gebruikt `relative+exact`; zonder `exact` springt mpv naar een sleutelbeeld en dat scheelt
  seconden of schiet over het einde.
- `rescan()` start zelf een film als er nog niets speelt. De vlag `_ready` voorkomt dat dit
  tegelijk gebeurt met een start elders; anders laadt de film twee keer en logt mpv een fout.
- Het kruisje sluit niet af maar roept `open_settings()` aan. Zolang dat venster open is, voert
  `_apply_state` niets uit; opdrachten worden wel onthouden. `QApplication` staat op
  `setQuitOnLastWindowClosed(False)`; echt afsluiten gaat via `quit_app()`.
- `Poller.stop()` wacht op een lopend verzoek, tot een paar seconden. Het venster hangt dan even.
- De programma-cache geldt alleen op de dag zelf. Vlak na middernacht zonder verbinding is er dus
  geen programma (zie open punt 1).
- In `.gitignore` moet commentaar op een eigen regel staan, niet achter een patroon.
- In de Windows-console worden gedachtestreepjes uit het logboek als een vraagteken getoond. Het
  bestand `player.log` is wel goed (UTF-8).
- Git Bash op Windows: een heredoc met een apostrof in de tekst breekt. Schrijf een script naar
  een bestand en voer dat uit.
- **Doorspelen = mpv's eigen speellijst** (`_speel_map`, met `play_list`). `state.video` blijft de
  film die het paneel koos; welke film echt speelt staat in `_map_rel[_list_index]` en gaat zo in
  de status. Anders zou de volgende poll (nog met de oude film) het doorspelen terugdraaien.
  Nieuwe films in de map komen pas in de lijst bij de volgende keuze of herstart.
- **Scherm automatisch**: `scherm.onthoud_start()` moet in `player.py` gebeuren voordat de speler
  een venster opent; het neemt het voorste venster (ook Windows Terminal), anders het cmd-venster.
  Fullscreen op een ander scherm: eerst de fullscreen-stand eraf, dan de geometrie van het doel-
  scherm, dan `showFullScreen()`. Niet getest met echte twee schermen (alleen offscreen).
- **Faden en tekenen**: tijdens een fade mag de laag niet opnieuw getekend worden. De blur kost op
  een trage laptop tot enkele seconden en dan stottert het faden. `Tekstlaag.refresh(uitstellen=True)`
  wacht daarom tot de fade klaar is (minuutwissel en binnenkomend programma gebruiken dat).
- **Stille stop zonder foutmelding** is bijna altijd een crash in native code (libmpv, Qt of de
  videokaart): een Python-fout laat in cmd altijd een traceback zien. Zo zoek je de oorzaak:
  (1) start met `python -X faulthandler player.py`. De regels `Windows fatal exception: code
  0xe24c4a02` aan het begin zijn onschuldig (LuaJIT in mpv; faulthandler meldt ook afgevangen
  uitzonderingen). Het blok `access violation` is de echte crash; staat er geen 'Current thread'
  bij, dan zat de crash in een draad buiten Python. (2) Windows legt de crash vast:
  `powershell -NoProfile -Command "Get-WinEvent -FilterHashtable @{LogName='Application';Id=1000} -MaxEvents 3 | Format-List TimeCreated,Message"`
  toont 'Faulting module name' en 'Fault offset'. Steeds dezelfde offset is een vaste fout; de
  'time stamp' van een dll is de bouwdatum (hex, seconden sinds 1970). Zo bleek op 22 november
  `libmpv-2.dll` van juni 2023 de boosdoener.

## 10. Wat er nog ligt

1. **Netwerkstoring netter opvangen. Voorgesteld, nog niet akkoord.** Op een laptop verscheen
   `programma niet opgehaald: handshake operation timed out`. Nagebootst: de speler overleeft dat,
   maar het publiek ziet dan "Het programma kon niet worden geladen" over de film. Voorstel:
   time-out van de feed van 3 naar 10 seconden en na een mislukking elke 10 seconden opnieuw;
   zonder programma geen tekst tonen in plaats van een foutregel; een crashlogboek
   (`faulthandler` en `sys.excepthook` naar `player.log`).
2. **Onverklaarde stop, waarschijnlijk dezelfde oorzaak als de libmpv-crash van 22 november.** Op
   diezelfde laptop stond na die waarschuwing meteen de prompt terug, zonder de logregel
   "afgesloten"; ook toen kwam de stop vlak nadat het programma binnenkwam. Controleer op
   NINTENDO-CORNER en SCENE-CORNER de datum van `libmpv-2.dll` (rechtsklik, Eigenschappen) en of de
   speler met de huidige code (hardware-decoderen uit) niet meer wegvalt. Haal dan dit punt weg.
   Overweeg een recente libmpv op alle laptops (hoofdstuk 6).
3. **Echte speellijst van Media Player Classic nog niet gezien.** De import is getest met zelf
   gemaakte bestanden. Vraag om één echt `.mpcpl`-bestand en controleer het formaat.
4. **Knop "tekst voor alle schermen tegelijk"** op het paneel. De API kan het al.
5. **Effecten van de lobby-website** op de tekstlaag. Uitgesteld door de eigenaar.
6. **Terugvallen op de eerste film** als de gekozen film ontbreekt. Aangeboden, niet gevraagd.
7. **Hosting bijwerken.** Na 14 november zijn `lib.php`, `api.php` en `index.php` gewijzigd
   (speellijsten, nieuwe laptop erft geen film), en op 22 november opnieuw (stand 'af en toe',
   springen naar een tijd, voortgangsbalk), en op 2 december (seconden van 'af en toe', klok,
   speellijsten bovenaan en mappen inklapbaar, Volgende vanaf de film die echt speelt).
   Controleer met curl of ze op de hosting staan: de opdracht moet de velden `playlist`, `skip`,
   `overlay.af_en_toe`, `overlay.ritme` en `seek.naar` bevatten. Speler
   en paneel van verschillende versies werken samen (hoofdstuk 4); alleen 'af en toe' en springen
   naar een tijd doen dan gewoon aan of niets.
8. **Op de laptops nog te testen** (22 november gebouwd, alleen met nep-mpv getest): doorspelen
   door de map, willekeurige start, scherm kiezen met twee echte schermen, faden bij 'af en toe'
   op een trage laptop, springen naar een tijd.

## 11. Dit bestand bijhouden

Werk dit bestand bij in dezelfde beurt als de wijziging: nieuw gedrag in hoofdstuk 3, een nieuw
veld in hoofdstuk 4, een besluit van de eigenaar in hoofdstuk 8 met de reden erbij, een opgelost
punt weg uit hoofdstuk 10. Schrijf op wat een ander niet uit de code kan halen: wat de eigenaar
wilde, wat is afgewezen en waarom. Zet er geen wachtwoorden of sleutels in.

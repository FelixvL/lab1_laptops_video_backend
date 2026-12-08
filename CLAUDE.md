# LAB-1 Lobby — instructies voor Claude Code

Dit bestand reist mee met de repository, zodat een Claude op een andere computer na een clone
meteen weet wat de bedoeling is, wat er besproken en besloten is, en wat er nog ligt.
Houd het bij: zie "Dit bestand bijhouden" onderaan. Laatst bijgewerkt: 8 december 2026.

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
- **Sinds 3 december heeft het paneel tabbladen.** *Laptops* (deze speler) en *Lobbyscherm &
  iPads*: dat stuurt **lobby-video** aan, de lobby-website die op oudere computers en iPads alleen
  in een browser draait. Lobby-video staat op de hosting naast het paneel
  (`0111.nl/lab-1/lobby-video/` naast `0111.nl/lab-1/laptops/`), en lokaal in
  `__LAB1/lobby-video` naast de PHP-map, zodat het relatieve pad `../lobby-video/` overal klopt.
  Lobby-video zit niet in git. Het tabblad leest en schrijft zijn `config.json` via `api.php`
  met de eigen `config.php` van lobby-video; het lobbyscherm haalt dat elke 2 seconden op.
- **Derde tabblad: Lichtkranten** (4 december). Er zijn **6 lichtkranten** (balken; eerst dacht hij 8, op 4 december gecorrigeerd; het aantal is
  één getal: `LICHTKRANT_AANTAL` in `lib.php`), elk één rij van een
  vast aantal tekens (standaard 50, instelbaar 10..200, knoppen 48/50/52), met liniaal en teller,
  **3 naast 3** (1-3 links, 4-6 rechts). Achter elke balk een **kruisje** dat die balk leegmaakt (tekst en
  films). Eerst wilde hij geen kruisjes, later (4 december) wel, om de inhoud te wissen. Daaronder, over de volle
  breedte, de **films van vandaag en morgen** uit `lab-1.nl/list2` (het paneel haalt ze zelf op,
  met een cache van een minuut): bij elke film knopjes 1..6, één klik zet "21:15     Titel" op die
  lichtkrant, nog eens klikken haalt hem eraf. **Tussen tijd en titel staan 5 spaties** (gevraagd
  4 december); past het niet, dan 4, dan 3; pas als er 2 nodig zouden zijn komt de waarschuwing
  (zie hieronder). De eigenaar vroeg dat voor twee films op één lichtkrant; voor één film geldt
  hetzelfde. De tijden worden nooit ingekort, alleen titels. **Hooguit twee films per
  lichtkrant** (gevraagd 4 december): een klik op een andere film zet die erbij, de vroegste eerst;
  staan er twee, dan is de knop van een andere film vaag en geeft een klik alleen een melding
  ("klik er eerst een weg"). **De tekst staat altijd in het midden** van de lichtkrant. Bij twee films
  is de lege ruimte gelijk verdeeld over links, ertussen en rechts. Eerst stonden ze tegen de randen,
  maar dat vond de eigenaar "niet optimaal mooi". Tussen de twee films staan altijd minstens 2 spaties
  meer dan tussen tijd en titel (`LK_EXTRA_TUSSEN` in `index.php`; door Claude voorgesteld, anders zie je
  niet welke tijd bij welke titel hoort; de eigenaar koos op 4 december "zo houden", ook al geeft
  dat in krappe gevallen eerder de waarschuwing). **Nooit stil inkorten** (eis van de eigenaar):
  past een film of passen twee films niet (ook niet met 3 spaties tussen tijd en titel), dan toont het paneel eerst
  een venster met hoe de lichtkrant er ingekort (met …) uit zou zien, plus de volledige titels, en
  gaat het er pas op na "Zo goedkeuren". Dat geldt voor een klik op een film, voor "Volgende 6 films"
  en voor het smaller maken van de rijen (annuleren laat de breedte zoals hij was). Bij het openen
  van het tabblad worden gekoppelde rijen alleen opnieuw opgemaakt als er niets ingekort hoeft. "Volgende 6 films → 1–6"
  verdeelt de eerstvolgende zes films (eerst vandaag, dan morgen). Boven de films een zoekbalk die
  bij elke toets filtert, op titel en tijd (niet op zaal: die heten allemaal "Cinema", dan geeft
  één letter alles). Zelf typen kan ook; dat maakt de koppeling met de films los. Alles wordt meteen
  opgeslagen in `data/lichtkranten.json`; een andere breedte, en het openen van het tabblad, maakt de
  gekoppelde films opnieuw passend.
  **`lichtkrant.php`** (4 december, knop "Kopieerregel ↗" in het tabblad): alle 6 lichtkranten als
  **één lange regel** (6 × `tekens`, dus 300 tekens, geen regeleinde) met een knop **Kopiëren**, om in
  Kladblok te plakken. De eis van de eigenaar: de spaties moeten precies meekomen. Daarom kopieert de
  knop de regel zelf (`navigator.clipboard.writeText`, anders een verborgen tekstvak met
  `execCommand('copy')`), niet wat er op het scherm staat. Op het scherm staat de regel per
  lichtkrant afgebroken (`white-space: break-spaces`, vak precies `tekens` breed), zodat je hem kunt
  nalezen. Ook zelf selecteren en kopiëren geeft de echte regel. De pagina haalt elke 3 seconden de
  nieuwste stand op; niet ingelogd stuurt hij door naar het tabblad. Nog onbekend: wat een lichtkrant
  technisch is (scherm met browser of echt LED-bord) en hoe de tekst erop komt.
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
- **Hij werkt voor LAB-1** en heeft toestemming om het materiaal van lab-1.nl te gebruiken (posters,
  foto's, trailers); dat zei hij op 4 december bij de spotlights.
- **Geen extra handelingen.** Voor een demo wil hij alleen `git pull` op de laptop en de PHP-bestanden
  uploaden: niets met de hand kopiëren, geen `pip install`, geen instelwerk. "Dit is een demo, dus
  hard met deze data" (4 december). Bouw dan geen instelbaarheid waar niet om gevraagd is.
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
  Tabblad **Lobbyscherm & iPads**: modus, effect, filmgeschiedenis, achtergrond (video uit de map
  lobby-video of een kleur) en uitlijnen per scherm (lobby en elke iPad) met een echte miniatuur,
  zoals het oude `lobby-video/beheer.php`. Dat oude beheer stuurt nu door naar dit tabblad.
  Bij Uitlijnen staat boven de miniatuur een knop "… openen ↗" die het gekozen scherm echt opent, in
  een nieuw tabblad (4 december). Een rij van vijf links bovenaan het tabblad (één per scherm) heeft
  de eigenaar weer laten weghalen: "die 5 linkjes bovenaan hoeven niet".
  Volgorde op het paneel (zo gevraagd, 2 december): status, tekst over de video, modus,
  filmgeschiedenis, uitlijnen, speellijsten (licht gelige kaart, zodat ze opvallen in de donkere
  stijl), losse films (per map ingeklapt; een map die je openklapt blijft open, de map van de
  film die speelt is gemarkeerd).
- **Tekstlaag**: uit, aan, of **af en toe** (een aantal seconden de film schoon, dan faadt de
  tekst in, blijft een aantal seconden staan en faadt weer weg, steeds opnieuw; beide aantallen
  stel je in op het paneel, standaard 30 en 30; na het kiezen van een film of speellijst begint
  hij schoon),
  modus (aanstaande film fel, avond, alles even wit), filmgeschiedenis in minuten, en uitlijnen
  van Geheel, Titel en Lijst. De speler stuurt een miniatuur terug. Er ligt geen donkere laag
  over de film: alleen de letters met hun schaduw.
- **Eigen tekst** (4 december): op het paneel, in de kaart "Tekst over de video", een tekstvak met
  Tonen (of Ctrl+Enter) en Wissen. Staat er tekst, dan toont de laptop die **in plaats van** het
  filmprogramma: groot, in hoofdletters, Bebas Neue met schaduw, precies in het midden van het beeld;
  titel en lijst zijn dan weg. Lange tekst wordt kleiner tot hij past. Hooguit 300 tekens en 8 regels.
  De stand (uit, aan, af en toe) geldt ook voor de eigen tekst; staat de tekstlaag uit, dan zet Tonen
  hem aan. Leeg (of Wissen) = weer het programma.
  **Opmaak van de eigen tekst** (8 december): onder het tekstvak kies je de **kleur** (wit, het goud van
  LAB-1 of een eigen kleur), de **letter** (dik, dun, of gewoon met kleine letters), of de regels links,
  in het midden of rechts onder elkaar staan, en **per regel** een eigen grootte, letter en kleur
  (bijvoorbeeld de eerste regel groot, de tweede goud, de derde klein en dun). **Verplaatsen en
  vergroten** doe je in de kaart Uitlijnen: staat er een eigen tekst, dan is die daar het element (met
  een vak in de miniatuur), en werken de pijltjes, − en + en Standaard voor de eigen tekst; daaronder
  negen vaste plekken (linksboven tot rechtsonder). Past de tekst niet op de gekozen grootte, dan tekent
  de laptop hem kleiner en zegt het paneel op hoeveel procent. Naast de opmaak staat een miniatuur van
  wat de laptop toont. Elke klik gaat direct naar de laptop; ben je nog aan het typen, dan gaat de
  opmaak mee met Tonen.
- **Afbeelding over de video** (8 december): op het paneel, in de kaart "Afbeelding over de video" (boven
  Uitlijnen), upload je een afbeelding: PNG, JPG, GIF of WebP, hooguit 8 MB. Hij staat dan meteen over de film
  op de gekozen laptop. **Een PNG met doorzichtige delen blijft doorzichtig**: daar zie je de film doorheen. De
  afbeelding staat **los van de tekst**: hij blijft staan als de tekst uit is of bij 'af en toe' even weg is,
  en de tekst komt eroverheen. **Verplaatsen en vergroten** doe je in de kaart Uitlijnen: de afbeelding is daar
  een element (met een vak in de miniatuur), met dezelfde pijltjes, − en + en Standaard, de negen vaste plekken
  en een knop Schermvullend. Elke geüploade afbeelding blijft in een lijst staan (voor alle laptops) om later
  te **kiezen** (Tonen); met het kruisje haal je hem uit de lijst, wat geweigerd wordt zolang hij nog op een
  laptop aan staat. Hij staat ook over YouTube, niet tijdens een spotlight, en komt terug na een herstart van
  de speler. Een bewegende GIF staat stil.
- **YouTube als achtergrond** (8 december): op het paneel, in de kaart "YouTube als achtergrond" (boven de
  speellijsten), plak je een YouTube-link en klik je Afspelen. De laptop speelt die video dan in plaats van de
  films, **in een lus**, tot je Stoppen klikt of een film of speellijst kiest. De tekst over de video werkt er
  gewoon overheen. Elke link die je afspeelt blijft in een lijst staan (voor alle laptops), zodat je er later
  één kunt **kiezen**; met het kruisje haal je hem eruit. De laptop zoekt de video eerst op: tot dat gelukt is,
  en als YouTube het niet doet (video weg, geen internet), **spelen de films gewoon door** en staat de reden op
  het paneel; de laptop probeert het dan steeds opnieuw (na 30 seconden, oplopend tot elke 10 minuten). Het
  hulpprogramma dat daarvoor nodig is (yt-dlp) haalt de speler de eerste keer zelf op. +30 s en Spring naar
  werken ook in de YouTube-video; Vorige en Volgende niet (het paneel zegt dat). Na een herstart van de
  speler komt de YouTube-video vanzelf terug (eerst even een film, tot hij gevonden is).
- **Spotlight** (4 december; een demo, zie hoofdstuk 8): één film of één evenement uitgelicht, in een
  lus tot je hem stopt. De laptop speelt de trailer en tekent er live een voorstelling overheen:
  het LAB-1-logo dat volloopt, de titel letter voor letter, stukken trailer met geluid en een balk
  onderin, de cast naast de poster, de **agenda** (alle komende dagen met tijden en zalen, uit het
  programma van lab-1.nl), perscitaten, het verhaal, de eerstvolgende voorstelling met een klok die
  aftelt, en een slotkaart met QR-code naar de tickets. Achter de kaarten speelt de trailer vertraagd
  en zonder geluid. Het logo komt vaak terug: in de hoek, als contour die bij elke overgang oplicht
  en als vaag watermerk achter de kaarten.
  Er zitten **twee spotlights in de repository**: `behemoth` (film) en `vroegpieken` (evenement, met
  de foto's van de website als kaarten, de muziekstijlen in plaats van de cast, beide data, en
  confetti). Op het paneel, in de kaart **Spotlight** (onder de status): per spotlight een knop
  Starten, en Stoppen. Een film of speellijst kiezen beëindigt hem ook; Vorige en Volgende gaan dan
  naar de vorige of volgende scène. Zolang hij speelt staat de gewone tekstlaag uit.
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
En als de opdracht een afbeelding noemt die nog niet op de laptop staat:
`GET api.php?action=afbeelding_bestand&naam=<naam>`, header `X-Api-Key`. Antwoord: het bestand zelf (404 als
het er niet meer is).

Status (zie `KioskWindow.status_snapshot`):

| veld | betekenis |
|---|---|
| `id` | naam van de speler |
| `video` | film die nu speelt (pad binnen de videomap), of null |
| `playlist`, `playlist_index`, `playlist_count` | speellijst die speelt en de hoeveelste film |
| `playlists` | lijst `{name, count, missing}` van de speellijsten op deze laptop |
| `videos` | alle films in de videomap, relatieve paden met `/` |
| `position`, `duration`, `paused` | voortgang in seconden |
| `overlay` | stand van de tekstlaag (`aan`, `af_en_toe`, `modus`, …), plus `programma` (ok/fout/laden), `films`, `titel`, `zichtbaar` (staat er nu tekst op het scherm), `klaar` (laag getekend: `rects` en miniatuur kloppen), `fase` en `fase_rest` (alleen bij 'af en toe': verborgen/in/zichtbaar/uit en de seconden tot de volgende fase), `rects` (vakken van `geheel`, `titel`, `lijst`; bij een eigen tekst alleen `eigen`), `preview_at`, en soms `preview` (JPEG in base64). Bij een eigen tekst ook `eigen_schaal`: 100 = op de gevraagde grootte, lager = zoveel procent ervan omdat hij anders niet past. Voor de afbeelding over de video: `afbeelding` (`{naam, s, x, y}` zoals de laptop hem heeft; zo ziet het paneel dat deze speler afbeeldingen kent, een speler van ervoor laat het veld weg), `afbeelding_staat` (`{toestand, fout}`: toestand leeg, `ophalen`, `klaar` (op de laptop, nu niet in beeld), `toont` of `fout`) en `rects.afbeelding` als hij in beeld staat. De miniatuur bevat ook de afbeelding (onder de tekst) en komt ook mee als de tekst uit staat maar er een afbeelding is; `klaar` gaat alleen over de tekst |
| `settings_open` | true als het instellingenvenster open staat |
| `spotlight` | `{actief, titel, scene, positie, duur, voorstelling, films}`: `actief` is de naam van de spotlight die speelt (of null), `scene` de scène van nu, `positie` en `duur` de plek in de lus (seconden), `voorstelling` de regel met de eerstvolgende voorstelling, `films` de spotlights op deze laptop als `{naam, titel}`. Tijdens een spotlight is `video` null en zijn `position` en `duration` die van de lus |
| `youtube` | `{kan, wens, speelt, titel, toestand, fout}`: `kan` is altijd true (zo ziet het paneel dat deze speler YouTube kent; een speler van ervoor laat het veld weg), `wens` het nummer van de gevraagde video (of null), `speelt` het nummer als hij echt speelt, `titel` de titel volgens YouTube, `toestand` leeg, `zoeken`, `ophalen` (yt-dlp wordt opgehaald), `klaar` (gevonden, begint zo), `speelt`, `fout` (lukt niet, probeert het opnieuw) of `opgegeven` (drie keer afspelen mislukt, wacht op een nieuwe klik), `fout` de reden. Speelt YouTube, dan is `video` null en zijn `position` en `duration` die van de YouTube-video |
| `error` | foutmelding voor het paneel, of leeg (ook de reden als YouTube niet lukt) |
| `hostname`, `version`, `videos_dir`, `seq_applied` | ter informatie |

Opdracht (zie `KioskWindow.apply_command`):

```json
{
  "seq": 41,
  "video": "map/film.mp4",
  "playlist": null,
  "spotlight": null,
  "youtube": null,
  "skip": {"n": 0, "delta": 0},
  "seek": {"n": 3, "delta": 30, "naar": null},
  "rescan": 0,
  "overlay": {
    "aan": true, "af_en_toe": false, "ritme": {"tekst": 30, "schoon": 30}, "modus": "highlight", "geschiedenis": 30,
    "eigen_tekst": "",
    "eigen_opmaak": {"s": 100, "x": 0, "y": 0, "lijn": "midden", "kleur": "#ffffff", "letter": "dik", "regels": []},
    "afbeelding": {"naam": "", "s": 40, "x": 0, "y": 0},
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
- `eigen_tekst`: leeg = het filmprogramma; anders deze tekst in plaats van het programma. Regels
  gescheiden door `\n`, spaties per regel samengevoegd, hooguit 300 tekens (tekens, geen bytes) en
  8 regels. Het paneel stuurt `eigen_tekst` bij `cmd: overlay`; te lang of te veel regels wordt
  geweigerd met een foutmelding, nooit ingekort. De speler meldt de tekst terug in `status.overlay`
  (zo ziet het paneel of de laptop hem heeft; een speler van ervoor laat het veld weg en toont
  gewoon het programma).
- `eigen_opmaak`: hoe de eigen tekst eruitziet. `s` = grootte in procent van de standaardmaat (20..400;
  100 = de maat van de titel). `x`, `y` = de plek **binnen de vrije ruimte**: -50 = tegen de linker- of
  bovenrand, 0 = midden, 50 = tegen de rechter- of onderrand (dus geen afstand in procent van het
  scherm zoals bij `uitlijning`: zo kan de tekst nooit van het scherm af). `lijn` = `links`, `midden`
  of `rechts` (de regels onder elkaar). `kleur` = `#rrggbb`. `letter` = `dik` (Bebas Neue Bold), `dun`
  (Bebas Neue Light) of `gewoon` (een letter met kleine letters, van de computer zelf). `regels` = per
  regel van `eigen_tekst` (zelfde volgorde, lege regels tellen mee) `{s, kleur, letter}`: `s` 30..300
  in procent van de grootte van het geheel, `kleur` en `letter` null = zoals het geheel. Het paneel
  stuurt `eigen_opmaak` bij `cmd: overlay`; alleen de meegestuurde velden veranderen. Iets ongeldigs
  (onbekende kleur, letter of lijn, geen getal, meer dan 8 regels) wordt geweigerd; een getal buiten de
  grenzen wordt de grens. Wordt de tekst korter of gewist, dan vervalt de opmaak van de regels die er
  niet meer zijn. De speler meldt de opmaak terug in `status.overlay.eigen_opmaak`; een speler van
  ervoor laat het veld weg en toont de tekst wit in het midden (het paneel zegt dat dan). Een paneel
  van ervoor stuurt het veld niet: dan geldt de standaard hierboven.

- `afbeelding` (in `overlay`): een afbeelding over de film, los van `aan` en `af_en_toe`. `naam` = het bestand
  op het paneel, of leeg voor geen afbeelding. Een naam is altijd de eerste 16 tekens van het controlegetal
  (SHA-256) van de inhoud plus de soort: `^[0-9a-f]{16}\.(png|jpg|gif|webp)$`. **De laptop krijgt nooit een
  adres of een pad**: hij haalt `naam` op bij zijn eigen paneel (`action=afbeelding_bestand`), controleert dat
  de inhoud bij de naam hoort en bewaart het bestand in `afbeeldingen/`; al het andere negeert hij. `s` = hoe
  groot, in procent van het scherm (5..100): de afbeelding past binnen dat deel van de breedte én van de
  hoogte, de verhouding blijft, 100 = zo groot als op het scherm past. `x`, `y` = de plek binnen de vrije
  ruimte, net als bij `eigen_opmaak` (-50 = tegen de linker- of bovenrand, 0 = midden, 50 = tegen de rechter-
  of onderrand). Het paneel stuurt `afbeelding` bij `cmd: overlay`; alleen de meegestuurde velden veranderen.
  Een naam die geen naam is, een afbeelding die niet op het paneel staat of iets dat geen getal is wordt
  geweigerd; een getal buiten de grenzen wordt de grens. Een speler van ervoor kent het veld niet en toont
  niets (het paneel zegt dat dan); een paneel van ervoor stuurt het veld niet: dan is er geen afbeelding.

- `spotlight`: de naam van een map in `spotlight/` op de laptop, of null. Staat er een naam, dan
  speelt de laptop die spotlight en niet `video` of `playlist`; bestaat hij op die laptop niet, dan
  speelt de film gewoon door en staat de fout in `status.error`. Het paneel stuurt `cmd: spotlight`
  met `naam` (leeg = stoppen); de server weigert een naam die de laptop niet in
  `status.spotlight.films` meldt. `cmd: play` en `cmd: playlist` zetten `spotlight` op null. Tijdens
  een spotlight is `skip` de volgende of vorige scène en doet `seek` niets. Een speler van ervoor
  kent het veld niet en speelt gewoon door.

- `youtube`: het nummer van een YouTube-video (precies 11 tekens uit `A-Z a-z 0-9 _ -`), of null. Staat er
  een nummer, dan speelt de laptop die video in een lus en niet `video` of `playlist` (een `spotlight` gaat
  nog voor). **De laptop krijgt nooit een link**: het paneel stuurt `cmd: youtube` met `url` (een link of een
  nummer; leeg = stoppen), de server haalt het nummer eruit (`youtube_id()` in `lib.php`) en weigert al het
  andere; de laptop maakt van het nummer zelf het adres en negeert alles wat geen nummer is. `cmd: play` en
  `cmd: playlist` zetten `youtube` op null; `cmd: youtube` zet `spotlight` op null; `next` en `prev` worden
  geweigerd zolang `youtube` gezet is. Meldt de laptop geen `status.youtube.kan` (oude speler), dan weigert de
  server `cmd: youtube` met de uitleg dat die laptop `git pull` nodig heeft. Een speler van ervoor kent het
  veld niet en speelt gewoon door.

**Paneel naar server** (ingelogde sessie plus CSRF-token, dus niet voor de speler):
`GET api.php?action=players`, `GET api.php?action=status&player=<id>`,
`POST api.php?action=command` met `{csrf, player, cmd, …}` waarbij `cmd` is
`play | playlist | spotlight | youtube | next | prev | seek | rescan | overlay | uitlijnen`, en `GET preview.php?player=<id>`.
`GET api.php?action=youtube` geeft de bewaarde YouTube-video's `{lijst: [{id, titel}]}` (één lijst voor alle
laptops, `data/youtube.json`, de nieuwste eerst, hooguit 40: is hij vol, dan weigert de server een nieuwe);
`POST api.php?action=youtube` met `{csrf, weg: <nummer>}` haalt er een uit. `cmd: youtube` zet een nieuwe
video zelf in de lijst; de titel vraagt de server aan YouTube (oEmbed), lukt dat niet dan toont het paneel
de titel die de laptop meldt.
`GET api.php?action=afbeeldingen` geeft de geüploade afbeeldingen `{lijst: [{naam, titel, b, h, bytes, at}],
max_bytes}` (één lijst voor alle laptops, `data/afbeeldingen.json`, de bestanden in `data/afbeeldingen/`, de
nieuwste eerst, hooguit 40: is hij vol, dan weigert de server een nieuwe); `POST api.php?action=afbeeldingen`
met `{csrf, weg: <naam>}` haalt er een uit (geweigerd zolang hij in de opdracht van een laptop staat).
`POST api.php?action=afbeelding_nieuw` neemt een upload aan: de inhoud van de aanvraag is het bestand zelf
(geen formulier), het CSRF-token staat in de header `X-Csrf` en de bestandsnaam (alleen om te tonen) als
%-code in `X-Titel`. De server kijkt naar de inhoud (PNG, JPG, GIF of WebP; hooguit 8 MB en 8000 pixels breed
of hoog), niet naar de naam. Antwoord: `{nieuw: {naam, …}, lijst}`; dezelfde afbeelding nog eens uploaden geeft
de regel die er al stond. `GET api.php?action=afbeelding_bestand&naam=` werkt ook met de sessie van het paneel
(voor de plaatjes in de lijst).
`player: "all"` werkt al voor `overlay` en `uitlijnen`; er is nog geen knop voor.

**Tabblad Lobby** (ook sessie plus CSRF): `GET api.php?action=lobby` geeft de instellingen en keuzes
van lobby-video (`config`, `modi`, `effecten`, `geschiedenis`, `schermen`, `stap`, `videos`, `url`).
`POST api.php?action=lobby` met `{csrf, modus | effect | geschiedenis | video | kleur}` en
`POST api.php?action=lobby_uitlijnen` met `{csrf, scherm, element, dx, dy, ds}` schrijven
`../lobby-video/config.json`, met dezelfde regels als het oude beheer. Waar lobby-video staat:
`LOBBY_DIR` en `LOBBY_URL` in `lib.php` (in `config.php` aan te passen).

**Tabblad Lichtkranten** (sessie plus CSRF): `GET api.php?action=lichtkrant` geeft
`{tekens, rijen[6], films[6], regels[6], bijgewerkt}`; `films[i]` is een lijst van 0, 1 of 2 films
`{dag, tijd, titel, zaal}` uit het programma op lichtkrant i (leeg: zelf getypt of leeg; de oude vorm,
één film of null, wordt nog gelezen). `rijen[i]` is de tekst zonder opvulling; bij twee films zet het
paneel daar de ruimte tussen de films al in. `regels[i]` is wat er echt op de lichtkrant moet staan:
`rijen[i]` in het midden, met spaties opgevuld tot precies `tekens` (oneven rest: de extra spatie
rechts). `POST api.php?action=lichtkrant` met `{csrf, tekens?, rijen?, films?}` bewaart
`data/lichtkranten.json` (meer dan twee films op één lichtkrant wordt geweigerd).
`GET lichtkrant.php` (sessie) is een pagina met alle `regels` achter elkaar als één regel en een kopieerknop. Tekens tellen als tekens,
niet als bytes (é en € zijn één); een rij langer dan `tekens` wordt geweigerd, regeleinden en tabs
worden spaties. `GET api.php?action=programma` geeft het filmprogramma `{dagen: [{dag, films}]}`
(cache `data/programma-cache.json`, een minuut; bij een storing de versie van vandaag).

## 5. Bestanden

```
player.py                entry point: PATH voor libmpv, logging, QApplication, KioskWindow
cineplayer/
  config.py              settings.json en state.json, parse_overlay, uitlijning, update_settings
  library.py             videomap inlezen, natuurlijk gesorteerd; resolve_video (geen pad-ontsnapping)
  remote.py              post_status + Poller (QThread) naar api.php
  controller.py          libmpv: play, play_list, step, seek, hervatten, set_overlay, tempo en geluidssterkte
  programma.py           feed lab-1.nl/list2 lezen; lijst, titel en highlight zoals index.php van de site
  overlay.py             tekstlaag tekenen als QImage: Bebas Neue, maten uit de CSS van de site
  tekstlaag.py           tekstlaag bijhouden: feed per minuut, hertekenen, miniatuur, in mpv zetten, faden
  ritme.py               ritme van de stand 'af en toe': fase en dekking op tijdstip t (geen Qt)
  scherm.py              op welk scherm de speler komt: instelling, of waar het cmd-venster stond
  playlists.py           speellijstbestanden lezen, bewaren in playlists/, films opzoeken
  spotlight.py           spotlight zonder Qt: film.json lezen, speeltijden en data, de stand (aftellen), het draaiboek
  spotlight_beeld.py     spotlight tekenen: per scène de laag over de trailer (losse plaatjes, 25 keer per seconde)
  spotlight_laag.py      spotlight afspelen: stuurt mpv (springen, tempo, geluid) en zet de laag erin
  youtube.py             YouTube zonder Qt: nummer uit een link, yt-dlp ophalen (met controlegetal), de video opzoeken
  youtube_speler.py      YouTube afspelen: opzoeken in een eigen draad, starten, de lus bewaken, terugvallen op de films
  afbeelding.py          afbeelding over de film zonder Qt: de naam controleren, ophalen bij het paneel, de plek uitrekenen
  afbeelding_laag.py     afbeelding over de film: ophalen in een eigen draad, inlezen, op maat in mpv zetten (onder de tekst)
  main_window.py         KioskWindow: alles aan elkaar; opdrachten toepassen; status
  settings_window.py     het kleine instellingenvenster na het kruisje
fonts/                   Bebas Neue en Unibody 8 Pro (van de lobby-website)
beeld/lab1-logo.png      het LAB-1-logo, wit op doorzichtig (van de site, vergroot en strak gemaakt)
spotlight/<naam>/        één spotlight: film.json, poster, trailer.mp4 en eventueel foto's. In git: behemoth, vroegpieken
tools/dev_server.py      bootst api.php na op poort 8765, zonder login, meerdere spelers
tests/                   pytest: library, config, verbinding, programma-logica, speellijsten, tekstlaag, ritme,
                         opdrachten, scherm, kioskvenster met nep-mpv (doorspelen, willekeurige start), spotlight,
                         youtube (link herkennen, ophalen, opzoeken, de bewaker met een nep-klok),
                         afbeelding (naam, plek, ophalen bij een nep-paneel, de laag met nep-mpv, de miniatuur)
```

`spotlight/<naam>/film.json`: `titel`, `kop`, `regie`, `cast`, `tekst`, `feiten`, `citaten` (`tekst`,
`bron`), `url` (tickets), `poster`, `trailer` (`bestand`, `stukken` = stukken op gewone snelheid met
geluid, `sfeer` = stukken die vertraagd achter de kaarten spelen; seconden `[van, tot]`), `geluid` en
`qr` (de blokjes van de QR-code, zodat de laptop geen extra pakket nodig heeft). Een evenement heeft
daarbij `"soort": "evenement"`, `data` (`datum`, `tijd`, `tot`: het staat niet in het filmprogramma),
`fotos`, `fotos_tekst`, `labels` (de kleine opschriften; standaard in `LABELS` in `spotlight.py`),
`accent` en `confetti` (kleuren). Alleen bestandsnamen uit de eigen map tellen.

Niet in git, per laptop: `settings.json` (kopieer `settings.example.json`), `state.json`,
`player.log`, `programma-cache.json`, `playlists/`, de inhoud van `videos/`, `libmpv-2.dll`, de
voorbeeldopnamen `spotlight/voorbeeld-*`, en de map `hulp/` (daar zet de speler zelf `yt-dlp.exe` neer,
voor YouTube), en de map `afbeeldingen/` (de afbeeldingen die de speler bij het paneel ophaalt; de nieuwste 20
blijven staan).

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
6. Voor YouTube hoeft er niets geïnstalleerd: de speler haalt `yt-dlp.exe` zelf op (24 MB, naar `hulp/`) zodra
   iemand op het paneel de eerste YouTube-video kiest. De laptop moet daarvoor `github.com` en `youtube.com`
   kunnen bereiken. Blokkeert de virusscanner het bestand, dan staat op het paneel "yt-dlp starten mislukt".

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
- **Eén beheer voor laptops en lobby-video** (3 december, gevraagd door de eigenaar): tabbladen in
  het paneel, **één wachtwoord** (dat van het paneel), de adressen van het lobbyscherm en de iPads
  blijven hetzelfde, en `lobby-video/beheer.php` stuurt door naar `../laptops/index.php?tab=lobby`.
  De oude code van `beheer.php` staat er nog onder (terug: de regels `header` en `exit` weghalen).
  Het tabblad gebruikt de `config.php` van lobby-video, zodat modussen, effecten en schermen maar op
  één plek staan. De effecten, videokeuze en iPads horen bij lobby-video, niet bij de laptops.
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
- **Eigen tekst in plaats van alles** (4 december). De eigenaar wilde "een eigen tekst kunnen
  invullen die getoond wordt" en koos uit drie mogelijkheden (in plaats van alles, in plaats van de
  lijst met de titel erboven, erbij onderaan) voor "in plaats van alles". De tekst trekt zich niets
  aan van de uitlijning van het programma: Geheel staat standaard 7 % lager (voor titel plus lijst), en
  daardoor zakte de eigen tekst eerst te laag en raakte een lange tekst de onderrand. Zonder opmaak
  staat hij precies in het midden. Te lang wordt geweigerd, niet ingekort (dezelfde eis als bij de
  lichtkranten: nooit stil afbreken). Tonen zet een uitgeschakelde tekstlaag aan, want een tekst
  invullen en niets zien is verwarrend; 'af en toe' blijft 'af en toe'.
- **Opmaak van de eigen tekst** (8 december). De eigenaar: "ik wil de eigen tekst wel beter kunnen
  instellen", en koos alle vier de mogelijkheden: grootte, plek op het scherm, kleur, en per regel
  anders. Tijdens het bouwen zei hij: "ook een eigen tekst moet je kunnen verplaatsen en vergroten, in
  dat ene scherm waar je het kunt instellen". Daarom zitten **grootte en plek in de kaart Uitlijnen**
  (de eigen tekst is daar een element, met dezelfde pijltjes en − +) en niet als losse knoppen bij het
  tekstvak; die stonden daar eerst en zijn weer weggehaald. Kleur, letter en per regel staan wel bij
  het tekstvak. Keuzes van Claude, niet apart gevraagd: (1) de plek is een deel van de vrije ruimte en
  geen afstand, zodat de tekst nooit van het scherm kan en de pijltjes nooit 'dood' zijn; (2) past de
  tekst niet op de gekozen grootte, dan wordt hij kleiner getekend en meldt het paneel dat (niets
  afbreken, niets stil doen); (3) 'gewoon, met kleine letters' is een letter van de computer zelf
  (Segoe UI op Windows), omdat Bebas Neue alleen hoofdletters heeft en er geen extra bestand bij mocht
  komen; (4) de opmaak per regel hoort bij het regelnummer: een nieuwe tekst erft de opmaak van de
  vorige, Wissen haalt hem weg, "Opmaak terug naar standaard" zet alles terug; (5) een van de negen
  vaste plekken zet ook de regels links, in het midden of rechts.
- **Afbeelding over de video** (8 december). De eigenaar: "ook wil ik een afbeelding kunnen plaatsen als
  overlay. met als het een png is transpararantie". Meer zei hij er niet over; er is niets nagevraagd. Keuzes
  van Claude, niet apart gevraagd: (1) de afbeelding is een **eigen laag, los van de stand van de tekst** (een
  logo in de hoek wil je ook zien als de tekst uit is; wil je hem weg, dan haal je hem van het scherm); de
  tekst komt eroverheen; (2) **uploaden op het paneel**, de laptop haalt het bestand zelf op: zo hoeft er op de
  laptop niets met de hand gekopieerd (zijn eis: alleen `git pull` en uploaden); (3) grootte en plek zitten
  **in de kaart Uitlijnen**, zoals hij dat bij de eigen tekst wilde, en werken hetzelfde: de plek is een deel
  van de vrije ruimte, dus de afbeelding kan nooit van het scherm af; (4) de grootte is een deel van het
  scherm (standaard 40 %), met een knop Schermvullend voor een kader of een beeldvullende plaat; (5) de
  afbeeldingen zijn **één lijst voor alle laptops** (hooguit 40; vol = weigeren, nooit stil iets weggooien), en
  uit de lijst halen wordt geweigerd zolang hij ergens aan staat; (6) tijdens een spotlight is hij niet te
  zien (de spotlight tekent zijn eigen beeld); (7) een bewegende GIF staat stil: alleen het eerste beeld;
  (8) wisselen van afbeelding houdt de plek en de grootte van de vorige. Niet gebouwd en niet gevraagd:
  meerdere afbeeldingen tegelijk, de afbeelding laten meefaden met 'af en toe', doorzichtiger maken, en een
  knop voor alle laptops tegelijk.
- **YouTube als achtergrond, op de laptops** (8 december). De eigenaar: "ik wil ook een youtube link kunnen
  afspelen als achtergrond ... ik moet m wel kunnen kiezen. hij moet blijven loopen", met als voorbeeld een
  haardvuur van drie uur (`bFivPcgQARo`). Op de vraag waar: **"Op de laptops"** (niet het lobbyscherm). Op de
  vraag hoe het hulpprogramma yt-dlp op de laptops komt: **"Speler haalt het zelf op"**: de speler downloadt
  `yt-dlp.exe` bij de makers (github.com/yt-dlp, met controle van het controlegetal) en vervangt het als
  YouTube iets verandert; hij hoeft alleen `git pull` te doen. Alleen yt-dlp is zo goedgekeurd: komt er ooit
  nog een programma bij (yt-dlp waarschuwt dat het later een JavaScript-programma als deno nodig kan hebben),
  vraag het dan eerst. Keuzes van Claude, niet apart gevraagd: (1) **streamen, niet downloaden**: mpv speelt
  de video rechtstreeks van YouTube (een haardvuur van drie uur is 3 GB, en samenvoegen vraagt ffmpeg, dat
  niet op de laptops staat); zonder internet dus geen YouTube, dan spelen de films; (2) **eerst opzoeken, dan
  pas de film onderbreken**, en bij elke storing terug naar de films in plaats van een zwart scherm; (3) de
  laptop krijgt **alleen het nummer** van de video, nooit een link of vrije tekst; (4) de lijst met bewaarde
  links is **één lijst voor alle laptops** en vult zichzelf (elke afgespeelde link), zonder aparte knop
  "bewaren"; (5) hooguit 1080p en liefst H.264, omdat hardware-decoderen uit staat; (6) lukt het afspelen op
  een laptop drie keer achter elkaar niet, dan stopt het proberen tot iemand de video opnieuw aanklikt: elke
  poging onderbreekt de film een paar seconden; (7) Vorige en Volgende doen niets bij YouTube en zeggen dat.
  Dat het een video van iemand anders is die in een openbare ruimte speelt, is aan de eigenaar.
- **Spotlight is een demo, hard met deze data** (4 december). De eigenaar vroeg: "ga helemaal los met
  1 film ... noem de acteurs, gebruik stukken van de trailer ... ik wil de potentie zien ... impress
  me", daarna "gebruik ook het logo van lab 1", en "doe hetzelfde met 1 voorbeeld evenement"
  (lab-1.nl/event/vroegpieken). Zijn eisen na de eerste versie: **heel duidelijk laten zien wanneer
  het in LAB-1 te zien is, de komende dagen** (vandaar de aparte agenda-scène en de regel met de
  eerstvolgende voorstelling in bijna elk beeld), **het logo regelmatiger tussendoor**, en **soms
  sfeervol, subtiel de contouren van het logo**. Toen het instelbaar begon te worden zei hij: "dit is
  een demo test, dus hard met deze data, ik moet geen andere handelingen hoeven doen dan git pull en
  upload". Daarom zitten de twee spotlights met poster, trailer en foto's ín git (eerst stond
  `spotlight/` in `.gitignore`; toen meldde de laptop "geen spotlights") en staat de QR-code als
  blokjes in film.json (geen `pip install segno`). Er is bewust geen knop om een spotlight te maken.
- **Het is dynamisch, geen gerenderde film** (zijn vraag van 4 december). De laptop tekent alles
  live; speeltijden en aftellen komen elke minuut uit het programma van de site. De opnamen
  `spotlight/voorbeeld-*.mp4` zijn alleen gemaakt om het zonder laptop te laten zien. Wat nog met de
  hand is gevuld: poster, trailerbestand, teksten, en welke stukken van de trailer (zie hoofdstuk 10).
- **Bij de spotlight mag het beeld wel donker**: de kaarten leggen 50 tot 74 % zwart over de vertraagde
  trailer, opening en slotkaart zijn helemaal dicht. Het besluit "geen donkere laag over de film"
  hierboven gaat over de gewone tekstlaag.
- **Gegevens van de voorbeelden.** Behemoth: de website noemt Matthew Lillard en niet Eva Victor, de
  poster noemt Eva Victor; beide staan in de cast. De perscitaten zijn van de tekstkaarten in de
  trailer gelezen. Vroeg Pieken: de website noemt 4 december 2026 (20:00 tot 00:30) en "26 Feb";
  het jaar 2027 en dezelfde tijden voor februari zijn door Claude aangenomen. De trailer van
  Behemoth komt van YouTube (20th Century Studios NL), die van Vroeg Pieken van het kanaal van LAB-1.

## 9. Valkuilen in de techniek

- mpv tekent in een eigen native venster en verbergt Qt-widgets die erboven liggen. Daarom is het
  kruisje een los venstertje zonder ouder, en zit de tekst **in mpv zelf** (`overlay-add`, BGRA,
  premultiplied). De `QImage` moet blijven leven zolang mpv hem gebruikt; `PlayerController`
  houdt hem vast en zet hem opnieuw na elke `play`.
- De tekstlaag wordt getekend in **fysieke pixels** van het videovenster (let op schermschaal).
- **Bebas Neue heeft alleen hoofdletters**: de kleine letters in het bestand zijn dezelfde tekens.
  Tekst met kleine letters vraagt dus een andere letter (`gewoon` bij de eigen tekst). De dunne letter
  (`BebasNeue-Light.ttf`) wordt pas geladen als iemand hem kiest.
- **Schaduw van de eigen tekst**: per regel, en alleen in de strook rond die regel
  (`_draw_shadow_strook`). Elke regel kan een andere maat hebben; per maat een heel beeld vervagen duurt
  op een trage laptop te lang.
- **Paneel, opmaak van de eigen tekst**: snel klikken wordt één opdracht (250 ms wachten), en het
  paneel neemt daarna 1,5 seconde de stand van de server niet over, anders springt een knop even terug
  door een antwoord dat al onderweg was. Zolang het tekstvak nog niet verstuurd is, wacht de opmaak op
  Tonen.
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
- **YouTube en mpv**: mpv speelt een YouTube-adres af met zijn ingebouwde **ytdl-hook** (een Lua-script in
  libmpv) en die start yt-dlp. In libmpv staat die hook standaard uit; `PlayerController.gebruik_ytdlp` zet
  hem aan zodra de eerste YouTube-video start. De volgorde telt: eerst het pad van yt-dlp doorgeven
  (`change-list script-opts append`, dat neemt een Windows-pad letterlijk), dan pas `ytdl=yes`, want een
  oudere hook leest zijn instelling alleen bij het laden. De map `hulp/` staat ook in PATH, als vangnet. Een
  libmpv zonder Lua kan geen YouTube: dan meldt het paneel "afspelen mislukt" en na drie keer "gestopt".
- **Het adres van YouTube verloopt** na een uur of zes. De lus doet mpv zelf (`loop-file=inf`, zonder
  onderbreking); `youtube_speler.py` laadt de video opnieuw (vers adres) als het adres ouder is dan 4,5 uur en
  de video net opnieuw begint, of meteen als het ouder is dan 5 uur en een kwartier. **Opnieuw laden geeft een
  paar seconden zwart** (yt-dlp draait dan weer); dat is ook zo bij de start.
- **yt-dlp**: het losse programma (`yt-dlp.exe`) heeft geen Python of ffmpeg nodig. Het start traag (een paar
  seconden, het pakt zichzelf uit) en loopt geregeld achter op YouTube: mislukt het opzoeken met een bestand
  van meer dan een dag oud, dan haalt de speler één keer de nieuwste. yt-dlp van december 2026 waarschuwt dat
  opzoeken zonder JavaScript-programma (deno) later niet meer werkt; nu werkt het zonder.
- **Titels van YouTube zijn tekst van buiten**: in `index.php` gaan ze met `JSON_HEX_TAG` de pagina in en
  altijd door `esc()`.
- **Spotlight en mpv**: de trailer speelt in mpv; de laag regelt de rest. Elke scène komt uit zwart en
  gaat naar zwart (0,5 en 0,35 s); onder dat zwart springt mpv naar het volgende stuk en verandert het
  tempo (kaarten 0,5, trailerstukken 1,0) en het geluid. `SpotlightLaag.stop()` zet tempo en geluid
  terug; gebeurt dat niet, dan speelt de volgende film vertraagd en stil.
- **Spotlight en rekentijd**: alles wat duur is (schaduw vervagen, poster met gloed, logo, contour,
  fotokaarten) wordt één keer gemaakt (`Tekenaar.warm`) en daarna alleen verschoven. `sleutel()` zegt
  of een beeld anders is dan het vorige; staat alles stil, dan gaat er niets naar mpv. Confetti maakt
  elk beeld anders: die scènes tekenen 25 keer per seconde. Is een laptop te traag, dan tekent hij
  minder beelden per seconde (tot 8), de film hapert niet.
- **Vervagen vraagt `QApplication`**, niet `QGuiApplication` (`_blurred` gebruikt een QGraphicsScene):
  een los script met `QGuiApplication` crasht zonder melding.
- **Ingebrande ondertitels en tekstkaarten in een trailer**: kies `sfeer`-stukken zonder, want onder
  een kaart staat zo'n ondertitel dwars door de tekst. Een stuk begint precies op de opgegeven
  seconde: een tekstkaart die 0,1 s eerder eindigt, zie je nog net.
- **Twee lagen in mpv**: de tekst (en de spotlight) is laag 1 en zo groot als het hele beeld; de afbeelding
  is laag 0, alleen zo groot als de afbeelding zelf, met zijn plek als x en y van `overlay-add`
  (`PlayerController.set_afbeelding`). mpv tekent de lagen op volgorde van nummer (zo staat het in zijn
  broncode, `recreate_overlays` in `player/command.c`; in de handleiding staat het niet), dus de tekst komt
  boven de afbeelding. Ook deze `QImage` moet blijven leven en wordt na elke `play` en `play_list` opnieuw gezet.
- **De afbeelding mag niet knipperen bij een andere film**: `_apply_state` zet eerst alles uit en daarna weer
  aan. `Afbeeldinglaag.set_actief(False)` haalt de afbeelding daarom pas een tel later weg (een wekker van
  0 ms); wordt hij intussen weer aangezet, dan gebeurt er niets.
- **Alleen de afbeelding anders = de tekst niet opnieuw tekenen**: `Tekstlaag.configure` vergelijkt de
  instellingen zonder `afbeelding`. De miniatuur wordt wel opnieuw gemaakt (`afbeelding_veranderd`): grijs,
  daarop de afbeelding, daarop de tekstlaag. Staat de tekst uit, dan is `klaar` onwaar maar gaat de miniatuur
  toch mee zolang er een afbeelding in beeld is; het paneel kijkt daarvoor naar `rects.afbeelding`.
- **De naam van een afbeelding is zijn controlegetal**: dezelfde naam is altijd dezelfde inhoud. Daarom mag
  de laptop bewaren wat hij heeft, mag de browser de plaatjes voor altijd bewaren (`immutable`), en kan de
  server op een bestaande naam nooit een ander bestand neerzetten zonder dat de laptop het merkt.
- **Uploaden is de inhoud van de aanvraag, geen formulier**: dan telt alleen `post_max_size` van de server
  (meestal 8 MB of meer) en niet `upload_max_filesize` (vaak 2 MB). Is het bestand groter dan
  `post_max_size`, dan gooit PHP de inhoud weg vóór het script begint (en met `display_errors` aan, zoals bij
  `php -S`, komt er dan geen geldig antwoord meer). Het paneel kijkt daarom eerst zelf naar de grootte, met
  de grens die de server opgeeft (`afbeelding_max_bytes()`).
- **`action=afbeelding_bestand` staat in `api.php` vóór de inlogcontrole**, omdat de laptop geen sessie
  heeft: eerst de API-sleutel, anders de sessie (en die meteen weer sluiten, anders wachten de plaatjes van
  de lijst op elkaar).
- **Grote afbeeldingen**: Qt leest niets in dat meer dan 256 MB geheugen vraagt; daarom weigert het paneel
  meer dan 8000 pixels breed of hoog. Wat groter is dan 3840 pixels verkleint de laptop bij het inlezen.
- **Afbeeldingen van buiten**: de bestandsnaam van een upload is tekst van buiten (in `index.php` met
  `JSON_HEX_TAG` de pagina in en altijd door `esc()`), en SVG wordt niet aangenomen (daar kan script in zitten).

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
   Op 3 december kwamen de tabbladen erbij; zet dan ook `lobby-video/beheer.php` (doorverwijzing)
   in `/lab-1/lobby-video/`. Op 4 december kwam het nieuwe bestand `lichtkrant.php` erbij, en de
   eigen tekst en de spotlight (`index.php`, `api.php`, `lib.php`; de opdracht moet dan ook het veld
   `spotlight` bevatten). Op 8 december de opmaak van de eigen tekst (weer `index.php`, `api.php`,
   `lib.php`), en dezelfde dag YouTube en de afbeelding over de video (weer die drie; de map `data/afbeeldingen/` maakt het paneel zelf). Controleer met curl of alles op de hosting staat: de opdracht moet de
   velden `playlist`, `skip`, `youtube`, `overlay.af_en_toe`, `overlay.ritme`, `overlay.eigen_tekst`, `overlay.eigen_opmaak`, `overlay.afbeelding` en `seek.naar` bevatten, en
   `https://0111.nl/lab-1/lobby-video/beheer.php` moet doorsturen (302) naar het paneel. Speler
   en paneel van verschillende versies werken samen (hoofdstuk 4); alleen 'af en toe' en springen
   naar een tijd doen dan gewoon aan of niets, en een oude speler toont bij een eigen tekst gewoon
   het programma. De eigen tekst werkt op een laptop pas na `git pull` en een herstart van de speler.
8. **Lichtkranten afmaken.** Het beheer staat er (6 rijen, films toekennen met één klik). Vraag de
   eigenaar wat een lichtkrant technisch is (scherm met browser of echt LED-bord, en welk merk) en
   hoe de tekst erop moet komen; `regels` in `api.php?action=lichtkrant` is de tekst die erop moet.
   Films van morgen staan nu met alleen hun tijd op de lichtkrant; misschien wil hij daar "morgen" bij.
9. **Op de laptops nog te testen** (22 november gebouwd, alleen met nep-mpv getest): doorspelen
   door de map, willekeurige start, scherm kiezen met twee echte schermen, faden bij 'af en toe'
   op een trage laptop, springen naar een tijd. En de eigen tekst (4 december; getekend als
   afbeelding en met een nep-laptop tegen een kopie van het paneel getest, nog niet in mpv), met zijn
   opmaak (8 december; zelfde manier getest, op een Mac). Op Windows nog niet gezien: de letter
   `gewoon` (daar Segoe UI, op de Mac Helvetica Neue: de breedte verschilt iets) en of de dunne Bebas
   Neue daar ook echt dun is (lukt het laden niet, dan blijft hij dik en staat er een waarschuwing in
   `player.log`).
   En de **spotlight** (4 december): getest met nep-mpv, met een opname waarin dezelfde tekencode
   met ffmpeg over de trailer is gelegd, en het paneel met een nep-laptop. Nog niet in echte mpv op
   Windows: springen onder het zwart, tempo 0,5, geluid in- en uitfaden, en of een trage laptop de
   25 beelden per seconde haalt (zonder hardware-decoderen een 1080p-trailer plus de laag).
   En **YouTube** (8 december): getest met nep-mpv en een nep-klok, het paneel met een nep-laptop, en echt:
   `yt-dlp.exe` ophalen met controlegetal en de voorbeeldvideo opzoeken (op een Mac, zonder mpv). **Nog niet
   in echte mpv gezien**, dus op een laptop te testen: of de libmpv daar de ytdl-hook heeft en YouTube
   afspeelt; of Windows Defender `yt-dlp.exe` laat staan; of 1080p van YouTube soepel loopt zonder
   hardware-decoderen; of de lus naadloos is (knop "10 s voor het einde"); en het verse adres na 4,5 uur.
   En de **afbeelding over de video** (8 december): getest met nep-mpv, en het paneel (een kopie, met
   `php -S`) met een nep-laptop die de echte code van de speler gebruikt: uploaden, ophalen met de sleutel,
   plek en grootte, de miniatuur, een PNG en een WebP met doorzichtigheid (nagetekend op een nagemaakt
   filmbeeld). **Nog niet in echte mpv gezien**, dus op een laptop te testen: of de afbeelding goed over de
   film staat en de tekst erboven komt (twee lagen in mpv); of hij op de goede plek staat op een scherm met
   Windows-schaling (125 of 150 %); of hij blijft staan zonder knipperen als de volgende film begint; en of
   het uploaden op de echte hosting werkt (daar is niets naartoe gestuurd: het is productie).
10. **Spotlight met alleen een naam** (gevraagd als vraag, niet als opdracht, 4 december). Nu vult
   iemand de map met de hand. De filmpagina op lab-1.nl heeft alles behalve het trailerbestand en
   perscitaten: titel, poster, cast, regie, feiten, tekst en het YouTube-nummer van de trailer; een
   evenementpagina heeft poster, foto's, tekst, data en soms een trailer. Te bouwen: een script dat
   van een adres een map maakt (`tools/spotlight_maken.py`, nog niet geschreven). Het lastige deel is
   de trailer ophalen (yt-dlp, breekt geregeld) en goede stukken kiezen: zonder opgave neemt het
   draaiboek zelf drie stukken van tien seconden, en dan kan er een tekstkaart of ondertitel in zitten.
11. **Trailers in git** maken de repository 36 MB groter per twee spotlights. Voor meer dan een demo:
   de trailers op de hosting zetten en door de speler laten ophalen.

## 11. Dit bestand bijhouden

Werk dit bestand bij in dezelfde beurt als de wijziging: nieuw gedrag in hoofdstuk 3, een nieuw
veld in hoofdstuk 4, een besluit van de eigenaar in hoofdstuk 8 met de reden erbij, een opgelost
punt weg uit hoofdstuk 10. Schrijf op wat een ander niet uit de code kan halen: wat de eigenaar
wilde, wat is afgewezen en waarom. Zet er geen wachtwoorden of sleutels in.

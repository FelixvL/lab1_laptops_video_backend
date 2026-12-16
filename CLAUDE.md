# LAB-1 Lobby — instructies voor Claude Code

Dit bestand reist mee met de repository, zodat een Claude op een andere computer na een clone
meteen weet wat de bedoeling is, wat er besproken en besloten is, en wat er nog ligt.
Houd het bij: zie "Dit bestand bijhouden" onderaan. Laatst bijgewerkt: 16 december 2026.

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
  **Sinds 13 december heeft lobby-video een tweede programmascherm: verdieping 3.** Let op de adressen, die
  zijn andersom dan je verwacht (zo gevraagd, hoofdstuk 8): **het gewone adres `lobby-video/` is verdieping 3**
  en **`lobby-video/?scherm=lobby` is de lobby**. Het is hetzelfde scherm als de lobby, met een eigen plek en grootte en een
  eigen achtergrond, en het staat **helemaal los van de lobby** (hoofdstuk 8). Plek en grootte stel je in beide
  panelen in, de eigen achtergrond alleen in het nieuwe.
- **Derde tabblad: Lichtkranten** (4 december). Er zijn **6 lichtkranten** (balken; eerst dacht hij 8, op 4 december gecorrigeerd; het aantal is
  één getal: `LICHTKRANT_AANTAL` in `lib.php`), elk één rij van een
  vast aantal tekens (standaard 50, instelbaar 10..200, knoppen 37/48/50/52; 37 is wat er met de puntjesletter op volle grootte in het gifje past), met liniaal en teller,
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
  en voor het smaller maken van de rijen (annuleren laat de breedte zoals hij was), en sinds 12 december ook voor een
  ander lettertype en voor grotere letters (annuleren laat lettertype en grootte zoals ze waren). Bij het openen
  van het tabblad worden gekoppelde rijen alleen opnieuw opgemaakt als er niets ingekort hoeft. "Volgende 6 films → 1–6"
  verdeelt de eerstvolgende zes films (eerst vandaag, dan morgen). Boven de films een zoekbalk die
  bij elke toets filtert, op titel en tijd (niet op zaal: die heten allemaal "Cinema", dan geeft
  één letter alles). Zelf typen kan ook; dat maakt de koppeling met de films los. Alles wordt meteen
  opgeslagen in `data/lichtkranten.json`; een andere breedte, en het openen van het tabblad, maakt de
  gekoppelde films opnieuw passend.
  **De kopieerregel en de kale regel zijn op 13 december weggehaald** (`lichtkrant.php` en
  `lichtkrant_raw.php`, zie hoofdstuk 8); wat hieronder over die twee staat is geschiedenis.
  **`lichtkrant.php`** (4 december, knop "Kopieerregel ↗" in het tabblad): alle 6 lichtkranten als
  **één lange regel** (6 × `tekens`, dus 300 tekens, geen regeleinde) met een knop **Kopiëren**, om in
  Kladblok te plakken. De eis van de eigenaar: de spaties moeten precies meekomen. Daarom kopieert de
  knop de regel zelf (`navigator.clipboard.writeText`, anders een verborgen tekstvak met
  `execCommand('copy')`), niet wat er op het scherm staat. Op het scherm staat de regel per
  lichtkrant afgebroken (`white-space: break-spaces`, vak precies `tekens` breed), zodat je hem kunt
  nalezen. Ook zelf selecteren en kopiëren geeft de echte regel. De pagina haalt elke 3 seconden de
  nieuwste stand op; niet ingelogd stuurt hij door naar het tabblad.
  **`lichtkrant_raw.php`** (11 december): dezelfde regel, maar **kaal en zonder inloggen**. Het antwoord is
  alleen de regel: platte tekst, niets ervoor of erachter, geen regeleinde, geen HTML. De eigenaar: "dit mag
  echt alleen rauw de regel tonen MET niks eromheen en buiten login op, dan vraag een ander programma het
  op". Iedereen die het adres kent kan de regel dus lezen (alleen lezen, veranderen kan alleen in het
  paneel); zo is het gevraagd. Zet er dus niets achter dat wel een login nodig heeft, en bouw er geen opmaak
  omheen.
  **`lichtkrant_gif.php`** (11 december): dezelfde tekst als **één lang GIF-plaatje**. De eigenaar: "we gaan
  het ook met een gifje proberen / de tekst moet in een gifje van 264 bij 11 pixels / dat is 1 lichtkrant Het
  moet 1 lange gif zijn van 6 lichtkranten lang". Dus **1584 bij 11 pixels**: de zes lichtkranten naast
  elkaar, 1 links en 6 rechts, elk 264 breed met de tekst in het midden. Een lichtkrant is dus 264 bij 11
  lampjes. **Zwarte letters op een witte achtergrond**: de eerste versie was wit op zwart (keuze van
  Claude), daarop zei hij dezelfde dag "ik wil witte achtergrond en zwarte letters". Draai dat niet terug.
  De rest zijn keuzes van Claude: (1) twee kleuren, geen grijs; (2) een **eigen puntjesletter** (zie
  hieronder); (3) een teken dat de letter niet kent wordt een **blokje** (nooit stil weglaten); (4) een tekst
  die niet past begint links en valt rechts buiten beeld (daar waarschuwt het paneel niet voor);
  (5) **zonder inloggen**, net als de kale regel, omdat een ander programma het ophaalt.
  **De letters vullen de hele hoogte** (11 december, 's avonds). De eerste letter was 4 pixels breed en 7
  hoog (5 per teken, 52 tekens op een lichtkrant), met 2 rijen erboven voor een accent en 2 eronder voor een
  staart. De eigenaar, met een schermafbeelding van het gifje: "ik wil niet dat de letters nog 1 pixel boven
  en onder over hebben, alle pixels gebruiken", en toen Claude vroeg wat hij bedoelde: "je moet de verhouding
  hetzelfde laten maar groter, [h]ij moet altijd alle 11 de ledjes inzetten, nu zijn de letters er maar 9 of
  zo, terwij[l] de animatie alles pakt, dus de letters moeten altijd optimaal groot, maar dezelfde
  verhouding". Nu is elk teken **6 breed en 11 hoog** (7 pixels per teken) en passen er nog **37 tekens** op
  een lichtkrant. Ga niet terug naar een kleinere letter om meer tekst kwijt te kunnen zonder het hem te
  vragen. (Sinds 12 december kiest hij de grootte zelf met − en +, zie hieronder; de volle grootte blijft de
  stand zolang hij niets kiest.) Keuzes van Claude daarbij: hoofdletters en cijfers zijn 11 hoog, kleine letters 8 hoog en ze staan
  onderaan; de staart van g, j, p, q en y zit binnen die 8 rijen (er is geen rij meer onder de regel); een
  accent neemt de bovenste twee rijen en een hoofdletter met een accent is daarom 8 rijen hoog; tussen twee
  tekens 1 pixel (met 2 zouden er 33 passen). In het paneel staat bij de breedte een knop **37**. Twee films
  op één lichtkrant passen bij 37 bijna nooit zonder inkorten (samen blijven er 16 tekens voor de titels);
  dat is aan de eigenaar gemeld, niet opgelost.
  **Tien lettertypes** (11 december, nacht). De eigenaar: "ik wil uit lettertypes kunnen kiezen neem er 10
  batavia moet erbij zitten". Op vragen van Claude: Batavia is "deze https://www.dafont.com/batavia-2.font";
  kiezen doe je in het tabblad Lichtkranten (zoals de animatie); de andere negen: "de meest voorkomende, ook
  die ene die we op laptops gebruiken en die goed op een lichtkrant zichtbaar zijn". In het tabblad staat nu
  een rij knoppen **Lettertype**: *Puntjesletter (zoals het was)* (de eigen puntjesletter hierboven; die geldt
  zolang niets gekozen is; de knop heette eerst *Lichtkrant*, maar dat las als een kopje, "Lettertype
  Lichtkrant", en de eigenaar meldde: "het lettertype dat we hadden staat er niet als optie meer bij"; in de
  gegevens heet hij nog `lichtkrant`), *Bebas Neue* en *Bebas Neue vet* (de letter van de laptops; alleen hoofdletters), *Arial*,
  *Arial vet*, *Arial smal*, *Verdana*, *Times New Roman*, *Comic Sans* en *Batavia*. Eén klik, meteen
  opgeslagen; het geldt voor het gifje. Elk lettertype is 11 lampjes hoog (een hoofdletter vult altijd de hele
  hoogte), maar de tekens zijn niet meer even breed: hoeveel tekst er past verschilt per lettertype (een
  gewone filmregel van 26 tekens is 134 lampjes in Bebas Neue en 189 in Batavia, van de 264). Daarom staat
  onder de knoppen een **voorbeeld**: de zes lichtkranten met het echte gifje, vergroot, rood op zwart, en
  erachter in rood "past niet in dit lettertype: N lampjes te breed, rechts valt weg" als een regel te breed
  is. Keuzes van Claude, niet apart gevraagd: welke negen; dat voorbeeld; dat het tellen in tekens (de breedte
  37/48/50/52, het venster "Zo goedkeuren") blijft zoals het was en dus niets weet van het lettertype (alleen
  die rode melding; dat is op 12 december veranderd, zie hieronder); en dat de staart van g, j, p, q en y in de 11 rijen wordt gedrukt (er is geen rij onder
  de regel). **Batavia** is van Kong Font en alleen gratis voor privégebruik; dat is de eigenaar gezegd en
  hij koos "Ja, haal hem op" (hij regelt de licentie voor LAB-1). De gratis versie heeft **geen cijfers**: de
  maker heeft de cijfers en `% & , .` vervangen door een waarschuwingsplaatje. Die tekens, de dubbele punt en
  de letters met een accent die Batavia mist komen daarom uit Arial vet. Met het gekochte bestand kunnen de
  echte cijfers erin (hoofdstuk 9).
  **Lettergrootte met − en +, en passen in lampjes** (12 december). De eigenaar: "ik wil met een plus en min de
  letters kleiner en groter maken, je lijkt niet meer naar of de tekst past goed te kijken sinds het pixels
  zijn". In het tabblad staat nu onder de lettertypes een rij **Lettergrootte: − N +**. N is de hoogte van een
  hoofdletter in lampjes: 11 (de hele lichtkrant; zo is het zolang niets gekozen is) tot 7. Eén klik, meteen
  opgeslagen; het geldt voor het gifje. Een kleinere letter staat in het midden van de hoogte. Niet elk
  lettertype heeft elke grootte: alleen de maten die vergroot bekeken leesbaar bleven (puntjesletter 11, 9 en 7;
  Bebas Neue en Batavia 11 tot 8; Bebas Neue vet en Arial smal 11 tot 9; Arial, Arial vet en Verdana 11 tot 7;
  Times New Roman en Comic Sans 11 tot 8). − en + stappen door de maten van het gekozen lettertype; kies je een
  lettertype dat de grootte niet heeft, dan wordt het de grootste die kleiner is (anders de kleinste die er is).
  **Of iets past, rekent het paneel nu uit in lampjes** (264 per lichtkrant), voor het gekozen lettertype op de
  gekozen grootte, met dezelfde som als het gifje. Achter elke balk staat `tekens/breedte · lampjes/264`, rood
  als het te veel is. Een film toekennen, "Volgende 6 films", zelf typen, een ander lettertype, grotere letters
  en een andere breedte kijken allemaal naar de lampjes. Past het niet, dan komt hetzelfde venster als altijd
  (hoe het ingekort wordt, "Zo goedkeuren" of Annuleren), met erbij waarom het niet past. Typen stopt als de
  lichtkrant vol is (net als bij het aantal tekens); van een geplakt stuk blijft staan wat past. "Tekens per
  rij" bestaat nog en telt ook mee: dat is de lengte van de kopieerregel (`lichtkrant_raw.php` geeft precies
  6 × `tekens`). Staat dat getal laag, dan wordt er ingekort terwijl er nog lampjes over zijn; dat is de
  eigenaar gezegd (zet het ruim, bijvoorbeeld 56). **Op 12 december besloot hij dat dit getal weg moet**
  (in lampjes denken, niet in tekens; zie hoofdstuk 8). Dat is nog niet gebouwd: het echte paneel heeft het nog.
  Keuzes van Claude, niet apart gevraagd: (1) **kleiner maken vraagt nooit om goedkeuring**: wat past wordt
  opnieuw opgemaakt (een ingekorte titel komt weer heel terug, of er komt meer van terug), en een rij die al te
  breed was en dat blijft, blijft rood staan met een melding erboven. Eerst vroeg ook − om een inkorting goed
  te keuren, en dan kon je niet van 11 naar 9 zonder bij 10 iets goed te keuren; (2) een rij die te breed is
  (bijvoorbeeld van voor deze wijziging) wordt nooit vanzelf ingekort: boven het voorbeeld staat in rood welke
  lichtkranten niet passen, met de knop **Passend maken…** (toont eerst het venster); (3) bij twee films is de
  ruimte ertussen een derde van de vrije lampjes, niet van de vrije tekens; (4) inkorten gaat teken voor teken
  tot het past, bij twee films steeds de breedste titel; (5) de puntjesletter heeft drie met de hand getekende
  maten: 6 bij 11, 5 bij 9 (nieuw) en 4 bij 7 (de allereerste letter van de lichtkranten, teruggehaald uit de
  geschiedenis van de PHP-map; daarmee is "het lettertype dat we hadden" er ook weer); (6) het gifje zegt in
  een kopregel in welke letter en grootte het getekend is (`X-Lichtkrant-Letter`), zodat het paneel kan melden
  dat `lichtkrant_gif.php` op de hosting achterloopt. Batavia was op 10 en 9 eerst verkleind uit de tabel van 11
  (het lettertypebestand was weg) en daardoor ruw. Op de vraag of Claude het bestand opnieuw mocht ophalen zei
  de eigenaar op 12 december "Ja, haal op": Batavia is toen opnieuw opgehaald bij dafont en echt getekend op 10,
  9 en 8. Grootte 8 kwam er daardoor bij (keuze van Claude: echt getekend is hij daar leesbaar); 7 blijft weg (de
  K krijgt een dichte voet, haakjes lijken accolades, ll loopt aan elkaar).
  **Wat de eigenaar over de lichtkranten vertelde** (11 december, op vragen van Claude): ze hangen **met z'n
  zessen onder elkaar**, 1 bovenaan; tussen twee lichtkranten zit ongeveer **één lichtkrant hoog** aan ruimte
  (dus 11 rijen lampjes, 11 rijen niets, enzovoort: `LK_TUSSEN`). Eerst zei hij 30 centimeter, "2 lichtkrant
  hoogtes niet"; later die dag: "het is toch ongeveer 1 lichtkrant wel en 1 lichtkrant niet, dus ze staan
  dichter bij elkaar dan dat ik eerst zei". Het zijn **rode ledjes, alleen aan of uit** ("absoluut 0 of 1", ze reageren op
  zwarte of witte pixels); een programma op een laptop **speelt de GIF de hele tijd af**, haalt hem **om de 3
  minuten** opnieuw op en stuurt hem via de **COM-poort** in een continue stroom naar de lichtkrant.
  **Het gifje beweegt** (11 december). De eigenaar: "maak een subtiele animatie van het logo door de
  filmaankondigingen heen, op de lichtkranten, stukje ook met de outline. maak er iets moois van en dat het
  dus een animated gif is." Zo is het gebouwd (keuzes van Claude, nog niet op de echte lichtkranten gezien):
  het LAB-1-logo (88 lampjes hoog, 63 breed) glijdt over het hele vlak van de zes lichtkranten, de ruimte
  ertussen meegerekend, zodat het in het echt één logo is dat achter de balken langs gaat. Een rondje duurt
  bijna een minuut: 8 seconden alleen de tekst, dan zakt de **omtrek** van het logo van boven naar beneden
  (op een derde van links), weer 8 seconden alleen tekst, dan stijgt het **gevulde** logo op (op een derde
  van rechts). Het schuift 1 rij per tiende seconde. **De tekst gaat altijd voor en verandert nooit**: het
  logo gaat erachter langs. Achter elk stuk tekst blijft de lichtkrant van boven tot onder donker, met 1
  lampje ruimte links en rechts; het logo zie je ernaast en in de ruimte tussen tijd en titel (één spatie
  tussen twee woorden hoort bij de tekst). Het eerste beeld is alleen de tekst.
  **Drie knoppen in het tabblad Lichtkranten** (11 december): *Geen animatie*, *Animatie 1 · glijdt voorbij*
  (de beweging hierboven) en *Animatie 2 · verschijnt en verdwijnt*. De eigenaar: "ik wil een tweede animatie
  introduceren. dat moet het logo wat meer laten verschijnen en weer weg. soms een deel van het logo dan
  weer heel het logo. soms sneller van links naar rechts soms schuin er overheen. de oude zoals die was kun
  je laten staan, en ik krijg hem als optie erbij." En daarna: "ook moet er een knop zijn, geen animatie."
  Eén klik, meteen opgeslagen; het geldt voor het gifje dat het programma van de lichtkranten ophaalt (om de
  3 minuten, dus het kan even duren; dat staat erbij). Zolang niets gekozen is: animatie 1. *Geen animatie*
  geeft een gewoon stilstaand plaatje van alleen de tekst.
  **Animatie 2** (keuzes van Claude, nog niet op de echte lichtkranten gezien) is vijf keer het logo, steeds
  anders, met 5 seconden alleen tekst ertussen; een rondje duurt ruim een minuut: (1) op zijn plek, links
  van het midden: de omtrek komt van links, het logo loopt van onder naar boven vol, blijft even staan en
  wordt schuin weggeveegd; (2) het hele logo schiet gevuld van links naar rechts voorbij (6 lampjes per
  beeld); (3) een deel: alleen de letters LAB-1, eerst rechts op een lichtkrant, dan links op een andere;
  (4) het hele logo trekt gevuld schuin over de lichtkranten, van linksboven naar rechtsonder; (5) heel het
  logo rechts van het midden: het wordt er schuin op geveegd, loopt van boven naar beneden leeg en de omtrek
  gaat naar rechts weg. Staat het logo stil, dan vallen de letters LAB-1 precies op één lichtkrant. Sinds
  de grote letters kiest het gifje daarvoor de lichtkrant waar achter het logo de minste tekst staat (scène
  1, 2, 3 en 5; is er overal evenveel ruimte: lichtkrant 2, en bij scène 3 lichtkrant 1 en 4).
  **In animatie 2 keren de letters om waar het logo valt** (11 december, nacht). De eigenaar: "in animatie 2
  wil ik dat als de animatie over de letters valt dat de letters dan inverten." Het logo gaat daar dus niet
  meer achter de tekst langs maar eroverheen: je ziet het hele logo, en een letter die eronder valt is donker
  in het licht van het logo (elk lampje van een letter gaat daar uit, de rest van het logo is aan). Buiten het
  logo staat de tekst er gewoon. Animatie 1 is niet veranderd: daar gaat het logo nog achter de tekst langs.
  Waar de letters LAB-1 van het logo zelf over tekst vallen (alle lichtkranten vol), lees je even geen van
  beide; dat is aan de eigenaar gemeld. Draai het omkeren niet terug zonder het hem te vragen.
  Nog onbekend: of het programma op de laptop een bewegende GIF goed afspeelt en de COM-poort 10 beelden
  per seconde bijhoudt, of hij dit mooi vindt (snelheid, grootte, hoe vaak), en of de letter zo goed is.
  **Alles in hoofdletters** (16 december, zijn vraag: "bij de lichtkrant wil ik een vinkje, dat alles met hoofletters
  wordt geschreven"). Een vinkje in het nieuwe paneel (Lichtkranten, Tekst, boven de zes regels); geldt voor alle zes,
  ook voor wat Automatisch erop zet. De tekst zelf blijft bewaard zoals hij getypt is: vinkje uit en alles staat er
  weer als eerst. Hoofdletters zijn breder: past iets niet meer, dan komt het venster "Zo goedkeuren" (Automatisch kort
  zelf in). Keuzes van Claude: de plek van het vinkje; de ß blijft een ß. In Bebas Neue zie je geen verschil (die heeft
  alleen hoofdletters), en een hoofdletter met een accent is wat lager (hierboven uitgelegd).
- **Er zijn sinds 12 december twee panelen naast elkaar.** Het oude, `index.php` (donker, de tabbladen
  hierboven; dat kan alles), en het nieuwe, **`beheer_gui.php`** (licht, grote knoppen, de weergaven Simpel en
  Uitgebreid), dat in aanbouw is: de laptops, de lichtkranten en het programmascherm werken daar (13
  december); wat nog komt is uitgelicht maken, en **Simpel is sinds 16 december weer leeg** (hoofdstuk 8). Alleen in het nieuwe zitten
  **Automatisch** voor de lichtkranten (de films van vanavond komen er vanzelf op) en de eigen achtergrond
  van **verdieping 3** (hoofdstuk 8). Zelfde login, dezelfde `api.php`, dezelfde
  opdrachten naar de laptops. Het oude blijft staan tot het nieuwe alles kan; de eigenaar: "de huidige index.php
  niet aanraken". Stand en besluiten: hoofdstuk 10, punt 12, en `todo.md` in de PHP-map.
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
- **Maak het niet te ingewikkeld.** Iets wat hij en Claude samen in de broncode kunnen zetten (zoals de
  opdrachten voor de simpele weergave) hoeft geen scherm om het in het paneel samen te stellen. Zijn woorden
  (12 december): "je denkt wel wat te moeilijk", "het hoeft niet 1 groot edit samenstel programma te worden. dat
  zullen wij veel vaker aanmaken in claude, hier dus zelf met broncode". Bouw of teken zo'n maakscherm alleen
  als hij erom vraagt. Hetzelfde geldt voor vragen: leg hem geen menu met bedachte mogelijkheden voor. Op
  13 december vroeg Claude in drie vragen met elf keuzes welke opdrachten er in Simpel moesten komen; zijn
  antwoord op alle drie: "bijna niks doen". Stel één gewone vraag, of doe het kleinste dat klopt.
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
- **Evenementen** (16 december, alleen in het nieuwe paneel): Uitgebreid, Laptops, Tekst, "Wat staat er?", naast
  Filmprogramma en Eigen tekst. De laptop toont de evenementen van LAB-1 van vandaag tot en met twee weken verder,
  **één tegelijk en rustig**: links de poster, rechts wanneer (goud), de titel en een of twee zinnen van de website,
  linksonder in beeld. Bij Altijd blijft elk evenement 20 seconden staan, faadt weg, 2 seconden alleen de film, dan
  het volgende. Bij Af en toe staat er elke keer dat de tekst verschijnt een ander evenement. Het paneel laat de lijst
  zien met het evenement van nu gemarkeerd; plek en grootte stel je in onder Plek en grootte. De laptop haalt alles
  zelf op bij lab-1.nl en toont bij een storing wat hij bewaard had; zijn er geen evenementen, dan blijft de film schoon.
  **Als stomme film** (16 december): bij "Hoe ziet het eruit?" kies je *Met poster* of *Stomme film*. Dan is elk evenement
  een tussentitel die het hele scherm vult: zwart, met een sierlijst, de naam en daaronder wanneer (datum en aanvang),
  geen poster en geen tekst, met korrel, krasjes en een beetje flakkeren. Bij Altijd om en om 10 seconden kaart en 10
  seconden film; bij Af en toe gelden de seconden van het paneel. Plek en grootte zijn er dan niet.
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
  **Meer afbeeldingen tegelijk** (13 december, alleen in het nieuwe paneel): hooguit 8 per laptop, elk met een
  eigen plek en grootte. Je kunt er meer in één keer uploaden; een tik op een tegel zet hem op het scherm, nog
  een tik haalt hem eraf. Bij Plek en grootte staat elke afbeelding met zijn eigen naam en zijn eigen vak in de
  miniatuur. Wat er het laatst bij kwam ligt bovenop; de tekst ligt altijd boven alle afbeeldingen. Een laptop
  die nog niet is bijgewerkt (`git pull`) toont alleen de eerste, en het paneel zegt dat.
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

- `evenementen` (in `overlay`, 16 december): `{aan, vorm, s, x, y}`: de evenementen van LAB-1 in plaats van het programma.
  `vorm` = `poster` (standaard) of `stom` (als stomme film: vult het hele scherm, `s`, `x` en `y` tellen dan niet maar
  blijven bewaard; een speler van ervoor laat `vorm` weg in zijn status en toont de posters, het paneel zegt dat).
  `s` = grootte in procent van de standaard (40..200), `x`, `y` = de plek binnen de vrije ruimte zoals bij
  `eigen_opmaak` (standaard -50/50: linksonder). Het paneel stuurt `evenementen` bij `cmd: overlay`; alleen de
  meegestuurde velden veranderen; iets ongeldigs wordt geweigerd. **Er staat één ding**: `aan: true` maakt `eigen_tekst`
  leeg, een eigen tekst zet `evenementen.aan` uit (de server doet dat, dus ook voor `index.php`). De stand (uit, aan, af
  en toe) geldt ook hier. De speler meldt `evenementen` terug (ontbreekt het: een oude speler, het paneel zegt dat) en
  zolang ze aan staan `evenementen_staat`: `{toestand, fout, nu, lijst: [{titel, wanneer}]}` (toestand laden, ok, leeg
  of fout); het vak in de miniatuur heet `rects.evenement`.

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

- `afbeeldingen` (in `overlay`, 13 december): alle afbeeldingen die tegelijk over de film staan, een lijst van
  `{naam, s, x, y}` (zelfde regels als `afbeelding`), **de onderste eerst**, elke naam één keer, hooguit 8
  (`AFBEELDING_TEGELIJK` in `lib.php`, `AFBEELDINGEN_MAX` in `config.py`). **`afbeelding` is altijd de eerste van
  die lijst**, voor een speler en een paneel die er maar één kennen. Staat `afbeeldingen` in de opdracht, dan wint
  dat; ontbreekt het (een paneel van ervoor), dan is `afbeelding` de hele lijst. Het nieuwe paneel stuurt bij
  `cmd: overlay` de hele lijst (`afbeeldingen`) en `afbeelding` ernaast voor een oude `api.php`; een negende, een
  afbeelding zonder naam of een die niet op het paneel staat wordt geweigerd. Stuurt een paneel alleen
  `afbeelding` (`index.php`), dan gaat dat over de eerste van de lijst: naam leeg haalt die eraf, de rest blijft
  (`afbeeldingen_met_eerste()` in `lib.php`; `read_command()` doet hetzelfde als een oude `api.php` alleen
  `afbeelding` schreef). De speler meldt in `status.overlay` ook `afbeeldingen` (zo ziet het paneel dat deze speler
  er meer kent), `afbeeldingen_staat` (per naam `{toestand, fout}`) en in `rects` per afbeelding het vak onder de
  naam van het bestand; `afbeelding`, `afbeelding_staat` en `rects.afbeelding` blijven, voor de eerste.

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
`POST api.php?action=youtube` met `{csrf, weg: <nummer>}` haalt er een uit, en met `{csrf, nieuw: <link of
nummer>}` zet hij er een bij **zonder iets af te spelen** (12 december, voor `beheer_gui.php`; antwoord `{ok,
lijst, nieuw, stond_er_al}`; iets dat geen YouTube-link is wordt geweigerd; een `api.php` van ervoor antwoordt
op `nieuw` met 'Onbekende video', daaraan ziet het nieuwe paneel dat `api.php` achterloopt). `cmd: youtube` zet een nieuwe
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
**Verdieping 3 en een achtergrond per scherm** (13 december, voor `beheer_gui.php`). `GET api.php?action=lobby`
geeft er ook bij: `uitlijning[scherm][element] = {x, y, s, eigen}` (zoals het scherm het nu toont; `eigen` is
false als het scherm dat onderdeel niet zelf heeft en de standaard geldt),
`achtergrond[scherm] = {achtergrond, video, kleur, eigen}` voor de lobby en voor elk scherm met een eigen
achtergrond, en `kan.scherm` (true: lobby-video kent schermen met een eigen achtergrond; een `api.php` van
ervoor geeft `kan` helemaal niet). `POST action=lobby` met `scherm: 'verdieping3'` zet `video` of `kleur`
alleen voor dat scherm (bewaard als `achtergronden.verdieping3` in `lobby-video/config.json`). Zonder
`scherm` (of met `lobby`) is het de achtergrond van de lobby en de iPads, zoals altijd; een scherm zonder
`eigen_achtergrond` in `$SCHERMEN` wordt geweigerd. Het antwoord van `lobby_uitlijnen` heeft in `element` ook
`eigen`. In lobby-video zelf: `$SCHERMEN['verdieping3']` in `config.php` (`url` `index.php`, `begint_als`
`lobby`, `eigen_achtergrond` true; de `url` van de lobby is `index.php?scherm=lobby`), `achtergrondVan($config,
$scherm)` geeft de achtergrond van een scherm, en `maakSchermenLos()` vult bij elk `laadConfig()` aan wat
verdieping 3 nog niet zelf heeft met wat de lobby op dat moment heeft. Omdat dat bij het lezen gebeurt, dus voor
de wijziging, en alles via `laadConfig()` en `bewaarConfig()` gaat, ligt verdieping 3 vast bij de eerste keer dat
iemand iets opslaat, met elk paneel en elke `api.php`. Verder: `index.php` is verdieping 3 tenzij het adres `?scherm=lobby` heeft (of `config.php` verdieping 3 nog
niet kent: dan is alles de lobby). Een iPad blijft `ipad.php?zaal=N`.

**Tabblad Lichtkranten** (sessie plus CSRF): `GET api.php?action=lichtkrant` geeft
`{tekens, rijen[6], films[6], regels[6], animatie, letter, maat, hoofdletters, bijgewerkt}`; `hoofdletters` (true of
false, 16 december) zet alleen `regels` in hoofdletters (`rijen` blijft zoals getypt; het gifje tekent `regels` en hoefde
dus niet te veranderen; `kan_hoofdletters` zegt dat `api.php` en `lib.php` het kennen); `maat` is de lettergrootte in het
gifje: de hoogte van een hoofdletter in lampjes, het getal 7 tot en met 11 (11 ook als er niets gekozen is of er
iets ongeldigs staat); heeft het lettertype die grootte niet, dan neemt het gifje de grootste die kleiner is,
anders de kleinste die er is; `letter` is het lettertype in het
gifje: `lichtkrant` (de eigen puntjesletter; ook als er niets gekozen is of het gekozen lettertype niet meer
bestaat) of een naam uit `lichtkrant_letters.php` (`bebas`, `bebasvet`, `arial`, `arialvet`, `arialsmal`,
`verdana`, `times`, `comic`, `batavia`); `animatie` is de beweging in het gifje:
0 = geen, 1 = het logo glijdt voorbij (ook als er niets gekozen is), 2 = het logo verschijnt en verdwijnt;
`films[i]` is een lijst van 0, 1 of 2 films
`{dag, tijd, titel, zaal}` uit het programma op lichtkrant i (leeg: zelf getypt of leeg; de oude vorm,
één film of null, wordt nog gelezen). `rijen[i]` is de tekst zonder opvulling; bij twee films zet het
paneel daar de ruimte tussen de films al in. `regels[i]` is wat er echt op de lichtkrant moet staan:
`rijen[i]` in het midden, met spaties opgevuld tot precies `tekens` (oneven rest: de extra spatie
rechts). `POST api.php?action=lichtkrant` met `{csrf, tekens?, rijen?, films?, animatie?, letter?, maat?, hoofdletters?}` (een `letter` die het paneel niet kent wordt geweigerd; `maat` moet het getal 7 tot en met 11 zijn, iets anders wordt geweigerd; alleen de
meegestuurde velden veranderen; `animatie` moet het getal 0, 1 of 2 zijn, iets anders wordt geweigerd) bewaart
`data/lichtkranten.json` (meer dan twee films op één lichtkrant wordt geweigerd).
(De twee pagina's hieronder, `lichtkrant.php` en `lichtkrant_raw.php`, zijn op 13 december weggehaald; ze
staan er nog bij voor wie een oude hosting nakijkt.)
`GET lichtkrant.php` (sessie) is een pagina met alle `regels` achter elkaar als één regel en een kopieerknop.
`GET lichtkrant_raw.php` (**zonder inloggen**, voor een ander programma) geeft alleen die regel:
`Content-Type: text/plain; charset=utf-8`, alle `regels` achter elkaar, geen regeleinde, niets eromheen,
`Cache-Control: no-store`, geen sessie en geen cookie. De lengte is 6 × `tekens` in tekens; in bytes kan het
meer zijn (UTF-8: é is 2 bytes, € en … zijn er 3). Bestaat `lichtkranten.json` nog niet of is het
onleesbaar, dan komen er 6 × 50 spaties.
`GET lichtkrant_gif.php` (**zonder inloggen**) geeft dezelfde tekst als plaatje: `Content-Type:
image/gif`, GIF89a van (6 × 264) bij 11 pixels, twee kleuren (0 = wit, de achtergrond; 1 = zwart, de letters
en het logo), `Cache-Control: no-store`, geen sessie en geen cookie. Welke beweging: `animatie` uit
`data/lichtkranten.json` (gekozen in het paneel; ontbreekt het of is het iets anders dan 0, 1 of 2, dan 1;
het bestand leest dat veld zelf, dus het werkt ook met een `lib.php` van ervoor). Animatie 1: 300 tot ruim 400
beelden, een rondje van 58 seconden, ongeveer 0,5 MB; animatie 2: 256 beelden (sinds de letters daar omkeren; daarvoor ongeveer 250), 64 seconden, 0,35 tot
0,5 MB (het aantal beelden hangt af van de tekst: beelden waarin niets verandert, omdat het logo achter de
tekst zit, worden één langer beeld). Elk beeld is het **hele** plaatje (geen stukjes, geen doorzichtigheid), meestal 10 honderdsten van
een seconde, langer waar het beeld stilstaat (alleen tekst: 800 bij animatie 1, 500 bij animatie 2);
herhaalt eindeloos (NETSCAPE2.0). Het eerste beeld is alleen de tekst. Geen animatie (0): één beeld, een
gewoon stilstaand plaatje zonder duur en zonder herhalen, minder dan 1 kB. Het plaatje wordt bewaard als
`data/lichtkrant-gif-<sleutel>.gif` tot de tekst, de animatie, het lettertype, de lettergrootte of een van de twee bestanden verandert (het maken
kost 1 tot 2 seconden). De lettergrootte (`maat`) leest het gifje zelf uit `data/lichtkranten.json`. Het antwoord
heeft ook de kopregel `X-Lichtkrant-Letter: <lettertype> <grootte>` (bijvoorbeeld `batavia 9`): de letter en de
grootte waarin het plaatje echt getekend is. Een `lichtkrant_gif.php` van voor 12 december stuurt die regel niet;
zo ziet het paneel (en wie de hosting nakijkt) dat dat bestand achterloopt. Een leeg paneel geeft witte lichtkranten waar alleen het logo langs komt. Wil een programma
een adres dat op `.gif` eindigt: `lichtkrant_gif.php/lichtkrant.gif` geeft hetzelfde plaatje (op de
hosting geprobeerd, 11 december). Tekens tellen als tekens,
niet als bytes (é en € zijn één); een rij langer dan `tekens` wordt geweigerd, regeleinden en tabs
worden spaties. `GET api.php?action=programma` geeft het filmprogramma `{dagen: [{dag, films}]}`
(cache `data/programma-cache.json`, een minuut; bij een storing de versie van vandaag).

**Lichtkranten, Automatisch** (13 december, voor `beheer_gui.php`): `GET api.php?action=lichtkrant` geeft er ook
bij `kan_auto` (true: deze `api.php` en `lib.php` kennen Automatisch; een versie van ervoor laat het weg),
`auto` (aan of uit; een `lichtkranten.json` zonder dat veld: uit), `vanaf` (`'19:00'`: de films van vanavond
vanaf dit tijdstip, `uu:mm` van 06:00 tot 23:59), `zelf[6]` (true: deze lichtkrant is van de mens, Automatisch
blijft eraf), `auto_dag` (jjjj-mm-dd: voor welke dag de films gekozen zijn), `auto_kort` (de lichtkranten,
geteld vanaf 0, waar een titel vanzelf is ingekort met …) en `auto_fout` (tekst als het programma niet op te
halen was; dan blijft staan wat er stond). `POST` neemt `auto` (true of false), `vanaf` en `zelf` (6 keer true
of false) aan; iets anders wordt geweigerd. Staat `auto` aan, dan bepaalt de server zelf `rijen` en `films` van
elke lichtkrant die niet `zelf` is (wat daarvoor wordt meegestuurd telt niet): `lichtkrant_ververs()` in
`lib.php` zet daar de films van de avond op, van boven naar beneden, één film per lichtkrant, in de opmaak
"19:00     Titel" (5 spaties, past het niet 4, dan 3, dan de titel inkorten met …; passen = de 264 lampjes in
het gekozen lettertype op de gekozen grootte, dezelfde som als het gifje). De avond: wat vandaag om `vanaf` of
later begint, en wat morgen voor 06:00 begint; tussen middernacht en 06:00 blijft de avond ervoor staan; een
film die al op een `zelf`-lichtkrant staat wordt overgeslagen. Dat gebeurt voor elk antwoord van
`action=lichtkrant` en voor elk gifje (`lichtkrant_gif.php`, dat dan ook de kopregel `X-Lichtkrant-Auto: aan`
of `uit` stuurt; een gifje of een `lib.php` van ervoor stuurt die regel niet). Stuurt een paneel geen `zelf`
mee (het oude `index.php`): bij het aanzetten blijft een lichtkrant met getypte tekst van de mens, en daarna
wordt een lichtkrant waar dat paneel een tekst typt of leegmaakt `zelf`. `tekens` (de lengte van de
kopieerregel) gaat vanzelf omhoog als een regel langer is; het nieuwe paneel stuurt het zo ook mee.

## 5. Bestanden

```
player.py                entry point: PATH voor libmpv, logging, QApplication, KioskWindow
cineplayer/
  config.py              settings.json en state.json, parse_overlay, uitlijning, update_settings
  library.py             videomap inlezen, natuurlijk gesorteerd; resolve_video (geen pad-ontsnapping)
  remote.py              post_status + Poller (QThread) naar api.php
  controller.py          libmpv: play, play_list, step, seek, hervatten, set_overlay, tempo en geluidssterkte
  programma.py           feed lab-1.nl/list2 lezen; lijst, titel en highlight zoals index.php van de site
  evenementen.py         evenementen zonder Qt: list3, de voorpagina en de pagina's van lab-1.nl lezen, bewaren, kiezen wat er komt
  overlay.py             tekstlaag tekenen als QImage: Bebas Neue, maten uit de CSS van de site
  stomme_film.py         evenement tekenen als tussentitel van een stomme film (acht versies die elkaar afwisselen)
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
  afbeelding_laag.py     afbeeldingen over de film: ophalen in een eigen draad, inlezen, samen als één laag in mpv (onder de tekst)
  main_window.py         KioskWindow: alles aan elkaar; opdrachten toepassen; status
  settings_window.py     het kleine instellingenvenster na het kruisje
fonts/                   Bebas Neue en Unibody 8 Pro (van de lobby-website), Della Respira (stomme film; vrije licentie, SIL OFL)
beeld/lab1-logo.png      het LAB-1-logo, wit op doorzichtig (van de site, vergroot en strak gemaakt)
spotlight/<naam>/        één spotlight: film.json, poster, trailer.mp4 en eventueel foto's. In git: behemoth, vroegpieken
tools/dev_server.py      bootst api.php na op poort 8765, zonder login, meerdere spelers
tools/lichtkrant_letters_maken.php   maakt lichtkrant_letters.php voor het paneel: lettertypes omgezet naar lampjes (hoofdstuk 9)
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
voor YouTube), `evenementen-cache.json` en de map `evenementen/` (evenementen van lab-1.nl met hun posters), en de map `afbeeldingen/` (de afbeeldingen die de speler bij het paneel ophaalt; de nieuwste 20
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
  de afbeelding laten meefaden met 'af en toe', doorzichtiger maken, en een knop voor alle laptops tegelijk.
- **Meer afbeeldingen tegelijk** (13 december). De eigenaar: "ik wil wel meerdere afbeeldingen kunnen
  toevoegen." Claude vatte dat op als: meer tegelijk over de video op een laptop (en ook meer in één keer
  uploaden); niet nagevraagd. Keuzes van Claude, nog niet door hem beoordeeld: hooguit 8 tegelijk; een tik op een
  tegel is erbij of eraf (eerder verving een tik de vorige); de eerste komt in het midden (of waar de vorige
  stond) op 40 %, elke volgende op 25 % in een hoek of aan een rand die nog vrij is, zodat je ze allemaal ziet;
  de laatste ligt bovenop (volgorde veranderen: eraf en er weer op); alleen in het nieuwe paneel, het oude
  (`index.php`, niet aanraken) laat de eerste zien en bedient alleen die.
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
- **Lichtkranten: in lampjes denken, niet in tekens** (12 december). Bij het ontwerp van het nieuwe paneel stond
  nog "Lengte van de kopieerregel" (het oude 'Tekens per rij'). De eigenaar: "dat is een hele oude 'aanname' van
  mij, we moeten dus in pixels gaan denken en niet meer in karakters, het is dus ook niet instelbaar, we weten nu
  echt het aantal pixels en communiceren dit dus altijd met de GIF want dat werkt nu perfect." Dus: een
  lichtkrant is 264 bij 11 lampjes, het gifje 1584 bij 11, dat is een gegeven en geen instelling; of iets past
  telt alleen in lampjes; de lichtkranten krijgen hun beeld altijd via `lichtkrant_gif.php`. Stel een aantal
  tekens per rij niet meer voor. **Nog niet gebouwd**: het echte paneel (`index.php`, `api.php`, `lib.php`) heeft
  'Tekens per rij' nog; wat er moet veranderen staat per bestand in `todo.md` in de PHP-map. Het ontwerp
  (`beheer_gui.php`) is wel aangepast. Niet door hem beslist, eerst vragen: of de kopieerregel (`lichtkrant.php`)
  en de kale regel (`lichtkrant_raw.php`) weg mogen (dat zijn de enige plekken die een aantal tekens nodig
  hebben; de kale regel was voor een ander programma), en of de ruimte tussen tijd en titel (nu 5 spaties) ook
  in lampjes moet. Goed om te weten: het gifje gebruikt het getal nu al niet (het leest `regels`, haalt de
  spaties eraf en zet de tekst in lampjes in het midden).
- **Lichtkranten automatisch** (13 december; de vraag van 12 december staat in hoofdstuk 10, punt 12). Voor de
  bouw stelde Claude vier vragen; zijn antwoorden: (1) vanaf welk tijdstip tellen de films mee:
  **"Instelbaar in het paneel"** (Claude raadde een vast 19:00 in de broncode aan; hij wil het zelf kunnen
  kiezen); (2) overdag: **de films van vanavond staan er de hele dag**, om 06:00 komen de films van de nieuwe
  dag; (3) een film die begonnen is: **"Blijft de hele avond staan"** (Claude raadde aan hem eraf te laten
  vallen en de rest op te schuiven, zoals het lobbyscherm; dat wil hij niet); (4) past een titel niet:
  **vanzelf inkorten met …**, en het paneel laat zien welke lichtkranten ingekort zijn. Dat laatste is een
  bewuste uitzondering op "nooit stil inkorten": er is 's nachts niemand om het goed te keuren. Bij alles wat
  een mens zelf doet (film toekennen, aanvullen, lettertype, grootte) blijft het venster "Zo goedkeuren". Stel
  meeschuiven met de klok of een vast tijdstip niet opnieuw voor. Keuzes van Claude, nog niet door hem
  beoordeeld: Automatisch vult de vrije lichtkranten van boven naar beneden (in het ontwerp kreeg lichtkrant 1
  altijd de eerste film; dan verdween die als je lichtkrant 1 zelf gebruikte); een film die je zelf op een
  lichtkrant houdt komt er niet nog eens naast; aanzetten vraagt niets en laat getypte tekst van jou; films
  na middernacht (tot 06:00) horen bij de avond ervoor; bij meer dan zes films de eerste zes; het tijdstip
  gaat per half uur. Het gebeurt **op de server** (`lichtkrant_ververs()` in `lib.php`), omdat het paneel
  's nachts niet open staat. In het nieuwe paneel bestaat 'Tekens per rij' niet meer; het oude paneel en de
  kopieerregel hebben het nog (hoofdstuk 4: het getal gaat vanzelf omhoog).
- **De kopieerregel en de kale regel zijn weg** (13 december). Op de vraag of `lichtkrant.php` en
  `lichtkrant_raw.php` weg mochten antwoordde de eigenaar "ja" (de lichtkranten krijgen hun beeld via het
  gifje). Beide bestanden zijn uit de PHP-map gehaald; ze staan nog in de geschiedenis van git. **Op de
  hosting haalt hij ze zelf weg**: tot dan is de kale regel daar nog zonder inloggen te lezen. Controle:
  `curl -s -o /dev/null -w '%{http_code}' https://0111.nl/lab-1/laptops/lichtkrant_raw.php` moet 404 geven.
  De knop "Kopieerregel ↗" in het oude paneel (`index.php`, niet aanraken) wijst sindsdien naar een pagina
  die er niet meer is; dat is hem gezegd. Het getal `tekens` is gebleven in `api.php` en `lib.php`, omdat het
  oude paneel het nog gebruikt. Bouw de twee pagina's niet opnieuw zonder dat hij erom vraagt. Nog open: of
  de ruimte tussen tijd en titel (5 spaties) in lampjes moet.
- **Verdieping 3 is gebouwd, in lobby-video zelf** (13 december; zijn vraag en zijn keuzes van 12 december
  staan in hoofdstuk 10, punt 12: een eigen plek en grootte, "Ook achtergrond", "Ja, tegel erbij"). Keuzes van
  Claude, nog niet door hem beoordeeld: (1) het adres was eerst `verdieping3.php`; **de eigenaar draaide de
  adressen dezelfde dag om**: "dus de link https://0111.nl/lab-1/lobby-video/ moet naar de instelling van
  scherm 3, doe maar https://0111.nl/lab-1/lobby-video/?scherm=lobby naar degene van de lobby / kun je dit
  (beetje contra-intuitieve) even instellen, scherm 3 is namelijk nu al live." Het gewone adres is dus
  verdieping 3 (dat scherm draaide daar al) en het scherm in de lobby moet `?scherm=lobby` openen. Draai dat
  niet "logisch" terug. `verdieping3.php` is weer weg (het heeft nooit op de hosting gestaan). De instellingen
  die op dat moment live onder `lobby` stonden, waren door hem afgesteld voor het scherm op verdieping 3;
  (2) het scherm is **liggend** (door hem bevestigd op 13 december: "liggend"), met de maat van
  de lobby, 1920 bij 1080 (die maat is aangenomen);
  (3) **verdieping 3 staat los van de lobby**. Claude had het eerst zo gebouwd dat verdieping 3 de lobby volgde
  tot je daar iets veranderde (met knoppen "Weer zoals de lobby" en "Zoals de lobby"). Omdat verdieping 3 al
  live was, zou het verzetten van de lobby dat scherm meenemen; op de vraag of het moest blijven staan zei de
  eigenaar: **"Ja, maak hem los"**. Het volgen en die knoppen zijn weg; stel ze niet opnieuw voor. Verdieping 3
  begint met wat de lobby had toen er voor het eerst iets werd opgeslagen (dat waren de instellingen die hij
  voor verdieping 3 had gemaakt) en houdt dat; (4) de achtergrond is daar gewoon Video of Effen kleur; (5) welke
  films opvallen, het effect en de afgelopen films blijven voor alle schermen samen; (6) **geen "Terug naar
  standaard"** voor de lobby en de iPads: de standaard is daar de kale opmaak van voor zijn afstellen, één tik
  zou dat wissen (het oude paneel had die knop ook niet). Stel die knop niet voor zonder een manier om terug
  te kunnen. De lobby en de iPads merken niets: hun pagina is gelijk gebleven op een paar regels script na.
- **Effect Kerst op het lobbyscherm, verdieping 3 en de iPads** (16 december). De eigenaar: "kun je voor de lobbyscherm
  en ipads maken dat hij een kerst effect heeft". Het is een effect naast Halloween en de andere, dus het staat vanzelf
  in beide panelen (Weergave, Effect) en geldt voor alle schermen samen. Keuzes van Claude, nog niet door hem
  beoordeeld: vallende sneeuw, een slinger met lampjes langs de bovenrand, vijf besneeuwde bomen onderin, een
  donkerblauwe waas over de achtergrond, een gouden streep onder de titel, en een halve minuut na het laden de
  arrenslee (en daarna om de twee tot vier minuten; de pagina herlaadt zelf elke vijf minuten). Alles staat **achter** de
  tekst. Geen geluid, en het gaat niet vanzelf aan of uit met de datum. Alleen in lobby-video (`config.php` en
  `index.php`), niet op de laptops.
- **Tweede kerstvariant, Kerst met grapjes** (16 december). De eigenaar: "bij een tweede variant voor de kerst, mogen de
  lampjes helemeaal rondom, wel sneeuw, en daar mag je af en toe iets grappigs doen, een kerstman die om de hoek kijkt,
  een sneeuwpop die iets grappigs doet en iets met een arreslee, het mag komisch zijn, met enige regelmaat, niet te vaak",
  "bij de tweede hoeft niet dat blauwe te hebben" (dus geen waas) en "de kerstman en sneeuwpop mogen best voor de letters
  komen". Een apart effect (`kerst2`) naast Kerst, dat bleef zoals het was. Keuzes van Claude: zeven grapjes op vaste
  volgorde (kerstman om de hoek, sneeuwpop niest, slee met een vergeten rendier, kerstman ondersteboven, sneeuwballen,
  rendier in de slee en de kerstman trekt, kerstman om de andere hoek), het eerste na 12 seconden en daarna ongeveer één
  per minuut, nooit twee tegelijk; de sneeuw en de lampjes blijven achter de letters.
- **Stomme film** (16 december). De eigenaar: "maak voor de evenementen op de laptops, een variant die dat lettertype en de
  verschijningsvorm heeft van de stomme film. alleen het evenement en de datum, niet de poster." Het lettertype Della
  Respira is na zijn "Ja, haal op" opgehaald bij Google Fonts. Keuzes van Claude, nog niet door hem beoordeeld: een
  schermvullende zwarte kaart (dat mag hier: het is een tussentitel, geen donkere laag over de film), de aanvangstijd bij
  de datum, om en om 10 seconden kaart en film bij Altijd, ook als er maar één evenement is. Bekeken en afgevallen:
  Federant (de V lijkt op een U) en Goudy Bookletter (de 1 lijkt op een I).
- **"Voorpremiere:" gaat altijd weg** (16 december). De eigenaar, bij "Voorpremiere: You can see everything": "mag
  voorpremiere altijd weg, dan alleen de filmtekst". Claude vatte dat op als: overal waar het filmprogramma komt. Het
  gebeurt bij het inlezen van `list2`, op drie plekken met dezelfde regel: `kale_titel()` in `lib.php` (lichtkranten en
  panelen), `kaleTitel()` in `lobby-video/index.php` (lobby, verdieping 3, iPads) en `_RE_VOORPREMIERE` in
  `programma.py` (laptops). Alleen vooraan en met `:` of een streepje erachter. Op een lichtkrant die 'zelf' is blijft de
  oude tekst staan tot de film er opnieuw op gezet wordt. Naar de hosting: `lib.php` in `/lab-1/laptops/` en `index.php` in
  `/lab-1/lobby-video/`; op de laptops `git pull`.
- **Simpel is leeg** (16 december). De eigenaar: "ik wil simpel nog even leeg, daar gaan we in de toekomst nog heel
  stapsgewijs dingen aan toevoegen." De opdrachten, de tegels en de vakken van Simpel zijn helemaal uit
  `beheer_gui.php` gehaald (niet verborgen); alleen de schakelaar en een leeg `<div id="simpel">` staan er nog. Alles wat
  hoofdstuk 10, punt 12 en `todo.md` over de inhoud van Simpel zeggen is dus geschiedenis. **Zet er niets in en stel er
  niets voor; hij zegt per stap wat erbij komt.** Keuze van Claude: zolang Simpel leeg is opent het paneel in
  Uitgebreid. De versie met de oude Simpel staat op de ontwikkel-Mac in
  `__LAB1/beheer_gui_kopie_16dec_met_simpel.php` (om een stuk uit terug te halen; hoeft niet naar de hosting).
- **Evenementen op de laptops** (16 december). De eigenaar: "die lijst 3 toont alle evenementen, ik wil een rustige
  weergave waarin hij de evenementen van de aankomende twee weken weergeeft. zoek ook op lab1.nl de bijbehorende pagina
  erbij en neem wat informatie van de website mee. hij moet rustig spelen en afwisselen niet te druk. hij komt dus als
  optie onder Wat staat er, bij uitgebreid en onder Tekst bij de laptops." Keuzes van Claude, nog niet door hem
  beoordeeld: één evenement tegelijk op een vaste plek linksonder (niets verspringt); 20 seconden per evenement; met
  poster, datum in woorden ("Morgen en donderdag 24 december, 19:00"), de aanvangstijd en hooguit twee zinnen; wat er
  elke dag is (Together in the Heart of Eindhoven) staat achteraan; een evenement dat vandaag al is afgelopen valt weg;
  alleen op de laptops (niet op het lobbyscherm en niet in Simpel); geen donkere laag, wel extra schaduw.
- **Knop naar het nieuwe paneel in `index.php`** (16 december, zijn vraag: "op deze index wil ik een link naar de
  nieuwe layout. knopje helemaal bovenaan"). Een gouden knop "Naar het nieuwe paneel →", het eerste op de pagina, ook op
  het inlogscherm. Hij opent de weergave Uitgebreid (`beheer_gui.php#uitgebreid`; "hij moet naar de modus uitgebreid
  springen"). Dit is de enige wijziging aan `index.php` sinds "de huidige index.php niet aanraken"; dat besluit
  geldt verder nog: alleen aanpassen als hij erom vraagt.
- **`list3` en `list4`: nog niets mee doen** (16 december). De eigenaar kreeg twee nieuwe lijsten van de website en
  vroeg wat het was; na de uitleg: "we gaan nog niks vervangen". Alles blijft dus op `lab-1.nl/list2` (speler,
  `lib.php`, lobby-video). Wat het zijn (nagekeken op 16 december): **`list4`** = `list2` plus de evenementen van die
  dag, met tijd maar zonder zaal ("19:45 Dutch Conversation Club Eindhoven"), en regels zonder tijd die er bijna elke
  dag staan ("TOGETHER IN THE HEART OF EINDHOVEN", "The World of Ingmar Bergman"). **`list3`** = alleen evenementen,
  met per evenement alle data (tot eind 2027), zonder tijden en zalen. Alleen het adres omzetten naar `list4` kan
  niet: `lees_feed` en `lees_programma_feed` zien elke regel zonder zaal als een nieuwe dag, en dan vallen de films na
  het eerste evenement van vandaag weg. In `list4` ontbrak ook de tijd van een film om 00:00 (The Devils, 20
  december; `list2` en de website hebben hem wel). Voorstel van Claude, niet goedgekeurd: films uit `list2` houden en
  alleen evenementen met een tijd uit `list4` erbij halen.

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
- **PHP: de sluittag (vraagteken en groter-dan-teken) in een `//`-commentaar beëindigt PHP.** Alles erna
  gaat dan als tekst naar buiten, en `php -l` vindt het goed. Zo stuurde `lichtkrant_raw.php` bij de eerste
  proef zijn eigen broncode mee. In een `/* … */`-commentaar mag het wel. Die pagina gooit ook weg wat
  `lib.php` of `config.php` per ongeluk afdrukt (een lege regel na de sluittag): `ob_start()` ervoor,
  en vlak voor de regel alleen die eigen buffer legen (niet alle buffers: die van de compressie van de
  server laat zich niet weggooien, en dan blijft een lus die dat probeert hangen). Test zo'n kale pagina altijd op de bytes (`xxd`), niet op het oog.
- **De GIF van de lichtkranten wordt met de hand geschreven** (`lk_gif_film` en `lk_lzw` in `lichtkrant_gif.php`),
  zonder de GD-uitbreiding van PHP: of GD op de hosting staat is niet bekend, en de eigenaar wil alleen een
  bestand uploaden. Verander je de schrijver, lees het plaatje dan terug met een ander programma en vergelijk
  de pixels (`imagecreatefromgif` van GD op de ontwikkel-Mac, of `sips -s format bmp`): ook met een groot
  beeld vol ruis (1584 bij 300), want pas dan raakt het codeboek van 4096 codes vol en begint het opnieuw.
  Een fout daarin zie je niet aan een plaatje met weinig tekst.
- **De beweging in het gifje van de lichtkranten** (`lk_film` in `lichtkrant_gif.php`). Het logo staat als
  tabel in het bestand (`LK_LOGO`, gemaakt van `beeld/lab1-logo.png`: bijsnijden, verkleinen naar 88 hoog,
  drempel op de helft). Uitgeprobeerd en afgevallen, stel het niet opnieuw voor zonder reden: het logo
  **gestippeld** (lijkt op ruis rond de cijfers) en een **klein logo** dat in
  één lichtkrant past (de letters LAB-1 worden dan even dun als de filmtitels). Het logo **omgekeerd door de
  tekst heen** viel bij de eerste, kleine letter ook af (letters half aan, half uit), maar de eigenaar vroeg er
  later zelf om voor animatie 2: daar is het nu zo (`$om` in `lk_beeld`: het lampje wordt het omgekeerde van de
  tekst, dus twee keer hetzelfde lampje raken keert niet twee keer om). Wat werkt in animatie 1: groot en gevuld,
  achter de tekst, met een donker vlak achter elk stuk tekst (`lk_halo`: de hele hoogte, 1 lampje ruimte
  links en rechts; tekst met hooguit één spatie ertussen is één vlak). Bij de eerste, kleine letter was dat 1
  lampje donker rond elke letter; met letters over de hele hoogte liep het logo dan de letters in (de
  binnenkant van een 0 of een O) en las je de tijden niet meer. Zet dat randje dus niet terug. Elk beeld is het hele plaatje, omdat niet
  bekend is hoe goed het programma op de laptop GIF's leest; dat maakt het bestand groot (een halve MB), vandaar
  de bewaarde kopie in `data/`. **Nakijken**: laat een browser elk beeld lezen met `ImageDecoder` (type
  `image/gif`, `decode({frameIndex})`, op een canvas tekenen) en vergelijk met de beelden uit `lk_film`; zo
  zijn van elke animatie alle beelden en hun duur gecontroleerd. GD en `sips` lezen alleen het eerste beeld.
  **Bekijken zoals het hangt**: teken de zes stroken onder elkaar met 11 rijen ruimte ertussen en vergroot
  elk lampje; op ware grootte (1584 bij 11, naast elkaar) zie je niet wat de bezoeker ziet. Voor een
  beweging maak je een blad met om de paar beelden één plaatje: zo zie je elke scène in één keer.
  **Animatie 2** gebruikt `lk_beeld` met een 'veeg': van de omtrek en van de vulling apart zeg je welk stuk
  te zien is, als `[a, b, van, tot]` (de lampjes waarvoor `van <= a × kolom + b × rij < tot`): `[1, 0, ..]`
  veegt van links naar rechts, `[0, 1, ..]` van boven naar beneden, `[2, 1, ..]` schuin. De letters LAB-1
  zijn rij 7 tot en met 17 van het logo, precies één lichtkrant hoog: staat het logo stil, zet het dan zo dat
  die rijen op een lichtkrant vallen (`$hoogte`), anders zie je halve letters. Voor animatie 2 uitgeprobeerd
  en afgevallen: een **schuine baan licht** over het stilstaande logo (je ziet losse brokken, geen logo), het
  logo dat **van onderen een stuk omhoog komt** (de onderste lichtkranten staan meestal vol tekst), en de
  **omtrek die schuin voorbij vliegt**, ook met gevulde letters erbij (de dunne lijnen van het schild lijken
  naast een titel op een streepje of een schuine streep die bij de tekst hoort).
- **Het proefpaneel met `php -S` onthoudt PHP-bestanden twee seconden** (opcache). Wissel je voor een proef
  een bestand om (een oude `api.php` naast een nieuwe `index.php`) en vraag je meteen iets op, dan draait nog
  de vorige versie en klopt de proef niet. Start de proefserver met `php -d opcache.enable=0 -S …`.
- **De puntjesletter** staat als tabel in `lichtkrant_gif.php` (`LK_LETTER`): per teken 11 rijen van boven
  naar beneden, elke rij twee hex-cijfers voor 6 pixels (20 = links, 01 = rechts, 3F = alle zes). Een kleine
  letter gebruikt de onderste 8 rijen. Letters met een accent worden samengesteld (`LK_ACCENT`: twee rijen
  erboven of eronder); de letter wordt daarvoor lager gemaakt (`lk_krimp` haalt steeds een rij weg uit het
  langste rechte stuk), en de i krijgt dan de i zonder punt. De kleine m en w hebben drie poten op 5 pixels.
  38 tekens passen net niet (38 × 7 − 1 = 265 pixels). Bekijk een wijziging altijd vergroot (elke pixel een
  blokje), niet op ware grootte, ook de letters met een accent en een stuk tekst met het logo erachter.
  Dit is de volle grootte. De twee kleinere maten (5 bij 9 en 4 bij 7) staan in `lichtkrant_letters.php` onder
  `lichtkrant` en komen uit het maakscript: `PUNTJES_9` (met de hand getekend op 12 december: per teken 10
  rijen, 9 voor de letter en 1 eronder voor een staart) en `KLEIN_LETTER` (de letter van voor de grote
  letters, uit `git show` van de PHP-map). De 5 bij 9 automatisch afleiden van de 6 bij 11 (een kolom en twee
  rijen weghalen) gaf kapotte tekens (K, 2, 7, f, k, m, w): niet opnieuw proberen.
- **De andere lettertypes van de lichtkranten** staan als lampjes in `lichtkrant_letters.php` (in de PHP-map,
  354 kB; per lettertype `naam`, en voor de volle grootte `ruimte` = lampjes tussen twee tekens, `samen` = zoveel
  lege kolommen is nog één spatie, en `tekens`: per teken de breedte en 11 rijen hex; onder `maten` hetzelfde per
  kleinere grootte, bijvoorbeeld `maten[9]`. Onder `lichtkrant` staan alleen `maten`: de kleinere maten van de
  puntjesletter. De volle grootte staat bovenaan en niet onder `maten`, zodat een gifje of paneel van voor de
  lettergrootte het bestand nog leest). Op de hosting staat geen lettertypebestand en wordt
  niets getekend met GD: het gifje leest alleen die tabel. Het bestand wordt **gemaakt** met
  `php tools/lichtkrant_letters_maken.php <PHP-map>/lichtkrant_letters.php [batavia=<bestand.ttf>]` op de
  ontwikkel-Mac (PHP met GD en FreeType; Arial, Verdana, Times en Comic Sans komen uit
  `/System/Library/Fonts/Supplemental/`, Bebas Neue uit `fonts/`). Het tekent elk teken zonder grijstinten op
  de grootte waarbij de H precies zo hoog is als de maat (11, 10, 9, 8 of 7 rijen), en drukt wat uitsteekt
  (accent op een hoofdletter, staart) in de 11 rijen. Het script heeft `lichtkrant_gif.php` nodig in dezelfde
  map als het uitvoerbestand (voor de puntjesletter; met `LK_ALLEEN_FUNCTIES` geeft dat bestand alleen zijn
  functies) en doet er een seconde of vijf over.
  **Kleinere maten** (12 december): welke maten een lettertype krijgt staat in het script (`MATEN`, of `maten`
  per lettertype). GD tekent 'zonder grijstinten' door het grijze beeld op de helft af te kappen; bij kleine
  letters vallen dan punten en dunne schuine lijnen weg (21:15 werd 21.15). Het script herstelt dat: een lampje
  dat voor een flink deel bedekt is maar los van de rest uit bleef, gaat aan (`herstel`, alleen onder de 11), en
  een lege rij midden in een teken dat uit één stuk hoort te zijn krijgt zijn meest bedekte lampje (`dicht`, ook
  op 11: daardoor zijn op 11 alleen `, / 2 \` van Times en `>` van Comic Sans veranderd, de rest is gelijk
  gebleven). Maten die ook daarna slecht lezen zijn weggelaten: Bebas Neue 7, Bebas Neue vet 8 en 7 (de M wordt
  een blok), Arial smal 8 en 7, Times en Comic Sans 7, Batavia 7. Stel ze niet opnieuw voor zonder reden.
  Ook geprobeerd en afgevallen: de oude FreeType-stand (`interpreter-version=35`); dat hielp niet. Staat het
  bestand van een lettertype er niet (Batavia), dan maakt het script de kleinere maten uit de tabel van 11 door
  rijen en kolommen weg te halen (`verklein`; in het uitvoerbestand gemerkt met `verkleind`). De cijfers en de
  andere tekens die Batavia van Arial vet leent komen dan uit de echt getekende Arial vet van die grootte
  (verkleind las 21:15 als 24:45). Met het Batavia-bestand erbij worden de kleine maten echt getekend; dat is
  scherper, en zo staat het er sinds 12 december (in het bestand staat nergens meer `verkleind`; grootte 11 van
  Batavia bleef daarbij teken voor teken gelijk). Een teken dat het lettertype niet kent wordt op een kleinere maat een kleiner blokje (`lk_blokje`:
  6, 5, 5, 4 en 4 breed bij 11 tot en met 7); het paneel rekent met dezelfde breedte. Een lettertype waarvan het bestand er niet is, houdt de tabel die al in het uitvoerbestand
  stond: zo blijft Batavia staan als je zonder dat bestand opnieuw draait. **Batavia zit niet in git** (het
  ttf-bestand staat alleen in de tijdelijke map van de sessie, en die wordt gewist als de app opnieuw start: dat
  is twee keer gebeurd. Opnieuw ophalen: dafont.com/batavia-2.font, `batavia_2.zip` van 36 kB met alleen het
  ttf-bestand erin, na toestemming van de eigenaar; hij gaf die op 11 en op 12 december, elke keer voor één keer).
  Zonder dat bestand opnieuw draaien kan gewoon: de getekende tabellen van Batavia blijven dan staan. Koopt hij de licentie, draai het script dan met het gekochte bestand en haal
  bij `batavia` de opties `proef`, `vul` en `ook` weg: dan komen de echte cijfers erin. Bekeken en afgevallen,
  stel ze niet opnieuw voor zonder reden: **Courier New** (11 lampjes per teken, er passen er 24), **Impact**
  (de openingen lopen dicht: een H wordt een blok), **Georgia** (de cijfers dansen op en neer), **Bebas Neue
  Book** (lijnen dunner dan één lampje vallen weg). Tahoma, Trebuchet en de vette Verdana en Times zijn wel
  bruikbaar, als hij er een wil ruilen. De **g met twee buiken** (Times, Batavia) lijkt platgedrukt op een s;
  daarom mag alleen die letter daar 2 rijen boven de kleine letters uitkomen (`staarten` in het script). In
  Batavia komen de letters met een staart 1 rij hoger (`staart`); bij 2 lijkt de p op een hoofdletter P.
  Het paneel rekent de breedte van een regel zelf uit (`lkBreedte` en `lkTabel` in `index.php`; PHP zet per
  lettertype en per grootte de breedtes in de pagina, `LK_LETTERS`, één teken per breedte: 0-9 en dan a = 10);
  dat moet dezelfde som en dezelfde keuze van de grootte blijven als `lk_schrijf` en `lk_letter` in het gifje
  (nagekeken met node op 12 december: elf lettertypes, vijf maten, veertien lastige teksten, 770 keer gelijk).
  Het opmaken en inkorten (`rijOpmaak`) rekent daarmee. `lkHerschik` is de ene plek die bij een andere breedte,
  een ander lettertype of een andere grootte beslist wat opnieuw opgemaakt wordt, wat blijft staan en wat eerst
  goedgekeurd moet worden; verander dat daar en niet per knop. `lib.php`: `lichtkrant_letterdata()` geeft
  alleen de lettertypes om uit te kiezen op volle grootte (dat leest ook een `index.php` van ervoor; stop daar
  geen regel zonder `tekens` in, dan drukt die oude pagina een PHP-waarschuwing midden in zijn script),
  `lichtkrant_lettertabellen()` geeft alles, ook de kleine maten van de puntjesletter. Het voorbeeld in het paneel is het gifje zelf: zes vakjes
  met hetzelfde plaatje als achtergrond, elk een ander stuk, met `filter: invert(1)` en
  `mix-blend-mode: multiply` op een rood vak (zwart = lamp aan wordt rood, wit wordt zwart).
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
- **Meer afbeeldingen, één laag in mpv**: `Afbeeldinglaag` voegt ze samen tot één beeld (het kleinste vak waar ze
  in passen, de ruimte ertussen doorzichtig) en geeft dat aan `set_afbeelding`. Zo is er aan mpv, aan de nummers
  van de lagen en aan de volgorde met de tekst niets veranderd. Eén afbeelding gaat er nog precies zo in als eerst.
  Ophalen gaat één voor één; een die mislukt wacht op de wekker en houdt de rest niet tegen.
- **Evenementen komen uit drie bronnen van lab-1.nl** (`evenementen.py`). `list3` heeft alle data maar **laat vandaag
  weg** en heeft geen tijden; de voorpagina koppelt elke naam aan zijn pagina en poster (`div.slideitem`, `data-index` =
  de eerstvolgende datum, vandaag wél); de pagina heeft de tijden in `<label>Aanvang show:</label>`. Namen worden
  vergeleken via `sleutel()` (’ of ', – of -). De samenvatting van de site klopt niet altijd (bij Boardgames on Thursdays
  staat "kom op zondag"): daarom komt de tekst uit de pagina zelf, en valt een zin over een andere dag weg. Verandert de
  site van opmaak, dan blijven naam en data over en valt de rest weg; proef het met de echte pagina's, niet alleen met de
  tests. Het wisselen gebeurt altijd als er niets in beeld is (begin van een cyclus van `ritme.py`).
- **Effecten in lobby-video en rekenkracht.** Een effect is een regel in `$EFFECTEN` (`config.php`) plus CSS, een stuk
  HTML en een scriptblok in `index.php`; aan de panelen hoeft niets. Het draait op oude computers en iPads: laat veel
  kleine dingen niet elk apart bewegen. Bij Kerst staan de tachtig lampjes in lagen die als geheel feller en zachter
  worden, en valt de sneeuw op een canvas van hooguit 960 breed met 30 beelden per seconde. Zo kost het minder dan
  Halloween (gemeten op de ontwikkel-Mac: 2,9 tegen 4,3 seconden rekentijd per 10 seconden; Geen 1 tot 2). Witte
  sneeuw onderin maakte een volle lijst onleesbaar: houd grote vlakken donker. De slee meteen zien: typ
  `lobbyKerstSlee()` in de console van de pagina.
- **Kerst met grapjes** (`kerst2` in lobby-video): het script is van Kerst geleend (dezelfde sneeuw, zonder de slinger en
  de slee), de rest staat in een eigen stuk CSS en een eigen scriptblok (`.k2-…`). De figuren staan in `#k2-voor`, boven
  de tekst (`z-index: 4`); wie in de sneeuw staat wordt onderaan afgesneden (`clip-path`), want de sneeuwgrond ligt
  achter de tekst. Een grapje meteen zien: `lobbyKerstGrap(0)` tot en met `(6)` in de console van de pagina. Welk
  grapje aan de beurt is staat in `sessionStorage`, omdat de pagina elke vijf minuten herlaadt.
- **Stomme film in mpv**: de kaart leeft doordat de speler tien keer per seconde een andere van acht getekende versies
  neerzet (hele schermen: meer werk voor een trage laptop dan de gewone tekst). Faden gaat via zwart (`via_zwart`):
  eerst de film naar zwart, dan de kaart erin. Della Respira mist ’ “ ” … en –: die worden gewone tekens.
- **Hoofdletters op de lichtkrant**: PHP en paneel gebruiken dezelfde lijst (`LICHTKRANT_HOOFD`), anders klopt het rekenen
  in lampjes niet met het gifje (nagekeken: 800 keer gelijk). Het oude paneel (`index.php`) kent het vinkje niet en rekent
  met kleine letters: staat het aan, dan kan een film die je daar toekent rechts wegvallen; het nieuwe paneel toont dat rood.
- **"De lobby reageert niet, en verdieping 3 verandert de lobby mee"** (gemeld op 16 december): dat scherm opent dan het
  gewone adres, en dat is verdieping 3. Kijk eerst in `lobby-video/config.json` (zonder inloggen te lezen) of `lobby` en
  `verdieping3` eigen getallen hebben, en open beide adressen; toen klopte dat allemaal en was het alleen het adres op de
  computer in de lobby.
- **De spelertests draaien op de ontwikkel-Mac** (13 december): PyQt6 zit in `~/miniconda3/bin/python`, pytest
  alleen in `python3.11`. Zonder iets te installeren: maak een map met koppelingen naar `pytest`, `_pytest`,
  `pluggy`, `iniconfig`, `packaging` en `py.py` van python3.11 en start met
  `QT_QPA_PLATFORM=offscreen PYTHONPATH=<die map> ~/miniconda3/bin/python -m pytest tests -q`.
  `test_opmaak_van_de_eigen_tekst` mislukt daar altijd (de letter is op die Mac breder: 94 in plaats van 100), ook
  zonder wijzigingen. Voor een proef met het paneel: een los script dat de echte `Tekstlaag` en `Afbeeldinglaag`
  met een nep-mpv laat pollen; `git archive HEAD` geeft de spelercode van ervoor, als oude laptop ernaast.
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
- **Het nieuwe paneel, lichtkranten: het vak waarin je typt mag niet vervangen worden.** De pagina tekent een
  stuk opnieuw zodra de HTML ervan anders is (`zet`). Alles wat verandert terwijl je typt (de tekst zelf, de
  lampjes, auto of zelf, de meldingen) staat daarom niet in de HTML van de regels: `vulLicht` vult het na het
  tekenen in. Het onderdeel Tekst is een vast geraamte met losse vakken (`lkboven`, `lkrijen`, `lkfilms`, …)
  die elk apart vervangen worden; het zoekvak staat in het geraamte. Zet je er iets bij dat met het typen
  meeverandert, doe het dan ook zo, anders verdwijnt een half getypt accent (dode toets).
- **Lichtkranten, wat je net veranderde gaat voor.** Het paneel haalt de stand elke 10 seconden op, en
  Automatisch kan hem veranderen. Een antwoord wordt overgeslagen zolang er iets op versturen wacht, er een
  opdracht onderweg is, het venster open staat, of er sinds het vragen iets veranderd is (`lkVuil`,
  `lkOnderweg`, `lkDruk`, `lkSerie`). Alles gaat één voor één naar het paneel (`lkPost`); het antwoord is de
  nieuwe stand, ook wat Automatisch ervan maakte.
- **Automatisch moet precies zo breed rekenen als het gifje.** `lichtkrant_breedtes` en `lichtkrant_breedte`
  in `lib.php` doen dezelfde keuze en dezelfde som als `lk_letter` en `lk_schrijf` in `lichtkrant_gif.php`.
  Verander je een van de twee, vergelijk ze dan opnieuw (elk lettertype, grootte 7 tot 11, lastige teksten:
  op 13 december 880 keer gelijk). Het gifje zelf is door Automatisch niet veranderd: met Automatisch uit is
  het byte voor byte gelijk aan voorheen.
- **Automatisch testen met een nagemaakt programma**: `lichtkrant_ververs($nu)` neemt een tijdstip aan, en
  het programma komt uit `data/programma-cache.json` als dat hooguit tien minuten oud is. Haal zo'n nagemaakt
  bestand na de proef weer weg, anders staan de verzonnen films tien minuten op de lichtkranten van het
  proefpaneel. Doe dit nooit in de `data/` van de PHP-map zelf.
- **Het proefpaneel opzetten** (de tijdelijke map wordt gewist als de app opnieuw start, dat gebeurde op 13
  december midden in het werk): kopieer de `.php`-bestanden behalve `config.php`, en maak een eigen
  `config.php` met verzonnen waarden voor `DATA_DIR`, `PANEL_PASSWORD`, `API_KEY`, `SESSION_NAME` en
  `OFFLINE_AFTER_SECONDS`. Werk dat niet af is staat alleen veilig in de PHP-map of in de repository.
- **lobby-video aanpassen** (niet in git, en het lobbyscherm en de iPads draaien erop). Werk in een kopie
  naast een proefpaneel (`…/paneel/lobby-video` naast `…/paneel/laptops`, met de proefserver één map hoger
  gestart: het paneel verwacht lobby-video op `../lobby-video/`), en schrijf de wijziging als een script met
  vaste ankers dat je daarna op de echte map loslaat: zo is wat je getest hebt precies wat er komt.
  Vergelijk met `diff` wat de lobby en de iPads voor en na teruggeven (`index.php?tijd=20:00`,
  `ipad.php?zaal=1&tijd=20:00`). Zet een kopie van voor de wijziging **naast** de map, nooit erin: een
  `config.php.bak` in een webmap is voor iedereen te lezen als hij meegaat naar de hosting, en in
  `lobby-video/config.php` staat een wachtwoord. Vervang dat wachtwoord in elke proefkopie.
- **lobby-video moet elke halve upload overleven**: de eigenaar zet bestanden één voor één op de hosting.
  `index.php` gebruikt `achtergrondVan()` alleen als die bestaat, en `$lobbyScherm` alleen als het scherm in
  `$SCHERMEN` staat; anders gedraagt het zich als de lobby.
- **De miniatuur van het programmascherm is de echte pagina in een vak** (een iframe op ware grootte,
  verkleind met `transform: scale`). De pagina meldt zelf waar zijn onderdelen staan (`postMessage`,
  `lobby-elementen`) en neemt een nieuwe stand meteen aan (`lobby-uitlijning`). Het vak mag nooit opnieuw
  getekend worden, anders laadt het scherm opnieuw: daarom is "Plek en grootte" een vast geraamte
  (`PR_SKELET`) met losse vakken, en zet `prMini` het iframe er zelf in. De pagina heeft daarvoor
  `frame-src 'self'` en `media-src 'self'` nodig in de kopregel Content-Security-Policy.
- **De proefserver (`php -S`) geeft geen 404 voor een `.php`-adres dat niet bestaat**: hij stuurt het naar de
  dichtstbijzijnde `index.php`, dus in het proefpaneel geeft `lichtkrant_raw.php` na het weghalen gewoon 200
  met het oude paneel als inhoud. Of een bestand echt weg is zie je dus aan de inhoud, of op de hosting.
- **Een proef die klikt op iets wat de pagina net opnieuw getekend heeft, klikt in het niets**: de lijst met
  films van het oude paneel wordt na elke klik vervangen, en een knop die je daarvoor had opgezocht zit dan
  niet meer in de pagina. Zoek de knop voor elke klik opnieuw op, anders lijkt iets kapot wat werkt.
- **Namen van klassen in `beheer_gui.php` botsen makkelijk**: `.prog` bestond al (de streepjes in het
  schermpje van een laptop, `position:absolute; right:9%`), en een miniatuur met `class="mini prog"` schoof
  daardoor 51 pixels naar links. Zoek een naam eerst op voor je hem gebruikt.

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
   `lib.php`), en dezelfde dag YouTube en de afbeelding over de video (weer die drie; de map `data/afbeeldingen/` maakt het paneel zelf). Op 11 december het nieuwe bestand
   `lichtkrant_raw.php` (het gebruikt `read_lichtkrant()` uit `lib.php`; die moet er dus in de versie van 4
   december of later staan), en `lichtkrant_gif.php` (ook alleen dat bestand). Later op 11 december de keuze
   van de animatie: `index.php`, `api.php`, `lib.php` en `lichtkrant_gif.php`. Staat alleen het gifje er, dan
   speelt animatie 1 (met de ruimte tussen de lichtkranten verbeterd); staat `index.php` er zonder de
   andere twee, dan zegt het paneel bij een klik dat `api.php` en `lib.php` achterlopen. Aan het aantal
   beelden van het gifje zie je zonder inloggen welke animatie de hosting geeft (1 beeld, 300 tot ruim 400, of
   256; voor het omkeren van de letters ongeveer 250). Nog later die dag de grote letters: `lichtkrant_gif.php`, en `index.php` voor de knop 37. En 's nachts de tien lettertypes: het **nieuwe bestand `lichtkrant_letters.php`** en `lichtkrant_gif.php`, `index.php`, `api.php`, `lib.php` (vijf bestanden; ontbreekt het nieuwe bestand of `lib.php`, dan staat er alleen de knop Lichtkrant met de melding wat er nog op de hosting moet; staat alleen `api.php` achter, dan zegt het paneel dat bij een klik; staat alleen het gifje achter, dan kun je kiezen maar verandert er niets: aan het voorbeeld in het paneel zie je dat). Op 12 december de lettergrootte: weer die vijf (`lichtkrant_letters.php` is nu 354 kB; later die dag is alleen dat bestand nog eens veranderd, voor Batavia). Elke combinatie van oud en nieuw blijft werken (negen geprobeerd): zonder de nieuwe `api.php` en `lib.php` staan − en + uit, met de melding wat er op de hosting moet; zonder het nieuwe `lichtkrant_letters.php` is er alleen grootte 11; zonder het nieuwe gifje meldt het paneel boven het voorbeeld dat het gifje de lettergrootte niet kent. Zonder inloggen zie je het aan de kopregel van het gifje: `curl -sI https://0111.nl/lab-1/laptops/lichtkrant_gif.php` moet `X-Lichtkrant-Letter: <lettertype> <grootte>` geven. Op 12 december ook het nieuwe paneel: het bestand
   `beheer_gui.php` (stond er al als ontwerp; nu het echte) en `api.php` (YouTube toevoegen zonder af te spelen). Zonder
   inloggen zie je het zo: `curl -s https://0111.nl/lab-1/laptops/beheer_gui.php` geeft met de nieuwe versie alleen een
   inlogscherm (er staat `type="password"` in en nergens "Opdrachten"); het ontwerp van ervoor gaf zonder inloggen de hele
   pagina. Of `api.php` nieuw is zie je alleen ingelogd: het nieuwe paneel zegt het bij Toevoegen onder YouTube.
   Op 13 december is alleen `beheer_gui.php` veranderd (de laptops af: afbeelding, plek en grootte, per regel
   anders); zonder inloggen zie je dat verschil niet, vraag hem een laptop te kiezen en te kijken of er onder
   Afbeelding een knop "Afbeelding uploaden…" staat. Later op 13 december de lichtkranten in het nieuwe paneel,
   met Automatisch: `beheer_gui.php`, `api.php`, `lib.php` en `lichtkrant_gif.php` (vier bestanden). Elke mix
   werkt: zonder de nieuwe `api.php` en `lib.php` zegt het paneel bij het vinkje dat Automatisch nog niet kan,
   zonder het nieuwe gifje staat er een rode regel onder het voorbeeld. Zonder inloggen te zien:
   `curl -sI https://0111.nl/lab-1/laptops/lichtkrant_gif.php` moet `X-Lichtkrant-Auto: aan` of `uit` geven
   (dan staan het nieuwe gifje en de nieuwe `lib.php` er). Automatisch staat uit tot hij het vinkje zet.
   Nog later op 13 december het programmascherm met verdieping 3: `beheer_gui.php` en `api.php` in
   `/lab-1/laptops/`, en **in `/lab-1/lobby-video/`** `config.php` en `index.php` (dat is de `config.php` van
   lobby-video, een ander bestand dan die van het paneel; `verdieping3.php` bestaat niet meer). Zonder inloggen
   te zien: `curl -s https://0111.nl/lab-1/lobby-video/ | grep -o 'var schermId = "[a-z0-9]*"'` moet
   `"verdieping3"` geven en hetzelfde met `?scherm=lobby` erachter `"lobby"` (voor meer afbeeldingen tegelijk,
   dezelfde dag: `beheer_gui.php`, `api.php` en `lib.php`, en op de laptops `git pull` en de speler herstarten; elke
   mix van oud en nieuw werkt, dan met één afbeelding). Geven ze allebei `"lobby"`, dan
   staat een van de twee bestanden er nog niet. **Stand op 16 december** (met curl nagekeken): het nieuwe paneel, het
   gifje met Automatisch (aan) en lobby-video met verdieping 3 staan live, beide adressen geven het goede scherm, en de
   eigenaar ziet Verdieping 3 in `beheer_gui.php` ("top werkt"). Nog niet weggehaald van de hosting: `lichtkrant.php`
   en `lichtkrant_raw.php`.
   Voor het effect **Kerst** (16 december): `config.php` en `index.php` in `/lab-1/lobby-video/` (een kopie van ervoor
   staat op de ontwikkel-Mac in `__LAB1/lobby-video_kopie_16dec/`). Zonder inloggen te zien:
   `curl -s https://0111.nl/lab-1/lobby-video/ | grep -c ks-sneeuw` geeft dan 1 of meer. **Staat er sinds 16 december
   en is gekozen** (met curl gezien op de lobby, verdieping 3 en de iPads). Hoe het er op de echte schermen en op een
   echte iPad (Safari) uitziet heeft hij nog niet gezegd.
   **Kerst met grapjes** staat er sinds 16 december ook (zonder inloggen: `curl -s https://0111.nl/lab-1/lobby-video/ |
   grep -c 'k2-toneel voor'` geeft 1; dat zie je alleen zolang het effect gekozen is). Kopie van ervoor:
   `__LAB1/lobby-video_kopie_16dec_2/`.
   Voor de **stomme film** en **Alles in hoofdletters** (16 december): `beheer_gui.php`, `api.php` en `lib.php` in
   `/lab-1/laptops/`, en voor de stomme film `git pull` op de laptops. Elke mix werkt: het paneel zegt welk bestand of
   welke laptop achterloopt. Zonder inloggen zie je het niet; vraag hem of het vinkje aan blijft staan.
   Voor de **lege Simpel** (16 december): `beheer_gui.php` in `/lab-1/laptops/`. Zonder inloggen te zien:
   `curl -s https://0111.nl/lab-1/laptops/beheer_gui.php | grep -c '\.tegels'` geeft met de nieuwe versie 0.
   Controleer met curl of alles op de hosting staat: de opdracht moet de
   velden `playlist`, `skip`, `youtube`, `overlay.af_en_toe`, `overlay.ritme`, `overlay.eigen_tekst`, `overlay.eigen_opmaak`, `overlay.afbeelding` en `seek.naar` bevatten, en
   `https://0111.nl/lab-1/lobby-video/beheer.php` moet doorsturen (302) naar het paneel, en
   `https://0111.nl/lab-1/laptops/lichtkrant_raw.php` moet sinds 13 december **404** geven (de kale regel en
   de kopieerregel zijn weggehaald; staat hij er nog, dan heeft de eigenaar de twee bestanden nog niet van de
   hosting gehaald); `lichtkrant_gif.php` moet zonder inloggen 200 geven,
   `image/gif`, 1584 bij 11 pixels (`curl -s -o x.gif …` en dan `file x.gif`). Speler
   en paneel van verschillende versies werken samen (hoofdstuk 4); alleen 'af en toe' en springen
   naar een tijd doen dan gewoon aan of niets, en een oude speler toont bij een eigen tekst gewoon
   het programma. De eigen tekst werkt op een laptop pas na `git pull` en een herstart van de speler.
8. **Lichtkranten afmaken.** Het beheer staat er (6 rijen, films toekennen met één klik), en een ander
   programma haalt de regel op bij `lichtkrant_raw.php` of het plaatje bij `lichtkrant_gif.php` (11
   december; het plaatje is een proef: "we gaan het ook met een gifje proberen"). Het plaatje is nog niet op
   een echte lichtkrant gezien: vraag na zijn proef of de letter en de plek goed zijn (de kleuren koos hij
   zelf: zwart op wit), en of de beweging met het logo goed afspeelt en mooi is; en welke van de twee
   animaties hij houdt, of het omkeren van de letters in animatie 2 op de echte lampjes te lezen is (dunne donkere letters in een verlicht vlak; een vet lettertype leest daar beter), en wat hij aan animatie 2 verder anders wil (de vijf scènes staan onder elkaar in
   `lk_film`). Te verstellen met één getal elk, bovenin `lichtkrant_gif.php`: de snelheid (`LK_BEELD_CS`),
   de rust tussendoor (`LK_RUST_CS` voor animatie 1, `LK_RUST2_CS` voor animatie 2) en de
   ruimte tussen de lichtkranten (`LK_TUSSEN`). Houdt de COM-poort het niet bij, maak dan de beelden
   langzamer of laat het logo 2 rijen per beeld schuiven; of kies in het paneel Geen animatie. Sinds 12 december rekent het paneel in lampjes of een tekst in het plaatje past (hoofdstuk 1); 'Tekens per rij' is alleen nog de lengte van de kopieerregel. **Stand op 11 december:** beide bestanden stonden
   op de hosting (de eigenaar uploadt uit de PHP-map terwijl er nog aan gewerkt wordt) en zijn met curl
   gecontroleerd: de regel was 6 × 56 tekens, het plaatje 1584 bij 11 en byte voor byte gelijk aan wat het
   bestand lokaal van die regel maakt. De breedte stond daar dus op **56**, en lichtkrant 5 en 6 (twee films,
   helemaal vol) verloren rechts 3 tekens. Toen voorgelegd aan de eigenaar: de breedte in het
   paneel op 52 zetten, of een smallere letter. Daar kwam geen antwoord op, en 's avonds vroeg hij juist om
   grotere letters (hoofdstuk 1): stel een smallere letter dus niet meer voor. Later die dag stond ook de **bewegende**
   versie op de hosting, weer byte voor byte gelijk aan wat het bestand lokaal van die regel maakt (526
   beelden, een rondje van 68,6 seconden, 0,5 MB); het bewaren in `data/` werkt daar (antwoord binnen 0,2
   seconde). De breedte stond nog op 56, maar met de films van dat moment (hooguit 52 tekens op een rij)
   viel er niets weg. Aan het eind van die dag stonden ook de drie knoppen en animatie 2 op de hosting: het
   gifje daar was animatie 2 (256 beelden, een rondje van 63,5 seconden), weer byte voor byte gelijk aan wat
   de bestanden lokaal van die regel maken. De eigenaar had toen dus de vier bestanden geüpload en zelf
   Animatie 2 gekozen; wat hij ervan vindt op de echte lichtkranten heeft hij nog niet gezegd. **Grote
   letters (11 december, laat):** `lichtkrant_gif.php` en `index.php` zijn aangepast in de PHP-map en lokaal
   nagekeken (elk beeld van de drie standen). Het gifje stond een paar minuten later al op de hosting, byte
   voor byte gelijk aan wat het bestand lokaal van die regel maakt (animatie 2, 249 beelden); of `index.php`
   met de knop 37 er ook staat is niet gecontroleerd (dat zie je alleen ingelogd). De breedte stond daar op
   56, met op vier lichtkranten één film van 26 tekens (past). Aan de
   eigenaar gemeld: er passen nog 37 tekens, zet de breedte op 37. Vraag na zijn proef of de grote letter zo
   goed is, en wat hij wil met twee films op één lichtkrant. **Tien lettertypes (11 december, nacht):** de vijf
   bestanden staan in de PHP-map en zijn lokaal nagekeken (elk lettertype vergroot bekeken, kiezen en weigeren
   via de API, het voorbeeld en de rode melding in de browser, gemengde versies). Een uur later stonden ze op
   de hosting, met Batavia gekozen en animatie 2 met het omkeren van de letters: het gifje daar was byte voor
   byte gelijk aan wat de PHP-map van die regel maakt (256 beelden). Daarna is alleen de naam van de eerste knop
   nog veranderd (`lib.php` en `index.php`; of die er staan zie je alleen ingelogd). Op de echte lichtkranten
   nog niet gezien. Vraag welke lettertypes hij houdt en of hij
   andere wil; of hij de licentie van Batavia koopt (dan de echte cijfers erin, hoofdstuk 9); (het tellen rekent
   sinds 12 december met de echte breedte). **Lettergrootte en passen in lampjes (12 december):** de vijf
   bestanden staan in de PHP-map en zijn lokaal nagekeken met een kopie van het paneel (`php -S`) en de tekst
   van de hosting: − en + per lettertype, het venster bij +, een ander lettertype en een andere breedte, typen
   en plakken tot de lichtkrant vol is, twee films, Passend maken, weigeren van een ongeldige grootte, negen
   combinaties van oude en nieuwe bestanden, en het gifje zelf (volle grootte byte voor byte gelijk aan
   voorheen; van vijf combinaties van lettertype, grootte en animatie elk beeld en elke duur teruggelezen in
   de browser). Niet getest: de echte hosting en de echte lichtkranten. Op de hosting stonden toen nog de
   bestanden van 11 december (het gifje gaf geen kopregel `X-Lichtkrant-Letter`), met Arial op volle grootte en
   op lichtkrant 5 een regel van 295 lampjes (past niet; op grootte 9 is hij 252): met twee keer − past alles. Later
   op 12 december stonden de vijf bestanden op de hosting: het gifje gaf `X-Lichtkrant-Letter: lichtkrant 9` (hij
   koos dus de puntjesletter op 9) en het eerste beeld klopte lampje voor lampje met wat de PHP-map van die regel
   maakt; de regel van Donnie Darko stond er met 4 spaties op 263 lampjes, dus het passend maken werkt daar. Daarna
   is Batavia opnieuw opgehaald en getekend (hoofdstuk 1): **alleen `lichtkrant_letters.php` moet nog een keer naar
   de hosting**. Of dat gebeurd is zie je zonder inloggen niet; vraag hem in het paneel Batavia te kiezen en op − te
   drukken tot 8 (lukt dat, dan staat het nieuwe bestand er). Vraag
   na zijn proef: welke maten op de echte lampjes te lezen zijn (de kleinste, 7 hoog, zijn dun).
   'Tekens per rij' gaat weg uit het paneel (zie hoofdstuk 8). Nog niet gezegd: welk programma het plaatje ophaalt en afspeelt, en of het de kale
   regel in UTF-8 leest. Leest het iets anders (bijvoorbeeld Windows-1252), dan
   gaan é, € en … mis en moet de pagina in die codering antwoorden; vraag het als hij vreemde tekens meldt.
   Merk en type van de lichtkranten zijn niet genoemd (wel: rode ledjes, aan een COM-poort, zie hoofdstuk 1).
   Films van morgen staan nu met alleen hun tijd op de lichtkrant; misschien wil hij daar "morgen" bij.
   **12 december, later:** de eigenaar meldt "lichtkranten werken perfect". Meer zei hij er niet bij (niet welk
   lettertype, welke grootte of welke animatie hij op de echte lichtkranten gebruikt).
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
   **12 december:** de eigenaar meldt dat YouTube op de laptops werkt ("lichtkranten werken perfect en op de laptops
   de youtube ook"), met één opmerking: "het valt me bij youtube alleen op dat hij pas lijkt te beginnen als de film
   die aan het spelen is, is afgelopen". Daarop: "we gaan eerst analyseren dan pas aanpassen". **Er is dus niets
   aangepast.** Stand van de analyse (alleen de code gelezen; op de ontwikkel-Mac staat geen mpv en geen yt-dlp, dus
   niets nagemeten): nergens in de speler wacht iets op het einde van de film. Zodra de video gevonden is gaat er
   meteen een `loadfile … replace` naar mpv (`_op_uitkomst` → `veranderd` → `_on_youtube` → `_apply_state` →
   `YoutubeSpeler.start`). Wel wordt de video **twee keer opgezocht**: eerst door de speler zelf (`youtube.zoek`,
   de film speelt intussen door) en daarna nog eens door de ytdl-hook van mpv (het beeld staat dan stil of is
   zwart), en `yt-dlp.exe` start op Windows traag (het pakt zichzelf elke keer uit). Mislukt de eerste poging, dan
   komt de volgende pas na 30 seconden. Gevraagd aan de eigenaar: de regels uit `player.log` van een laptop na één
   proef (tijden van `opdracht … YouTube`, `gevonden`, `speelt YouTube` en `volgende film`), en hoe lang de films
   daar duren. Daarop zei hij: "misschien vergis ik me". Het is dus een indruk, geen vastgesteld probleem: niet
   verder zoeken en niets veranderen tot hij het opnieuw meldt of de logregels stuurt. Mogelijke verbetering, nog niet voorgesteld als opdracht: één keer opzoeken in plaats van twee keer
   (de speler geeft mpv zelf de adressen van beeld en geluid).
   En de **afbeelding over de video** (8 december): getest met nep-mpv, en het paneel (een kopie, met
   `php -S`) met een nep-laptop die de echte code van de speler gebruikt: uploaden, ophalen met de sleutel,
   plek en grootte, de miniatuur, een PNG en een WebP met doorzichtigheid (nagetekend op een nagemaakt
   filmbeeld). **Nog niet in echte mpv gezien**, dus op een laptop te testen: of de afbeelding goed over de
   film staat en de tekst erboven komt (twee lagen in mpv); of hij op de goede plek staat op een scherm met
   Windows-schaling (125 of 150 %); of hij blijft staan zonder knipperen als de volgende film begint; en of
   het uploaden op de echte hosting werkt (daar is niets naartoe gestuurd: het is productie). En **meer
   afbeeldingen tegelijk** (13 december): getest met de echte spelercode en een nep-mpv tegen een proefpaneel (drie
   tegelijk uploaden met een fout bestand ertussen, acht en een negende, elk apart verplaatsen, eraf en erop, een
   laptop met de oude speler, het oude paneel, halve uploads, na een herstart). Nog niet in echte mpv gezien, en
   niet op een trage laptop (acht grote afbeeldingen samenvoegen kost bij elke klik even rekentijd).
   En de **evenementen** (16 december): getest met de echte website, de echte spelercode en een nep-mpv tegen een
   proefpaneel. Nog niet in echte mpv op Windows gezien: het faden, de letter van de korte tekst (Segoe UI), en of een
   trage laptop het tekenen binnen de 2 seconden pauze haalt (op de Mac 0,05 tot 0,2 seconde). Naar de hosting:
   `beheer_gui.php`, `api.php` en `lib.php`; op de laptops `git pull`. De **stomme film** is op dezelfde manier getest (met
   de oude speler ernaast); in mpv op Windows nog niet gezien: of het beeld op een trage laptop vloeiend leeft en of de
   film eronder dan niet hapert.
10. **Spotlight met alleen een naam** (gevraagd als vraag, niet als opdracht, 4 december). Nu vult
   iemand de map met de hand. De filmpagina op lab-1.nl heeft alles behalve het trailerbestand en
   perscitaten: titel, poster, cast, regie, feiten, tekst en het YouTube-nummer van de trailer; een
   evenementpagina heeft poster, foto's, tekst, data en soms een trailer. Te bouwen: een script dat
   van een adres een map maakt (`tools/spotlight_maken.py`, nog niet geschreven). Het lastige deel is
   de trailer ophalen (yt-dlp, breekt geregeld) en goede stukken kiezen: zonder opgave neemt het
   draaiboek zelf drie stukken van tien seconden, en dan kan er een tekstkaart of ondertitel in zitten.
   **12 december:** dit wordt 'Maken' onder Uitgelicht in het nieuwe paneel (een lijst met alle unieke films uit
   het programma, of een link van de website). De eigenaar: "die moet dan 'gaan maken' maar dit hebben we nog
   als todo". Nog niet bedacht hoe en niet gebouwd; zie punt 12 en `todo.md` in de PHP-map, deel 5.
11. **Trailers in git** maken de repository 36 MB groter per twee spotlights. Voor meer dan een demo:
   de trailers op de hosting zetten en door de speler laten ophalen.
12. **Het bedieningspaneel opnieuw indelen, met een simpele modus. Samen ontworpen; de bouw is op 12 december
   begonnen in `beheer_gui.php`** (lees eerst het stuk "De bouw is begonnen" onderaan dit punt; wat daarboven staat
   is hoe het ontwerp tot stand kwam, en met 'het ontwerp' is daar het bestand bedoeld dat nu
   `beheer_gui_ontwerp.php` heet). De
   eigenaar: hij is tevreden over wat het paneel kan, maar "het is wel rommelig geworden in het bedieningspaneel";
   het moet beter ingedeeld en toekomstbestendiger, zodat "personeelsleden die per se niet heel technisch zijn, wel
   met versimpelde knoppen handelingen kunnen gaan doen". En: "hij is nu ook erg dark mode en met veel kleine
   toelichtende letters. ik wil dus eigenlijk ook een simpel modus. maak een helemaal los bestand beheer_gui.php.
   daar gaan we puur even samen ontwerpen zonder dat de knoppen al werken. eerst dus echt mocken samen." Dus:
   **niets aan `index.php` veranderen en niets werkend maken tot hij het ontwerp goed vindt.** (Dat laatste
   gaf hij op 12 december: bouwen mag, in `beheer_gui.php`; `index.php` blijft onaangeroerd.)
   `beheer_gui.php` (in de PHP-map) is dat ontwerp: één los bestand, licht, grote knoppen, weinig tekst. Het leest
   niets, bewaart niets en stuurt niets (de kopregel Content-Security-Policy staat de pagina geen enkel verzoek
   toe); er zit geen login op omdat er niets echts in staat. Alles erin is een voorbeeld. De eerste opzet (keuzes
   van Claude, nog niet door hem beoordeeld): bovenaan **Snel kiezen**, vier 'standen' die alle hoeken in één tik
   zetten (Gewone avond, Haardvuur, Vroeg Pieken, Besloten avond; de namen zijn verzonnen); daaronder **Per
   scherm** vier tegels (Lobby, Nintendo-hoek, Scène-hoek, Lichtkranten) met een klein schermpje van wat er te zien
   is; een tik op een tegel opent een vak met alleen de dagelijkse keuzes (hoek: Films, Haardvuur, Uitgelicht of
   Eigen tekst, Vorige en Volgende, filmprogramma Uit / Af en toe / Altijd; lobby: achtergrond en welke films
   opvallen; lichtkranten: de zes regels, 'Films van vanavond erop', Leegmaken, het logo Uit / Rustig / Druk).
   Rechtsboven een schakelaar Simpel / Uitgebreid (zie hieronder). De koppen
   vragen om Bebas Neue, maar het lettertype zit niet in het bestand: je ziet een smalle letter van de computer.
   Nog niet beantwoord door de eigenaar: welke handelingen personeel echt doet, of personeel een eigen ingang
   krijgt zonder toegang tot de rest (nu is er één wachtwoord), en waarop ze het bedienen (telefoon, tablet,
   computer). Het idee erachter, door Claude voorgesteld en nog niet door hem bevestigd: twee lagen (dagelijks
   voor personeel, instellen voor hem) met standen die hij zelf klaarzet.
   **Uitgebreid, ook als ontwerp** (12 december; de eigenaar: "maak ook even uitgebreid als mockup"). De
   schakelaar wisselt nu echt tussen de twee weergaven, in hetzelfde bestand en in dezelfde lichte stijl; wat je
   in de ene kiest staat ook in de andere (alleen op de pagina, er wordt nog steeds niets gelezen of verstuurd).
   De eerste indeling (links alle schermen onder elkaar: Lobby, de hoeken, Lichtkranten, Standen) wees hij af:
   "ik zou bij uitgebreid wel de tabbladen behouden. laptops - programmascherm & ipads - lichtkrant omdat dit 3
   echt totaal andere toepassingen zijn, en bij laptops, links de 'online zijnde' laptops." **Zo is het nu, stel de
   lijst met alle schermen door elkaar niet opnieuw voor:** bovenaan drie tabbladen (*Laptops*, *Programmascherm &
   iPads*, *Lichtkranten*), en alleen bij Laptops links de laptops die online zijn. Keuzes van Claude daarbij: het
   derde tabblad heet Lichtkranten (meervoud, zoals in het huidige paneel; hij schreef "lichtkrant"); Standen is
   een kleine vierde knop rechts naast de tabbladen, met een stippelrand (hij noemde drie tabbladen; Standen stond
   al in het ontwerp en is niet weggehaald); in Simpel heet de tegel nog Lobby. Binnen een tabblad is alles
   **verdeeld over een paar onderdelen** in plaats van één lange kolom kaarten. Een laptop: bovenaan wat er nu
   speelt (schermpje, voortgang, Vorige, Volgende, +30 s, Spring naar), daaronder *Wat speelt* (Films per map,
   Speellijst, YouTube, Uitgelicht), *Tekst* (uit / af en toe / altijd met de seconden, filmprogramma of eigen
   tekst met kleur, letter en regels), *Afbeelding* en *Plek en grootte* (wat je verplaatst, pijltjes, negen vaste
   plekken, grootte). Programmascherm & iPads: *Weergave* (welke films opvallen, effect, afgelopen films), *Achtergrond* (video of
   kleur), *Plek en grootte* (per scherm: lobby, verdieping 3 en de iPads; zie verderop). Lichtkranten: de zes rode regels bovenaan, dan
   *Tekst* (zes invulregels met 'past' of 'te lang', de films met knopjes 1 tot 6), *Letter* (lettertype,
   grootte, lengte van de kopieerregel), *Beweging* (het logo) en *Ophalen* (kopieerregel, kale regel, gifje).
   *Standen*: de lijst met de snelle knoppen van Simpel, met Aanpassen en Nieuwe stand (alleen de lijst; het
   scherm om een stand te maken is nog niet getekend). Bewust weggelaten uit het ontwerp: de kleine uitleg bij
   elk onderdeel (zijn klacht), en 'past' is hier een voorbeeld (het telt tekens van de puntjesletter, niet het
   echte lettertype). Het adres onthoudt waar je bent (`beheer_gui.php#uitgebreid/laptops/nintendo/tekst`), zodat je een
   plek kunt doorsturen of opnieuw laden. Nagekeken in de browser op 1280, 800 en 375 breed: elke knop, typen
   met vreemde tekens (wordt als tekst getoond), niets valt buiten het scherm, geen foutmeldingen. Niet getest:
   op de hosting, op een echte telefoon of tablet. Wat hij nog moet zeggen: of de onderdelen binnen een tabblad
   zo goed zijn, wat er in Simpel hoort en wat alleen in Uitgebreid, en of Uitgebreid ook zo licht mag of donker
   moet blijven.
   **Standen: nog niets besloten** (12 december). De eigenaar: "die standen moeten we het nog over gaan hebben,
   dus dat wordt nog helemaal opnieuw bediscussierd". 'Snel kiezen' in Simpel en de knop Standen in Uitgebreid
   zijn dus alleen een eerste idee van Claude. Werk ze niet verder uit en bouw er niets op voort tot dat gesprek
   geweest is; ze staan nog in het ontwerp omdat hij niet vroeg ze weg te halen.
   **Standen weg, opdrachten in Simpel** (12 december, later). De eigenaar: "standen mag weg." En: "bij simpel
   gaan we opdrachten geven die in uitgebreid geconfigureerd zijn, en dus detaillistisch in te stellen. maak twee
   drie knoppen even als voorbeeld, die logisch lijken." Uit het ontwerp zijn daarom 'Snel kiezen' in Simpel en
   de knop Standen in Uitgebreid weg (wat hierboven over standen staat is dus geschiedenis; stel standen niet
   opnieuw voor). In Simpel staat nu bovenaan **Opdrachten** met drie voorbeelden die Claude koos: *Films in de
   hoeken*, *Haardvuur in de hoeken*, *Vroeg Pieken uitlichten*. Een opdracht is een knop die iets doet en blijft
   niet ingedrukt staan (een stand was een toestand).
   **Opdrachten maken we in de broncode, niet in het paneel** (12 december, later). Claude tekende eerst bij
   elk scherm in Uitgebreid een onderdeel Opdrachten (een lijst, vinkjes voor wat de opdracht zet, een naam, de
   knop Opdracht maken), na zijn antwoorden "Bij het scherm zelf" en "Ja, dat mag" op vragen van Claude. Daarop
   zei hij: "je denkt wel wat te moeilijk wij gaan later voor de simpel nog opdrachten maken. het hoeft niet 1
   groot edit samenstel programma te worden. dat zullen wij veel vaker aanmaken in claude, hier dus zelf met
   broncode." Dat onderdeel is weer uit het ontwerp gehaald. **Stel geen scherm voor om opdrachten in het paneel
   te maken of aan te passen:** een opdracht schrijven we samen in de broncode, en welke er komen is voor later.
   De drie knoppen in Simpel zijn alleen voorbeelden. Wat hij zei over wat een opdracht is: "je maakt een
   opdracht door de huidige instellingen als maak opdracht toe te kennen" (een opdracht zet een scherm op een
   vaste, vooraf bedachte instelling). Aantekeningen voor de bouw: `todo.md`, deel 6.
   **Laptops, Wat speelt** (12 december). De eigenaar: "bij laptops wil ik bij wat er speelt speellijst en films
   onder 1 tab, eerst speellijsten daarna losse films. bij youtube wil ik alleen de link toevoegen en eronder
   moet je op afspelen aanklikken. bij uitgelicht hebben we maken (dit kan nog niet) en afspelen (dat kan nu al
   wel). bij maken gaan we een lijst zien met alle unieke films in de lijst OF een link die we van de website
   meegeven. die moet dan 'gaan maken' maar dit hebben we nog als todo." In het ontwerp heeft *Wat speelt* nu
   drie tabjes: **Films** (eerst Speellijsten, dan Losse films per map), **YouTube** (link plakken en Toevoegen:
   dat zet hem alleen in de lijst; eronder per video Afspelen en een kruisje) en **Uitgelicht** (Afspelen, en
   daaronder Maken met het merkje 'komt nog': een vak voor een link van lab-1.nl en de lijst met unieke films,
   elk met een knop Maken die alleen 'komt nog' zegt). Keuzes van Claude: een tabje openen start niets op de
   laptop (eerst was het tabje kiezen hetzelfde als afspelen), op het tabje van wat er speelt staat 'speelt nu',
   de stopknop staat er alleen als YouTube of een uitgelichte film speelt, en Afspelen staat boven Maken. Voor de
   bouw: het echte paneel speelt een YouTube-link nu meteen af en bewaart hem dan; alleen bewaren moet erbij
   (`todo.md`, deel 4). 'Gaan maken' is een open todo (`todo.md`, deel 5; zie ook punt 10 hierboven).
   **Lichtkranten in het ontwerp** (12 december, na zijn besluit in hoofdstuk 8): "Lengte van de kopieerregel" is
   eruit; achter elke invulregel staat hoeveel lampjes de tekst gebruikt van de 264 (groen of rood; een voorbeeld
   met de puntjesletter), zonder grens in tekens; het onderdeel *Ophalen* heet nu *Gifje* en toont alleen de vaste
   maten (264 bij 11, 1584 bij 11) en het adres van het gifje. De kopieerregel en de kale regel heeft Claude uit
   het ontwerp gelaten; of ze ook echt weg mogen is nog niet gevraagd.
   **Lichtkranten automatisch** (12 december). De eigenaar: "bij tekst in de lichtkrant gaan wij automatisch
   kijken naar de films van de aankomende nacht, pas nadat het donker is. dus vaak wat er speelt vanaf 1900. je
   moet wel kunnen editen, maar veel moet dus automatisch gaan. je gaat dus een soort aanvulknoppen (redelijk
   zoals dit nu werkt) krijgen en dat je in de regels kunt schrijven (wat al kan). er moet dus wel een vinkje
   (automatisch) staan." In het ontwerp staat nu bovenaan het onderdeel Tekst een vinkje **Automatisch** ("Films
   van vanavond, vanaf 19:00"; in het voorbeeld staat de film van 18:35 dus niet op een lichtkrant). Keuzes van
   Claude, nog niet door hem beoordeeld: lichtkrant 1 krijgt de eerste film, 2 de tweede (niets schuift op);
   achter elke regel een knopje **auto** of **zelf**: typen, een film erop zetten of het kruisje maakt de regel
   'zelf' en dan blijft hij staan, een tik op het knopje geeft hem terug; de aanvulknop heet "Films vanaf 19:00 →
   1 tot 6"; Alles leegmaken zet Automatisch uit. Simpel is niet veranderd. Voor de bouw is het grote punt dat
   Automatisch op de server moet gebeuren (het paneel staat 's nachts niet open; nu maakt de browser de regels
   op), en er ligt een botsing met zijn eis "nooit stil inkorten": bij Automatisch is er niemand om een inkorting
   goed te keuren. Dat en zeven andere vragen (wat is donker, wat staat er overdag, films na middernacht, loopt
   het mee, meer dan zes films, hoe lang blijft een eigen regel) staan in `todo.md`, deel 2. Vraag ze voor je bouwt.
   **Verdieping 3, en Video bij 'Wat verplaats je?'** (12 december). De eigenaar: "bij Wat verplaats je? moet ook
   video staan", en: "Voor lobby moet ik ook verdieping 3 hebben. verdieping 3 werkt hetzelfde als lobby scherm,
   maar je moet hem wel los kunnen aanpassen." Er komt dus een **tweede programmascherm, op verdieping 3**. In het
   ontwerp (tabblad Programmascherm & iPads, Plek en grootte) staat bij 'Welk scherm?' nu Lobby, Verdieping 3,
   iPad zaal 1, 2, 3 en 4 & 5, elk met een eigen plek en grootte; in de kop staan 'Lobby openen' en 'Verdieping 3
   openen'. Bij 'Wat verplaats je?' staan nu de onderdelen die het beheer van lobby-video al kent (`$SCHERMEN` in
   `lobby-video/config.php`): lobby en verdieping 3 Geheel, Video, Klok, Titel, Lijst; een iPad Geheel, Video,
   Klok, Lijst, Cijfer; iPad zaal 4 & 5 een lijst en een cijfer per zaal. Het ontwerp had alleen Geheel, Titel en
   Lijst: Video, Klok en Cijfer waren door Claude vergeten, niet weggelaten. Op de vraag wat bij verdieping 3 los
   moet kunnen (alleen plek en grootte, of ook de achtergrond) koos hij **"Ook achtergrond"**: verdieping 3 heeft
   een eigen plek en grootte en een eigen achtergrond (video of effen kleur). In het ontwerp staat in het
   onderdeel Achtergrond daarom ook 'Welk scherm?': *Lobby en iPads* (de iPads doen mee met de lobby, zoals nu)
   of *Verdieping 3*; de twee schermkeuzes lopen gelijk. Welke films opvallen, het effect en de afgelopen films
   blijven voor alle schermen samen (daar is niet apart naar gevraagd; het volgt uit zijn keuze). Op de vraag of
   verdieping 3 ook een tegel in Simpel krijgt: **"Ja, tegel erbij"**. Simpel heeft nu vijf tegels (Lobby,
   Verdieping 3, Nintendo-hoek, Scène-hoek, Lichtkranten). Keuze van Claude: in het vak van Verdieping 3 staat
   alleen de achtergrond (Video of Effen kleur); 'Welke films vallen op?' staat alleen bij Lobby en geldt voor
   beide. Bij de
   laptops staat Video niet bij 'Wat verplaats je?': dat kan daar nu niet, en hij zei het bij het
   programmascherm. Niets gebouwd: in het echte lobby-video bestaat verdieping 3 nog niet en is er één
   achtergrond voor alles. Wat er moet veranderen en wat eerst gevraagd moet worden staat in `todo.md`, deel 3.
   **`todo.md` in de PHP-map** (gevraagd door de eigenaar: "schrijf het op voor als we het gaan bouwen, in een
   todo.md"): wat er voor de bouw besloten is, met per bestand wat er voor de lichtkranten moet veranderen, wat
   eerst gevraagd moet worden en wat nog niet besloten is. Lees dat voor je aan het paneel begint en houd het bij.
   Deel 0 daarvan is de stand van de bouw.
   **De bouw is begonnen** (12 december). Op de vraag van Claude of het ontwerp af was en of de bouw in
   `beheer_gui.php` mocht, naast het oude paneel: "ja begin met bouwen, en inderdaad de huidige index.php niet
   aanraken. bouw hem gewoon in beheer_gui.php". Dus: **`index.php` blijft zoals hij is** (niet aanpassen, ook niet
   om naar het nieuwe paneel te verwijzen, tenzij hij het vraagt), het nieuwe paneel groeit in `beheer_gui.php`, en
   het ontwerp van voor de bouw is bewaard als `beheer_gui_ontwerp.php` (om terug te kijken; hoeft niet naar de
   hosting). Het nieuwe paneel gebruikt de login en de `api.php` van het oude; aan de speler is niets veranderd.
   **Wat er nu echt werkt**: inloggen (je komt terug op de plek uit het adres); Simpel met de drie
   voorbeeld-opdrachten, een tegel per laptop en per laptop Films, Haardvuur, Uitgelicht, Eigen tekst, Vorige en
   Volgende film en het filmprogramma Uit / Af en toe / Altijd; Uitgebreid, tabblad Laptops: links de laptops, de
   kop met wat er speelt en de voortgang (Vorige, Volgende, +30 s, Spring naar), het onderdeel Wat speelt (Films:
   speellijsten en losse films per map; YouTube: toevoegen, afspelen, stoppen, uit de lijst halen; Uitgelicht:
   afspelen, stoppen, scènes) en het onderdeel Tekst (uit / af en toe / altijd, de seconden, filmprogramma of
   eigen tekst, welke films opvallen, afgelopen films, kleur, letter en links / midden / rechts), en sinds 13
   december ook 'Per regel anders', Afbeelding en Plek en grootte (zie "De laptops zijn af" hieronder). **Nog niet
   gebouwd**, in de pagina gemerkt met "komt nog": Uitgelicht maken en de echte opdrachten voor Simpel (de
   tabbladen Lichtkranten en Programmascherm & iPads staan er sinds 13 december, zie onderaan dit punt).
   Bovenaan de pagina staat "In aanbouw".
   Eén ding kwam erbij in `api.php`: YouTube toevoegen zonder af te spelen (hoofdstuk 4); het oude paneel merkt
   daar niets van. **Keuzes van Claude, nog niet door hem beoordeeld**: (1) één wachtwoord, hetzelfde als het
   oude paneel (de vraag of personeel een eigen ingang krijgt staat nog open); (2) de vriendelijke namen van de
   laptops (`NAMEN`: Nintendo-hoek, Scène-hoek), de video van het haardvuur (`HAARDVUUR`, zijn voorbeeld
   `bFivPcgQARo`) en de opdrachten (`OPDRACHTEN`) staan bovenin het script van `beheer_gui.php`, in de broncode
   zoals hij dat voor de opdrachten wilde; (3) de drie opdrachten gelden voor alle laptops die online zijn en de
   pagina stuurt ze zelf, laptop voor laptop; "Films in de hoeken" stopt alleen YouTube en Uitgelicht en laat de
   tekst met rust; lukt het op een laptop niet (oude speler zonder YouTube), dan noemt de melding die laptop en
   gaat de rest door; (4) laptops die niet reageren blijven 12 uur staan onder "Reageert niet", met wanneer ze
   het laatst gezien zijn (hij vroeg alleen om de laptops die online zijn); (5) in Simpel zet Films de laptop
   helemaal terug: YouTube en Uitgelicht stoppen en een eigen tekst gaat van het scherm, maar blijft in het vak
   staan voor de volgende keer; (6) onderaan een link naar het oude paneel en Uitloggen. **Voor wie verder
   bouwt**: de pagina tekent elk stuk opnieuw als de stand van de laptops verandert (elke 3 seconden opgehaald);
   wat iemand typt staat daarom niet in de HTML maar in `velden` en wordt na het tekenen teruggezet, met de
   cursor (`vulVelden`); een map met films openen doet de pagina zelf (`mapOpen`), anders klapt hij bij elke
   verversing dicht; een antwoord van `action=players` dat al onderweg was toen er een opdracht verstuurd werd,
   wordt weggegooid (anders springt een knop even terug); het script gebruikt geen `?.` en `??` (oudere iPads).
   Alles wat van buiten komt (namen van films en laptops, titels van YouTube, getypte tekst) gaat door `esc()`.
   **Getest** met een kopie van het paneel (`php -S`, verzonnen wachtwoord en sleutel) en vier nep-laptops die
   zich melden zoals de speler: elke knop, een film met `<`, `&` en `"` in de naam, een laptop zonder YouTube, een
   laptop die niet reageert, een YouTube-video die niet lukt, een verlopen login, en de breedtes 1280, 800 en
   375. **Niet getest**: de hosting, de echte laptops, een echte telefoon of tablet, Safari. Naar de hosting
   moeten `beheer_gui.php` en `api.php`. Vragen die nog bij hem liggen (geen houdt de bouw tegen): of personeel
   een eigen wachtwoord krijgt dat alleen Simpel laat zien; of verdieping 3 een liggend scherm is zoals de lobby;
   en of Automatisch op de lichtkranten een titel die niet past zelf mag inkorten met … (zijn eis was "nooit stil
   inkorten", en 's nachts is er niemand om het goed te keuren; beantwoord op 13 december: ja, hoofdstuk 8).
   **De laptops zijn af** (13 december). Op de vraag wat er hierna gebouwd moest worden koos de eigenaar "Laptops
   afmaken" (de andere keuze was Lichtkranten). In `beheer_gui.php` werken nu ook: (a) bij de eigen tekst **Per
   regel anders** (per regel grootte met − en +, letter en kleur, en "Alle regels weer gelijk"; alleen te zien als
   de tekst op de laptop twee of meer regels heeft); (b) het onderdeel **Afbeelding**: uploaden, de lijst met
   tegels (een tik zet hem op deze laptop), "Van het scherm halen", het kruisje dat hem uit de lijst haalt, en
   één regel over hoe het ervoor staat (de laptop heeft hem nog niet, haalt hem op, het lukt niet, oude speler);
   (c) het onderdeel **Plek en grootte**: kiezen wat je verplaatst (Geheel, Titel, Lijst; bij een eigen tekst
   alleen die; de afbeelding als er een staat), de **miniatuur van de laptop** met een vak om elk onderdeel (een
   tik op een vak kiest het), pijltjes, negen vaste plekken, Grootte − en +, Schermvullend en Terug naar
   standaard. Er is alleen `beheer_gui.php` veranderd: het gebruikt wat `api.php` en `lib.php` sinds 8 december
   al kunnen (hoofdstuk 4), en `index.php` is niet aangeraakt. **Keuzes van Claude, nog niet door hem
   beoordeeld**: (1) snel klikken wordt één opdracht: de pagina laat het meteen zien, wacht een kwart seconde en
   stuurt dan het eindresultaat (`schuif` in het script; zolang er zo'n opdracht onderweg is neemt de pagina de
   stand van de server niet over, en mislukt het versturen dan springt alles terug en staat de fout in beeld);
   (2) het vak in de miniatuur schuift meteen mee, het plaatje volgt als de laptop opnieuw getekend heeft;
   (3) Geheel, Titel en Lijst schuiven een half procent van het scherm per klik en groeien 5 % (zoals het oude
   paneel), de eigen tekst en de afbeelding schuiven 2,5 % van de vrije ruimte en groeien 10 % en 5 %; aan de
   rand zegt de pagina "Verder kan niet"; (4) met een eigen tekst kun je alleen die tekst en de afbeelding
   verplaatsen; (5) 'Per regel anders' werkt op de tekst die op de laptop staat (na Tonen), niet op wat je nog
   typt, en de grootte stapt door 50, 60, 75, 100, 125, 150, 200 en 250 %; (6) een tik op een tegel zet de
   afbeelding meteen op de gekozen laptop, zonder aparte knop Tonen; (7) Terug naar standaard zet bij de eigen
   tekst plek, grootte en links / midden / rechts terug, de kleur, de letter en de opmaak per regel blijven;
   (8) de regel "Past zo groot niet: de laptop toont hem op N %" komt pas als de laptop de tekst op die grootte
   getekend heeft. **Voor wie verder bouwt**: de miniatuur is één plaatje dat de pagina vasthoudt en na elke
   verversing terugzet (`plaatsMini`), anders knippert het bij elke klik; het veld om een bestand te kiezen staat
   buiten de stukken die opnieuw getekend worden. **Getest** zoals hierboven, met nep-laptops die nu ook de
   afbeelding bij het paneel ophalen en een miniatuur met vakken terugsturen (nagetekend met PHP, niet de echte
   speler): PNG met doorzichtigheid, JPG en WebP, een bestandsnaam met `<`, `&` en `"`, te groot, geen plaatje,
   een plaatje dat de laptop niet kan lezen, uit de lijst halen terwijl hij aan staat, alle knoppen en grenzen
   van Plek en grootte, zes snelle klikken (één opdracht met de goede som), de opmaak per regel met een lege
   regel ertussen, een oude speler, en de breedtes 1280, 800, 375 en 278. **Niet getest**: de hosting, de echte
   laptops (de echte miniatuur en vakken van de speler), een echte telefoon of tablet, Safari, en het venster
   van de computer om een bestand te kiezen (het bestand is door een script in het veld gezet). Naar de hosting
   moet hiervoor alleen `beheer_gui.php`. Hierna te bouwen, in de volgorde die hij kiest: Lichtkranten,
   Programmascherm & iPads, Uitgelicht maken, de echte opdrachten voor Simpel.
   **De lichtkranten staan erin, met Automatisch** (13 december). Na "Laptops afmaken" koos de eigenaar
   "Lichtkranten". Voor de bouw beantwoordde hij vier vragen over Automatisch (hoofdstuk 8). In `beheer_gui.php`
   is het tabblad Lichtkranten nu echt: bovenaan de zes lichtkranten met **het gifje zelf** (rood op zwart),
   daaronder vier onderdelen. *Tekst*: het vinkje Automatisch met "Films vanaf" (− en +), de zes invulregels
   met erachter de lampjes van de 264 en bij Automatisch een knopje auto of zelf, een kruisje per regel, de
   aanvulknop "Films vanaf 19:00 → 1 tot 6", Alles leegmaken, en de films van vandaag en morgen met knopjes 1
   tot 6 en een zoekvak. *Letter*: de tien lettertypes en de grootte. *Beweging*: het logo. *Gifje*: de vaste
   maten en het adres. In Simpel is de tegel Lichtkranten echt (met het gifje erin); in het vak staan
   Automatisch, "Films van vanavond erop", Alles leegmaken en het logo. Het venster "Zo goedkeuren" komt bij
   alles wat je zelf doet en niet past. **Veranderd**: `beheer_gui.php`, `lib.php` (Automatisch), `api.php`
   (de velden `auto`, `vanaf`, `zelf`, `kan_auto`) en `lichtkrant_gif.php` (roept Automatisch aan voor het
   tekent, en zegt dat in een kopregel); `index.php`, `lichtkrant.php` en `lichtkrant_raw.php` niet. **Keuzes
   van Claude, nog niet door hem beoordeeld** (de hele lijst staat in `todo.md`, deel 0): hoe Automatisch de
   lichtkranten verdeelt en wat 'zelf' betekent (hoofdstuk 8); typen, het kruisje of een film erop tikken
   maakt een automatische lichtkrant 'zelf', een tik op het knopje geeft hem terug; de aanvulknop maakt met
   Automatisch aan alles weer automatisch (staat er eigen tekst, dan vraagt hij het eerst) en zet met
   Automatisch uit de films er één keer op; Alles leegmaken zet Automatisch uit; kleiner maken vraagt nooit om
   goedkeuring, groter wel; het logo heet Geen logo / Glijdt voorbij / Verschijnt en verdwijnt; het oude paneel
   blijft bruikbaar terwijl Automatisch aan staat (typen of het kruisje daar maakt de lichtkrant 'zelf', een
   film toekennen op een automatische lichtkrant blijft niet staan). **Getest** met een proefpaneel en het
   echte programma van lab-1.nl van die dag (elke knop, het venster, vreemde tekens, zoeken, de vier
   onderdelen, Simpel), de server los met een nagemaakte klok (overdag, 's nachts, 06:00, een dag zonder
   films, een film na middernacht), oud en nieuw door elkaar (oude `api.php` en `lib.php`, een oud gifje, het
   oude paneel), en de breedtes 1280, 800, 375 en 278. **Niet getest**: de hosting, de echte lichtkranten, een
   echte nacht, een echte telefoon of tablet, Safari, en of het programma dat het gifje ophaalt last heeft van
   het wachten (het gifje haalt nu hooguit eens per tien minuten eerst het filmprogramma op; is lab-1.nl
   traag, dan duurt dat tot 5 seconden). Naar de hosting: de vier bestanden hierboven; Automatisch staat uit
   tot hij het vinkje zet. Open bij hem: of de kopieerregel en de kale regel weg mogen, en of de ruimte
   tussen tijd en titel in lampjes moet (nu 5 spaties). Hierna te bouwen: Programmascherm & iPads (met
   verdieping 3), Uitgelicht maken, de echte opdrachten voor Simpel.
   **Het programmascherm staat erin, met verdieping 3** (13 december). Na de lichtkranten koos de eigenaar
   "Programmascherm". In `beheer_gui.php` is het tabblad Programmascherm & iPads nu echt: bovenaan "Lobby
   openen" en "Verdieping 3 openen", en drie onderdelen. *Weergave*: welke films opvallen (De volgende, Hele
   avond, Alles gelijk), het effect en de afgelopen films, voor alle schermen samen. *Achtergrond*: "Welk
   scherm?" (Lobby en iPads, of Verdieping 3), dan een video uit de map lobby-video (met een plaatje) of een
   effen kleur. *Plek en grootte*: "Welk scherm?" (Lobby,
   Verdieping 3, de vier iPads), "Wat verplaats je?" (Geheel, Video, Klok, Titel, Lijst; bij een iPad Cijfer),
   het echte scherm als miniatuur met vakken, pijltjes en Grootte.
   In Simpel zijn de tegels Lobby en Verdieping 3 echt. **Veranderd**: `beheer_gui.php` en `api.php` in de
   PHP-map, en in `__LAB1/lobby-video`: `config.php` en `index.php` (een kopie
   van voor de wijziging staat in `__LAB1/lobby-video_kopie_13dec/`; `config.json` is niet aangeraakt).
   `index.php` van het paneel niet. De keuzes van Claude staan in hoofdstuk 8 en in `todo.md`, deel 0.
   **Getest** met het proefpaneel en een proefkopie van lobby-video: de lobby en de iPads geven dezelfde
   pagina als ervoor (met `diff` vergeleken), de achtergrond per scherm, plek en grootte op drie schermen,
   Simpel, oud en nieuw door elkaar (ook lobby-video met maar een deel van de bestanden), en de breedtes
   1280, 800, 375 en 300. **Niet getest**: de hosting, de echte schermen, een staand scherm, Safari en een
   echte iPad. Naar de hosting: `beheer_gui.php` en `api.php` in `/lab-1/laptops/`, en `config.php` en
   `index.php` in `/lab-1/lobby-video/` (let op: twee verschillende `config.php`). Het scherm op verdieping 3
   blijft `https://0111.nl/lab-1/lobby-video/` openen; het scherm in de lobby moet
   `https://0111.nl/lab-1/lobby-video/?scherm=lobby` openen. Het scherm op verdieping 3 is
   liggend (zijn antwoord van 13 december); of de maat klopt zie je als het hangt. Hierna te bouwen:
   Uitgelicht maken en de echte opdrachten
   voor Simpel. Het nieuwe paneel kan nu alles wat het oude kan, behalve de kopieerregel van de lichtkranten;
   of het oude paneel weg mag is aan hem, niet voorstellen te doen zonder dat hij erom vraagt.
   **Opdrachten voor Simpel: "bijna niks doen"** (13 december). Na het programmascherm koos hij "Opdrachten
   Simpel". Claude vroeg welke opdrachten er moesten komen (vier voorstellen voor de hoeken, drie voor de
   lichtkranten of alles tegelijk, en voor welke laptops ze gelden). Op alle drie de vragen antwoordde hij:
   "bijna niks doen". **Er is dus niets gebouwd en niets veranderd**: de drie voorbeelden (Films in de hoeken,
   Haardvuur in de hoeken, Vroeg Pieken uitlichten) staan er nog en werken, op elke laptop die online is. Wat
   hij er precies mee bedoelde is niet nagevraagd (uitleg van Claude: nu niets verzinnen). Leg hem niet
   opnieuw een lijst met bedachte opdrachten voor en bouw geen onderbouw voor opdrachten die er nog niet zijn.
   (Sinds 16 december is Simpel leeg en bestaat `OPDRACHTEN` niet meer, zie hoofdstuk 8.)
   Noemt hij zelf een opdracht, zet die dan in `OPDRACHTEN` bovenin het script van `beheer_gui.php`: een
   opdracht voor de laptops is daar één regel. Een opdracht voor de lichtkranten of het programmascherm kan de
   lijst nu nog niet (hij stuurt alleen opdrachten naar laptops); bouw dat pas als hij er zo een vraagt.
   **Het oude paneel nagekeken** (13 december, op zijn vraag "werkt de oude gui index.php ook dan nog steeds
   goed?"). Met alle bestanden van die dag (`api.php`, `lib.php`, het gifje, de nieuwe lobby-video) zijn in een
   proefpaneel de drie tabbladen van `index.php` doorlopen: Laptops (tekst aan, modus, afgelopen films, een
   film, volgende, +30 s, eigen tekst, uitlijnen en standaard, spotlight), Lobbyscherm & iPads (modus, effect,
   filmgeschiedenis, andere video, kleur, en uitlijnen met de miniatuur op de lobby, verdieping 3, iPad zaal 2
   en iPad zaal 4 & 5) en Lichtkranten (typen, een film erop, een tweede, een derde geweigerd, eraf, Volgende 6
   films met het venster, lettertype, grootte, animatie, tekens per rij, het kruisje, alles leeg). Alles
   werkte, zonder foutmeldingen in de console. Wat er in het oude paneel anders is dan voor 13 december:
   Verdieping 3 staat vanzelf in de lijst met schermen bij Uitlijnen; de knop "Kopieerregel ↗" wijst naar een
   pagina die weg is; en staat Automatisch aan (dat kan alleen in het nieuwe paneel), dan blijft een film die
   je in het oude paneel op een automatische lichtkrant zet niet staan. Niet getest: de hosting.

## 11. Dit bestand bijhouden

Werk dit bestand bij in dezelfde beurt als de wijziging: nieuw gedrag in hoofdstuk 3, een nieuw
veld in hoofdstuk 4, een besluit van de eigenaar in hoofdstuk 8 met de reden erbij, een opgelost
punt weg uit hoofdstuk 10. Schrijf op wat een ander niet uit de code kan halen: wat de eigenaar
wilde, wat is afgewezen en waarom. Zet er geen wachtwoorden of sleutels in.

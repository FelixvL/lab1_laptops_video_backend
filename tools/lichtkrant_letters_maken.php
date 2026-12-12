<?php
/**
 * Maakt lichtkrant_letters.php voor het paneel: de lettertypes van de lichtkranten, omgezet naar lampjes,
 * in elke grootte die je in het paneel met − en + kunt kiezen.
 *
 *   php tools/lichtkrant_letters_maken.php <pad naar lichtkrant_letters.php> [batavia=<pad naar het .ttf-bestand>]
 *
 * Het paneel tekent het gifje van de lichtkranten zelf, zonder lettertypebestanden en zonder GD. Daarom staat
 * elk lettertype daar als tabel: per grootte en per teken de lampjes. Een lichtkrant is 11 rijen hoog; de
 * grootte is de hoogte van een hoofdletter in lampjes (11 = de hele hoogte, tot 7). Een kleinere letter staat
 * in het midden van de hoogte; is er een rij over, dan komt die onder de regel (ruimte voor een staart).
 *
 * Waar de tabellen vandaan komen:
 *  - De echte lettertypes (Arial, Verdana, …) tekent dit script hier op de ontwikkelcomputer met de
 *    GD-uitbreiding van PHP (met FreeType), zonder grijstinten, op de grootte waarbij een hoofdletter precies
 *    zoveel rijen hoog is. Wat boven of onder de 11 rijen uitsteekt (een accent op een hoofdletter, een staart)
 *    wordt erin gedrukt: er gaat steeds een rij uit waar het teken het langst hetzelfde blijft.
 *  - De eigen puntjesletter is met de hand getekend, in drie maten: 6 bij 11 (staat in lichtkrant_gif.php zelf),
 *    5 bij 9 (hieronder: PUNTJES_9) en 4 bij 7 (de allereerste letter van de lichtkranten: KLEIN_LETTER). Voor
 *    die letter doen − en + dus stappen van twee: 11, 9, 7.
 *  - Een lettertype waarvan het bestand hier niet staat, houdt de tabellen die al in het uitvoerbestand
 *    stonden. Zo raakt Batavia niet weg als je zonder dat bestand opnieuw draait (het zit niet in git: het is
 *    van Kong Font en de gratis versie is alleen voor privégebruik). Bestaat er van zo'n lettertype alleen de
 *    grootte 11, dan maakt het script de kleinere maten daarvan door rijen en kolommen weg te halen; dat is
 *    minder mooi dan opnieuw tekenen.
 *
 * Bekijk het resultaat altijd vergroot (elke lamp een blokje) voor je het uploadt.
 */

if (PHP_SAPI !== 'cli') {
    exit;
}
if (!function_exists('imagettftext')) {
    fwrite(STDERR, "PHP heeft hier geen GD met FreeType: daarmee worden de letters getekend.\n");
    exit(1);
}
$opties = [];
foreach (array_slice($argv, 2) as $o) {
    [$k, $v] = array_pad(explode('=', $o, 2), 2, '');
    $opties[$k] = $v;
}
$uit = $argv[1] ?? '';
if ($uit === '') {
    fwrite(STDERR, "Gebruik: php tools/lichtkrant_letters_maken.php <pad naar lichtkrant_letters.php> [batavia=<bestand.ttf>]\n");
    exit(1);
}

const HOOG = 11;                    // rijen lampjes van een lichtkrant
const MATEN = [11, 10, 9, 8];       // de groottes van een lettertype waar niets anders bij staat: zo hoog is een hoofdletter
const VEL = 64;                     // het tekenvel waarop één teken wordt getekend
const VEL_X = 20;                   // daar begint het teken
const VEL_Y = 40;                   // de basislijn

/** Zoveel rijen blijven er boven een hoofdletter van $h hoog vrij (de rest van de ruimte komt eronder). */
function boven(int $h): int
{
    return intdiv(HOOG - $h, 2);
}

$mac = '/System/Library/Fonts/Supplemental/';
$eigen = __DIR__ . '/../fonts/';
/* De lettertypes, in de volgorde van de knoppen in het paneel (de eerste knop is de eigen puntjesletter).
 *   ruimte  lampjes tussen twee tekens (standaard 1; een vette letter leest op de grootste maten beter met 2):
 *           één getal, of per grootte
 *   spatie  breedte van een spatie (standaard: zoals het lettertype hem opgeeft, minstens 3; klein: minstens 2)
 *   staart  zoveel rijen mag een kleine letter met een staart boven de andere kleine letters uitkomen
 *   staarten  hetzelfde, voor één letter apart (een g met twee buiken lijkt platgedrukt op een s)
 *   maten   de groottes die van dit lettertype goed uitkomen (standaard MATEN). Vergroot bekeken (11 december):
 *           Bebas Neue vet en Arial smal lopen onder de 9 dicht (een M wordt een blok), Bebas Neue, Times en Comic
 *           Sans zijn op 7 niet meer te lezen; Arial, Arial vet en Verdana blijven tot 7 goed
 *   proef   het bestand is een proefversie waarin tekens zijn vervangen door een waarschuwing: die tekens
 *           (vier of meer die er precies hetzelfde uitzien) tellen als ontbrekend
 *   vul     ontbrekende tekens komen uit dit andere lettertype; 'ook' zijn tekens die daar altijd vandaan komen */
$letters = [
    'bebas'     => ['naam' => 'Bebas Neue', 'bestand' => $eigen . 'BebasNeue-Regular.ttf'],
    'bebasvet'  => ['naam' => 'Bebas Neue vet', 'bestand' => $eigen . 'BebasNeue-Bold.ttf', 'ruimte' => [11 => 2, 10 => 2], 'maten' => [11, 10, 9]],
    'arial'     => ['naam' => 'Arial', 'bestand' => $mac . 'Arial.ttf', 'maten' => [11, 10, 9, 8, 7]],
    'arialvet'  => ['naam' => 'Arial vet', 'bestand' => $mac . 'Arial Bold.ttf', 'maten' => [11, 10, 9, 8, 7]],
    'arialsmal' => ['naam' => 'Arial smal', 'bestand' => $mac . 'Arial Narrow.ttf', 'maten' => [11, 10, 9]],
    'verdana'   => ['naam' => 'Verdana', 'bestand' => $mac . 'Verdana.ttf', 'maten' => [11, 10, 9, 8, 7]],
    'times'     => ['naam' => 'Times New Roman', 'bestand' => $mac . 'Times New Roman.ttf', 'staarten' => ['g' => 2]],
    'comic'     => ['naam' => 'Comic Sans', 'bestand' => $mac . 'Comic Sans MS.ttf'],
    'batavia'   => ['naam' => 'Batavia', 'bestand' => $opties['batavia'] ?? '', 'staart' => 1, 'staarten' => ['g' => 2],
                    'spatie' => 4, 'proef' => true, 'vul' => 'arialvet', 'ook' => ':;', 'maten' => [11, 10, 9, 8]],
];
const TEKENS = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~'
    . '€ßøØłŁı°·×¡¿«»–…áéíóúýńśźćÁÉÍÓÚÝŃŚŹĆàèìòùÀÈÌÒÙâêîôûÂÊÎÔÛčšžěřňČŠŽĚŘŇãñõőűÃÑÕŐŰğăĞĂäëöüÿÄËÖÜŸïÏåůÅŮ'
    . 'āēīōūĀĒĪŌŪżėŻİĖçşţÇŞŢąęĄĘæÆœŒ';

/* ── De kleine puntjesletter: 4 bij 7, de allereerste letter van de lichtkranten ──────────────────────────────
 * Per teken 7 rijen van boven naar beneden, en als het een staart heeft nog 2 eronder. Elke rij is één
 * hex-cijfer voor 4 lampjes: 8 = links, 4, 2, 1 = rechts. Op de lichtkrant: 2 rijen erboven (voor een accent),
 * 7 rijen letter, 2 eronder (voor een staart). */
const KLEIN_LETTER = [
    ' ' => '0000000', '!' => '4444404', '"' => 'AA00000', '#' => '0AFAFA0', '$' => '47C65E4',
    '%' => '9122489', '&' => '4AA4BA5', "'" => '4400000', '(' => '2444442', ')' => '4222224',
    '*' => '0A4A000', '+' => '004E400', ',' => '000000480', '-' => '000E000', '.' => '0000004',
    '/' => '1122448', ':' => '0040400', ';' => '004000480', '<' => '0248420', '=' => '00F0F00',
    '>' => '0842480', '?' => '6912202', '@' => '69BBB87', '[' => '6444446', '\\' => '8844221',
    ']' => '6222226', '^' => '4A00000', '_' => '0000000F0', '`' => '4200000', '{' => '6448446',
    '|' => '4444444', '}' => '6221226', '~' => '0005A00',

    '0' => '6999996', '1' => '2622227', '2' => '691248F', '3' => '6916196', '4' => '26AAF22',
    '5' => 'F8E1196', '6' => '688E996', '7' => 'F122444', '8' => '6996996', '9' => '6997116',

    'A' => '699F999', 'B' => 'E99E99E', 'C' => '6988896', 'D' => 'E99999E', 'E' => 'F88E88F',
    'F' => 'F88E888', 'G' => '698B997', 'H' => '999F999', 'I' => 'E44444E', 'J' => '1111196',
    'K' => '9AC8CA9', 'L' => '888888F', 'M' => '9FF9999', 'N' => '9DDBB99', 'O' => '6999996',
    'P' => 'E99E888', 'Q' => '699999610', 'R' => 'E99EA99', 'S' => '788611E', 'T' => 'E444444',
    'U' => '9999996', 'V' => 'AAAAA44', 'W' => '9999FF9', 'X' => '9966699', 'Y' => 'AAA4444',
    'Z' => 'F12248F',

    'a' => '0061797', 'b' => '88E999E', 'c' => '0078887', 'd' => '1179997', 'e' => '0069F87',
    'f' => '34E4444', 'g' => '007999716', 'h' => '88E9999', 'i' => '40C444E', 'j' => '2062222A4',
    'k' => '889ACA9', 'l' => 'C44444E', 'm' => '009FF99', 'n' => '00E9999', 'o' => '0069996',
    'p' => '00E999E88', 'q' => '007999711', 'r' => '00BC888', 's' => '007861E', 't' => '44E4443',
    'u' => '0099997', 'v' => '00AAA44', 'w' => '0099FF9', 'x' => '0099699', 'y' => '009999716',
    'z' => '00F248F',

    '€' => '34E4E43', 'ß' => '69A99A8', 'ø' => '006B9D6', 'Ø' => '69BBDD6', 'ł' => 'C46C44E',
    'Ł' => '88AC88F', 'ı' => '00C444E', '°' => '4A40000', '·' => '0004000', '×' => '00A4A00',
    '¡' => '4044444', '¿' => '2022496', '«' => '005A500', '»' => '00A5A00', '–' => '000F000',
];
/* Accenten van de kleine letter: twee rijen van 4 lampjes. 'groot' staat boven een hoofdletter (de bovenste twee
 * rijen), 'klein' boven een kleine letter (een rij lager); 'onder' komt in de twee rijen onder de letter.
 * 'tekens': steeds de letter met accent en daarachter de letter zonder. */
const KLEIN_ACCENT = [
    'acuut'   => ['groot' => '24', 'klein' => '24', 'tekens' => 'áaéeíıóoúuýyńnśsźzćcÁAÉEÍIÓOÚUÝYŃNŚSŹZĆC'],
    'grave'   => ['groot' => '42', 'klein' => '42', 'tekens' => 'àaèeìıòoùuÀAÈEÌIÒOÙU'],
    'dakje'   => ['groot' => '4A', 'klein' => '4A', 'tekens' => 'âaêeîıôoûuÂAÊEÎIÔOÛU'],
    'haakje'  => ['groot' => 'A4', 'klein' => 'A4', 'tekens' => 'čcšsžzěeřrňnČCŠSŽZĚEŘRŇN'],
    'tilde'   => ['groot' => '5A', 'klein' => '5A', 'tekens' => 'ãañnõoőoűuÃAÑNÕOŐOŰU'],
    'boogje'  => ['groot' => '96', 'klein' => '96', 'tekens' => 'ğgăaĞGĂA'],
    'trema'   => ['groot' => '90', 'klein' => '09', 'tekens' => 'äaëeöoüuÿyÄAËEÖOÜUŸY'],
    'trema_i' => ['groot' => 'A0', 'klein' => '0A', 'tekens' => 'ïıÏI'],
    'rondje'  => ['groot' => '69', 'klein' => '66', 'tekens' => 'åaůuÅAŮU'],
    'streep'  => ['groot' => '60', 'klein' => '06', 'tekens' => 'āaēeīıōoūuĀAĒEĪIŌOŪU'],
    'punt'    => ['groot' => '40', 'klein' => '04', 'tekens' => 'żzėeŻZİIĖE'],
    'cedille' => ['onder' => '24', 'tekens' => 'çcşsţtÇCŞSŢT'],
    'ogonek'  => ['onder' => '23', 'tekens' => 'ąaęeĄAĘE'],
];

/* ── De middelste puntjesletter: 5 bij 9, met de hand getekend ───────────────────────────────────────────────
 * Blokken van 11 regels: eerst de tekens, daaronder van elk teken 10 rijen van 5 lampjes (# = aan). De eerste 9
 * rijen zijn de letter (een hoofdletter vult ze alle 9), de 10e is de rij onder de regel, voor een staart. Op de
 * lichtkrant: 1 rij erboven vrij, dan deze 10. Een kleine letter is 6 rijen hoog (rij 4 tot en met 9).
 * Uitgeprobeerd en afgevallen: deze maat uitrekenen uit de grote letter (er een kolom en twee rijen uit halen)
 * gaf kapotte tekens: de K, de 2, de 7 en veel leestekens. */
const PUNTJES_9 = <<<'TXT'
A      B      C      D      E      F      G      H      I      J      K      L      M
..#..  ####.  .###.  ###..  #####  #####  .###.  #...#  .###.  ....#  #...#  #....  #...#
.#.#.  #...#  #...#  #..#.  #....  #....  #...#  #...#  ..#..  ....#  #..#.  #....  ##.##
#...#  #...#  #....  #...#  #....  #....  #....  #...#  ..#..  ....#  #..#.  #....  #.#.#
#...#  #...#  #....  #...#  #....  #....  #....  #...#  ..#..  ....#  #.#..  #....  #.#.#
#...#  ####.  #....  #...#  ####.  ####.  #.###  #####  ..#..  ....#  ##...  #....  #...#
#####  #...#  #....  #...#  #....  #....  #...#  #...#  ..#..  ....#  #.#..  #....  #...#
#...#  #...#  #....  #...#  #....  #....  #...#  #...#  ..#..  #...#  #..#.  #....  #...#
#...#  #...#  #...#  #..#.  #....  #....  #...#  #...#  ..#..  #...#  #..#.  #....  #...#
#...#  ####.  .###.  ###..  #####  #....  .###.  #...#  .###.  .###.  #...#  #####  #...#
.....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....

N      O      P      Q      R      S      T      U      V      W      X      Y      Z
#...#  .###.  ####.  .###.  ####.  .###.  #####  #...#  #...#  #...#  #...#  #...#  #####
##..#  #...#  #...#  #...#  #...#  #...#  ..#..  #...#  #...#  #...#  #...#  #...#  ....#
##..#  #...#  #...#  #...#  #...#  #....  ..#..  #...#  #...#  #...#  .#.#.  .#.#.  ...#.
#.#.#  #...#  #...#  #...#  #...#  #....  ..#..  #...#  #...#  #...#  .#.#.  .#.#.  ...#.
#.#.#  #...#  ####.  #...#  ####.  .###.  ..#..  #...#  .#.#.  #.#.#  ..#..  ..#..  ..#..
#.#.#  #...#  #....  #...#  #.#..  ....#  ..#..  #...#  .#.#.  #.#.#  .#.#.  ..#..  .#...
#..##  #...#  #....  #.#.#  #..#.  ....#  ..#..  #...#  .#.#.  #.#.#  .#.#.  ..#..  .#...
#..##  #...#  #....  #..#.  #...#  #...#  ..#..  #...#  ..#..  ##.##  #...#  ..#..  #....
#...#  .###.  #....  .##.#  #...#  .###.  ..#..  .###.  ..#..  #...#  #...#  ..#..  #####
.....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....

0      1      2      3      4      5      6      7      8      9      a      b      c
.###.  ..#..  .###.  .###.  ...#.  #####  .###.  #####  .###.  .###.  .....  #....  .....
#...#  .##..  #...#  #...#  ..##.  #....  #...#  ....#  #...#  #...#  .....  #....  .....
#...#  #.#..  ....#  ....#  ..##.  #....  #....  ....#  #...#  #...#  .....  #....  .....
#...#  ..#..  ....#  ....#  .#.#.  ####.  #....  ...#.  #...#  #...#  .###.  #.##.  .###.
#...#  ..#..  ...#.  ..##.  .#.#.  ....#  ####.  ...#.  .###.  .####  ....#  ##..#  #...#
#...#  ..#..  ..#..  ....#  #..#.  ....#  #...#  ..#..  #...#  ....#  .####  #...#  #....
#...#  ..#..  .#...  ....#  #####  ....#  #...#  ..#..  #...#  ....#  #...#  #...#  #....
#...#  ..#..  #....  #...#  ...#.  #...#  #...#  .#...  #...#  #...#  #..##  ##..#  #...#
.###.  #####  #####  .###.  ...#.  .###.  .###.  .#...  .###.  .###.  .##.#  #.##.  .###.
.....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....

d      e      f      g      h      i      j      k      l      m      n      o      p
....#  .....  ..##.  .....  #....  .....  .....  #....  .##..  .....  .....  .....  .....
....#  .....  .#...  .....  #....  ..#..  ...#.  #....  ..#..  .....  .....  .....  .....
....#  .....  .#...  .....  #....  .....  .....  #....  ..#..  .....  .....  .....  .....
.##.#  .###.  ####.  .##.#  #.##.  .##..  ..##.  #..#.  ..#..  ##.#.  #.##.  .###.  #.##.
#..##  #...#  .#...  #..##  ##..#  ..#..  ...#.  #.#..  ..#..  #.#.#  ##..#  #...#  ##..#
#...#  #####  .#...  #...#  #...#  ..#..  ...#.  ##...  ..#..  #.#.#  #...#  #...#  #...#
#...#  #....  .#...  #..##  #...#  ..#..  ...#.  #.#..  ..#..  #.#.#  #...#  #...#  ##..#
#..##  #...#  .#...  .##.#  #...#  ..#..  ...#.  #..#.  ..#..  #.#.#  #...#  #...#  #.##.
.##.#  .###.  .#...  ....#  #...#  .###.  #..#.  #...#  .###.  #.#.#  #...#  .###.  #....
.....  .....  .....  .###.  .....  .....  .##..  .....  .....  .....  .....  .....  #....

q      r      s      t      u      v      w      x      y      z      !      "      #
.....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .##..  .#.#.  .....
.....  .....  .....  .#...  .....  .....  .....  .....  .....  .....  .##..  .#.#.  .#.#.
.....  .....  .....  .#...  .....  .....  .....  .....  .....  .....  .##..  .#.#.  .#.#.
.##.#  #.##.  .###.  ####.  #...#  #...#  #.#.#  #...#  #...#  #####  .##..  .....  #####
#..##  ##..#  #...#  .#...  #...#  #...#  #.#.#  .#.#.  #...#  ...#.  .##..  .....  .#.#.
#...#  #....  .##..  .#...  #...#  #...#  #.#.#  ..#..  #...#  ..#..  .##..  .....  #####
#..##  #....  ...#.  .#...  #...#  .#.#.  #.#.#  ..#..  #..##  .#...  .....  .....  .#.#.
.##.#  #....  #...#  .#..#  #..##  .#.#.  #.#.#  .#.#.  .##.#  #....  .##..  .....  .#.#.
....#  #....  .###.  ..##.  .##.#  ..#..  .#.#.  #...#  ....#  #####  .##..  .....  .....
....#  .....  .....  .....  .....  .....  .....  .....  .###.  .....  .....  .....  .....

$      %      &      '      (      )      *      +      ,      -      .      /      :
..#..  ##..#  .##..  ..#..  ...#.  .#...  .....  .....  .....  .....  .....  ....#  .....
.####  ##..#  #..#.  ..#..  ..#..  ..#..  .....  .....  .....  .....  .....  ....#  .....
#.#..  ...#.  #..#.  ..#..  .#...  ...#.  ..#..  ..#..  .....  .....  .....  ...#.  .##..
#.#..  ...#.  #.#..  .....  .#...  ...#.  #.#.#  ..#..  .....  .....  .....  ...#.  .##..
.###.  ..#..  .#...  .....  .#...  ...#.  .###.  #####  .....  .###.  .....  ..#..  .....
..#.#  .#...  #.#.#  .....  .#...  ...#.  #.#.#  ..#..  .....  .....  .....  .#...  .....
..#.#  .#...  #..#.  .....  .#...  ...#.  ..#..  ..#..  .....  .....  .....  .#...  .##..
####.  #..##  #..#.  .....  ..#..  ..#..  .....  .....  .##..  .....  .##..  #....  .##..
..#..  #..##  .##.#  .....  ...#.  .#...  .....  .....  ..#..  .....  .##..  #....  .....
.....  .....  .....  .....  .....  .....  .....  .....  .#...  .....  .....  .....  .....

;      <      =      >      ?      @      [      \      ]      ^      _      `      {
.....  .....  .....  .....  .###.  .###.  .###.  #....  .###.  ..#..  .....  .#...  ..##.
.....  ...#.  .....  .#...  #...#  #...#  .#...  #....  ...#.  .#.#.  .....  ..#..  .#...
.##..  ..#..  .....  ..#..  ....#  #.###  .#...  .#...  ...#.  #...#  .....  .....  .#...
.##..  .#...  #####  ...#.  ....#  #.#.#  .#...  .#...  ...#.  .....  .....  .....  .#...
.....  #....  .....  ....#  ...#.  #.#.#  .#...  ..#..  ...#.  .....  .....  .....  #....
.....  .#...  #####  ...#.  ..#..  #.###  .#...  ...#.  ...#.  .....  .....  .....  .#...
.##..  ..#..  .....  ..#..  ..#..  #....  .#...  ...#.  ...#.  .....  .....  .....  .#...
..#..  ...#.  .....  .#...  .....  #...#  .#...  ....#  ...#.  .....  .....  .....  .#...
.#...  .....  .....  .....  ..#..  .###.  .###.  ....#  .###.  .....  .....  .....  ..##.
.....  .....  .....  .....  .....  .....  .....  .....  .....  .....  #####  .....  .....

|      }      ~      €      ß      ø      Ø      ł      Ł      ı      °      ·      ×
..#..  .##..  .....  ..###  .##..  .....  .###.  .##..  .#...  .....  .##..  .....  .....
..#..  ...#.  .....  .#...  #..#.  .....  #...#  ..#..  .#...  .....  #..#.  .....  .....
..#..  ...#.  .....  .#...  #..#.  .....  #..##  ..#..  .#...  .....  #..#.  .....  #...#
..#..  ...#.  .#...  ####.  #..#.  .###.  #..##  ..#.#  .#.#.  .##..  .##..  .##..  .#.#.
..#..  ....#  #.#.#  .#...  #.#..  #..##  #.#.#  ..##.  .##..  ..#..  .....  .##..  ..#..
..#..  ...#.  ...#.  ####.  #..#.  #.#.#  ##..#  .##..  ##...  ..#..  .....  .....  .#.#.
..#..  ...#.  .....  .#...  #...#  #.#.#  ##..#  #.#..  .#...  ..#..  .....  .....  #...#
..#..  ...#.  .....  .#...  #...#  ##..#  #...#  ..#..  .#...  ..#..  .....  .....  .....
..#..  .##..  .....  ..###  #.##.  .###.  .###.  .###.  .####  .###.  .....  .....  .....
.....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....  .....

¡      ¿      «      »      –      …
.##..  ..#..  .....  .....  .....  .....
.##..  .....  .....  .....  .....  .....
.....  ..#..  ..#.#  #.#..  .....  .....
.##..  ..#..  .#.#.  .#.#.  .....  .....
.##..  .#...  #.#..  ..#.#  #####  .....
.##..  #....  .#.#.  .#.#.  .....  .....
.##..  #....  ..#.#  #.#..  .....  .....
.##..  #...#  .....  .....  .....  #.#.#
.##..  .###.  .....  .....  .....  #.#.#
.....  .....  .....  .....  .....  .....
TXT;
/* Accenten van de middelste letter: twee rijen van 5 lampjes. Welke letters: zie 'tekens' in KLEIN_ACCENT. Boven
 * een kleine letter komt het accent in rij 1 en 2 (rij 3 blijft leeg). Een hoofdletter wordt er 7 rijen hoog voor
 * (rij 3 tot en met 9) met het accent in rij 0 en 1. Een cedille of ogonek komt in rij 9 en 10; de letter eindigt
 * dan een rij hoger. */
const PUNTJES_9_ACCENT = [
    'acuut'   => ['...#.', '..#..'], 'grave'   => ['.#...', '..#..'], 'dakje'  => ['..#..', '.#.#.'],
    'haakje'  => ['.#.#.', '..#..'], 'tilde'   => ['.##.#', '#..#.'], 'boogje' => ['#...#', '.###.'],
    'trema'   => ['.#.#.', '.#.#.'], 'trema_i' => ['.#.#.', '.#.#.'], 'rondje' => ['.##..', '.##..'],
    'streep'  => ['.....', '.###.'], 'punt'    => ['..#..', '..#..'],
    'cedille' => ['..#..', '.#...'], 'ogonek'  => ['...#.', '...##'],
];

function tekens_van(string $s): array
{
    return preg_split('//u', $s, -1, PREG_SPLIT_NO_EMPTY);
}

/** Eén teken tekenen, zonder grijstinten. Antwoord: [rijen (rij van het vel => reeks '0' en '1'), boven, onder,
 *  links, rechts]; een leeg teken geeft [[], 0, 0, 0, -1].
 *  $herstel: op kleine maten laat de tekenaar dunne lijnen en puntjes vallen (van 21:15 bleef 21.15 over, een 2
 *  miste zijn schuine streep). Dan wordt het teken ook mét grijstinten getekend: 1 = een lege rij midden in een
 *  teken dichten (dicht()), 2 = ook wat helemaal ontbreekt terugzetten als een lijn van één lampje dik (herstel()). */
function teken(string $bestand, float $pt, string $t, int $herstel = 0): array
{
    $im = imagecreate(VEL, VEL);
    imagecolorallocate($im, 255, 255, 255);
    $zwart = imagecolorallocate($im, 0, 0, 0);
    @imagettftext($im, $pt, 0, VEL_X, VEL_Y, -$zwart, $bestand, $t);        // een negatieve kleur: geen grijstinten
    $aan = [];
    for ($y = 0; $y < VEL; $y++) {
        $aan[$y] = '';
        for ($x = 0; $x < VEL; $x++) {
            $aan[$y] .= imagecolorat($im, $x, $y) ? '1' : '0';
        }
    }
    if ($herstel) {
        $grijs = imagecreatetruecolor(VEL, VEL);
        imagefill($grijs, 0, 0, 0xFFFFFF);
        @imagettftext($grijs, $pt, 0, VEL_X, VEL_Y, 0x000000, $bestand, $t);
        $dek = [];
        for ($y = 0; $y < VEL; $y++) {
            for ($x = 0; $x < VEL; $x++) {
                $dek[$y][$x] = 255 - ((imagecolorat($grijs, $x, $y) >> 16) & 255);        // 0 = leeg, 255 = helemaal gevuld
            }
        }
        if ($herstel > 1) {
            $aan = herstel($aan, $dek);
        }
        if (strpos(UIT_EEN_STUK, $t) !== false) {
            $aan = dicht($aan, $dek);
        }
    }
    $rijen = [];
    $links = VEL;
    $rechts = -1;
    foreach ($aan as $y => $s) {
        $a = strpos($s, '1');
        if ($a !== false) {
            $rijen[$y] = $s;
            $links = min($links, $a);
            $rechts = max($rechts, strrpos($s, '1'));
        }
    }
    if (!$rijen) {
        return [[], 0, 0, 0, -1];
    }
    $ys = array_keys($rijen);
    return [$rijen, min($ys), max($ys), $links, $rechts];
}

/** Wat de tekenaar zonder grijstinten liet vallen terugzetten. $aan: het teken zonder grijstinten (per rij een
 *  reeks '0' en '1'), $dek: hoeveel van elk lampje gevuld is volgens de tekening met grijstinten (0..255).
 *  Een lampje dat voor minstens LAAG gevuld is, uit staat en geen buur heeft die aan staat, is een stuk dat
 *  helemaal weggevallen is: daar gaat het meest gevulde lampje aan. Van daaruit groeit de lijn verder langs
 *  lampjes die ook genoeg gevuld zijn, zolang hij één lampje dik blijft (nooit een blokje van 2 bij 2). Een
 *  zachte rand van een lijn die er wel staat heeft altijd een buur die aan is, en blijft dus uit. */
function herstel(array $aan, array $dek): array
{
    $laag = 80;                                             // zoveel van de 255 moet een lampje minstens gevuld zijn
    $op = fn(int $x, int $y): bool => $x >= 0 && $y >= 0 && $x < VEL && $y < VEL && $aan[$y][$x] === '1';
    $los = fn(int $x, int $y): bool => !$op($x - 1, $y) && !$op($x + 1, $y) && !$op($x, $y - 1) && !$op($x, $y + 1);
    $blok = function (int $x, int $y) use (&$op): bool {    // zou dit lampje een blokje van 2 bij 2 maken?
        foreach ([[-1, -1], [1, -1], [-1, 1], [1, 1]] as [$dx, $dy]) {
            if ($op($x + $dx, $y) && $op($x, $y + $dy) && $op($x + $dx, $y + $dy)) {
                return true;
            }
        }
        return false;
    };
    $kandidaten = [];
    for ($y = 0; $y < VEL; $y++) {
        for ($x = 0; $x < VEL; $x++) {
            if ($dek[$y][$x] >= $laag && $aan[$y][$x] === '0') {
                $kandidaten[] = [$dek[$y][$x], $x, $y];
            }
        }
    }
    rsort($kandidaten);                                     // de meest gevulde eerst
    $nieuw = [];
    foreach ($kandidaten as [, $x, $y]) {
        if ($aan[$y][$x] === '1' || !$los($x, $y)) {
            continue;
        }
        $aan[$y][$x] = '1';                                 // een weggevallen stuk: hier begint het
        $rij = [[$x, $y]];
        while ($rij) {
            [$px, $py] = array_shift($rij);
            $buren = [];
            foreach ([[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]] as [$dx, $dy]) {
                $qx = $px + $dx;
                $qy = $py + $dy;
                if ($qx >= 0 && $qy >= 0 && $qx < VEL && $qy < VEL && $aan[$qy][$qx] === '0' && $dek[$qy][$qx] >= $laag) {
                    $buren[] = [$dek[$qy][$qx], $qx, $qy, $dx !== 0 && $dy !== 0];
                }
            }
            rsort($buren);
            foreach ($buren as [, $qx, $qy, $schuin]) {
                if ($aan[$qy][$qx] === '1' || $blok($qx, $qy)) {
                    continue;
                }
                // schuin verder alleen als er recht ernaast niets aan staat (anders wordt de lijn een trapje van 2 dik)
                if ($schuin && ($op($qx, $py) || $op($px, $qy))) {
                    continue;
                }
                // niet tegen een lijn aan groeien die er al stond: dat is zijn zachte rand
                $tegen = 0;
                foreach ([[1, 0], [-1, 0], [0, 1], [0, -1]] as [$dx, $dy]) {
                    if ($op($qx + $dx, $qy + $dy) && !isset($nieuw[($qy + $dy) * VEL + $qx + $dx]) && !($qx + $dx === $px && $qy + $dy === $py)) {
                        $tegen++;
                    }
                }
                $aan[$qy][$qx] = '1';
                $nieuw[$qy * VEL + $qx] = true;
                if ($tegen === 0) {
                    $rij[] = [$qx, $qy];                    // raakt de lijn bestaand werk, dan stopt hij daar
                }
            }
        }
        $nieuw[$y * VEL + $x] = true;
    }
    return $aan;
}

/** Tekens uit één stuk: daar hoort geen lege rij in. (Een i, een dubbele punt of een letter met een accent
 *  bestaat uit losse delen boven elkaar: die staan er dus niet bij.) */
const UIT_EEN_STUK = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghklmnopqrstuvwxyz/\\()<>[]{}&@$#,ßøØ€łŁ';

/** Een lege rij midden in een teken dichten: daar liep een dunne schuine streep (van een 2, een 7, een y) die de
 *  tekenaar liet vallen omdat hij over twee lampjes verdeeld was. Het meest gevulde lampje van die rij gaat aan.
 *  Alleen voor letters en cijfers uit één stuk (UIT_EEN_STUK), en alleen als er in die rij echt iets stond. */
function dicht(array $aan, array $dek): array
{
    $vol = array_keys(array_filter($aan, fn($s) => strpos($s, '1') !== false));
    if (count($vol) < 2) {
        return $aan;
    }
    $links = VEL;
    $rechts = -1;
    foreach ($vol as $y) {
        $links = min($links, strpos($aan[$y], '1'));
        $rechts = max($rechts, strrpos($aan[$y], '1'));
    }
    for ($y = min($vol) + 1; $y < max($vol); $y++) {
        if (strpos($aan[$y], '1') !== false) {
            continue;
        }
        $best = -1;
        $meest = 40;                                        // minder dan dit (van de 255) is geen streep
        for ($x = $links; $x <= $rechts; $x++) {
            if ($dek[$y][$x] > $meest) {
                $meest = $dek[$y][$x];
                $best = $x;
            }
        }
        if ($best >= 0) {
            $aan[$y][$best] = '1';
        }
    }
    return $aan;
}

/** Heeft het lettertype dit teken niet? Dan tekent het zijn teken voor 'bestaat niet'. Dat vergelijken we op een
 *  grote maat: klein ziet een punt of een streepje er al gauw hetzelfde uit. */
function ontbreekt(string $bestand, string $t): bool
{
    static $geen = [];
    if (!isset($geen[$bestand])) {
        $geen[$bestand] = teken($bestand, 24.0, "\u{0378}")[0];
    }
    $rijen = teken($bestand, 24.0, $t)[0];
    return !$rijen || ($rijen === $geen[$bestand] && $t !== '_');
}

function breedte(string $bestand, float $pt, string $t): float
{
    $b = imagettfbbox($pt, 0, $bestand, $t);
    return $b[2] - $b[0];
}

/** Een teken lager maken: $deel (lijst van rijen, elk een reeks '0' en '1') wordt $n rijen hoog. Er gaat steeds
 *  een rij uit het langste stuk dat hetzelfde blijft; is er zo'n stuk niet meer, dan de rij die het meest op
 *  zijn buur lijkt. */
function druk(array $deel, int $n): array
{
    while (count($deel) > $n) {
        $c = count($deel);
        $weg = -1;
        $lang = 1;
        for ($i = 0; $i < $c; $i = $j + 1) {
            $j = $i;
            while ($j + 1 < $c && $deel[$j + 1] === $deel[$i]) {
                $j++;
            }
            if ($j - $i + 1 > $lang) {
                $lang = $j - $i + 1;
                $weg = $i + intdiv($j - $i, 2);
            }
        }
        if ($weg < 0) {
            $min = PHP_INT_MAX;
            for ($i = 0; $i + 1 < $c; $i++) {
                $anders = strlen(str_replace("\0", '', $deel[$i] ^ $deel[$i + 1]));
                if ($anders < $min) {
                    $min = $anders;
                    $weg = $i + 1 < $c - 1 ? $i + 1 : $i;
                }
            }
            $weg = max(0, $weg);
        }
        array_splice($deel, $weg, 1);
    }
    return $deel;
}

/** Rijen en kolommen omwisselen (rijen van gelijke lengte). */
function kantel(array $rijen): array
{
    $uit = [];
    $b = $rijen ? strlen($rijen[0]) : 0;
    for ($x = 0; $x < $b; $x++) {
        $s = '';
        foreach ($rijen as $r) {
            $s .= $r[$x];
        }
        $uit[] = $s;
    }
    return $uit;
}

/** Een teken smaller maken: zoals druk(), maar dan met kolommen. */
function smal(array $rijen, int $n): array
{
    return $rijen && strlen($rijen[0]) > $n ? kantel(druk(kantel($rijen), $n)) : $rijen;
}

/** Eén echt lettertype omzetten op grootte $h (de hoogte van een hoofdletter).
 *  Antwoord: ['pt', 'ruimte', 'tekens' => [teken => [breedte, [11 rijen als getal]]], 'mist']. */
function zet_om(string $bestand, array $l, int $h): array
{
    $pt = null;
    for ($p = 20.0; $p >= 4.0; $p -= 0.25) {                // de grootste maat waarbij de H precies $h rijen hoog is
        [, $b, $o] = teken($bestand, $p, 'H');
        if ($o - $b + 1 === $h) {
            $pt = $p;
            break;
        }
    }
    if ($pt === null) {
        throw new RuntimeException("geen grootte gevonden waarbij de H $h rijen hoog is");
    }
    $boven = boven($h);
    $basis = $boven + $h - 1;                               // op deze rij staat de onderkant van een hoofdletter
    [, $kap] = teken($bestand, $pt, 'H');                   // de bovenste rij van een hoofdletter op het vel
    [, $x] = teken($bestand, $pt, 'x');
    $xtop = $x - $kap + $boven;                             // op deze rij begint een kleine letter
    $ruimte = is_array($l['ruimte'] ?? 1) ? (int)($l['ruimte'][$h] ?? 1) : (int)($l['ruimte'] ?? 1);
    $staart = (int)($l['staart'] ?? 0);
    $tekens = [];
    $mist = [];
    foreach (tekens_van(TEKENS) as $t) {
        if ($t === ' ') {
            $spatie = (int)round(breedte($bestand, $pt, 'H H') - breedte($bestand, $pt, 'HH'));
            $klein = (int)round(($l['spatie'] ?? 0) * $h / HOOG);
            $tekens[' '] = [isset($l['spatie']) ? max(2, $klein) : max($h >= 10 ? 3 : 2, $spatie), array_fill(0, HOOG, 0)];
            continue;
        }
        [$rijen, $b, $o, $links, $rechts] = teken($bestand, $pt, $t, $h < HOOG ? 2 : 1);   // de volle grootte: alleen gaten dicht
        if (ontbreekt($bestand, $t)) {
            $mist[] = $t;
            continue;
        }
        if (!$rijen) {                                      // bestaat wel, maar is op deze grootte te fijn om te tekenen: één lampje
            $rijen = [VEL_Y - 1 => str_repeat('0', VEL_X) . '1' . str_repeat('0', VEL - VEL_X - 1)];
            [$b, $o, $links, $rechts] = [VEL_Y - 1, VEL_Y - 1, VEL_X, VEL_X];
        }
        $deel = [];
        for ($y = $b; $y <= $o; $y++) {
            $deel[] = substr($rijen[$y] ?? str_repeat('0', VEL), $links, $rechts - $links + 1);
        }
        $top = $b - $kap + $boven;                          // rij op de lichtkrant
        $bodem = $o - $kap + $boven;
        $hg = count($deel);
        if ($top < 0 && $bodem < $basis) {                  // steekt boven uit en komt niet tot de regel: laten zakken
            $zak = min(-$top, $basis - $bodem);
            $top += $zak;
            $bodem += $zak;
        }
        if ($top < 0 || $bodem > HOOG - 1) {
            if ($bodem > HOOG - 1 && $top >= $xtop - 1) {
                // een kleine letter met een staart, of een komma: omhoog, maar niet boven de andere kleine letters uit
                $nt = min($top, max($xtop - ($hg > HOOG - $xtop ? (int)($l['staarten'][$t] ?? $staart) : 0), HOOG - $hg));
            } elseif ($h === HOOG) {
                $nt = max(0, min($top, HOOG - $hg));
            } else {
                $nt = max(0, $top);                         // blijft op zijn plek: alleen wat uitsteekt wordt erin gedrukt
            }
            $nb = min($bodem, HOOG - 1);
            if ($top < 0 && $bodem <= HOOG - 1) {
                $nt = 0;
            }
            $deel = druk($deel, max(1, $nb - $nt + 1));
            $top = $nb - count($deel) + 1;
        }
        $w = $rechts - $links + 1;
        $vol = array_fill(0, HOOG, 0);
        foreach ($deel as $k => $s) {
            $vol[$top + $k] = bindec($s);
        }
        $tekens[$t] = [$w, $vol];
    }
    if (!empty($l['proef'])) {                              // tekens die door een waarschuwing vervangen zijn
        $zelfde = [];
        foreach ($tekens as $t => $g) {
            if ((string)$t !== ' ') {
                $zelfde[json_encode($g)][] = (string)$t;
            }
        }
        foreach ($zelfde as $groep) {
            if (count($groep) >= 4) {
                foreach ($groep as $t) {
                    unset($tekens[$t]);
                    $mist[] = $t;
                }
            }
        }
    }
    return ['pt' => $pt, 'ruimte' => $ruimte, 'tekens' => $tekens, 'mist' => $mist];
}

/** De kleine puntjesletter (4 bij 7): alle tekens, elk [4, [11 rijen als getal]]. */
function puntjes_klein(): array
{
    $samen = [];
    foreach (KLEIN_ACCENT as $accent) {
        $paren = tekens_van($accent['tekens']);
        for ($i = 0; $i + 1 < count($paren); $i += 2) {
            $samen[$paren[$i]] = [$paren[$i + 1], $accent];
        }
    }
    $uit = [];
    foreach (tekens_van(TEKENS) as $t) {
        $basis = $t;
        $accent = null;
        if (isset($samen[$t])) {
            [$basis, $accent] = $samen[$t];
        }
        if ($t === '…') {                                   // drie puntjes passen niet in 4 lampjes: dit teken is 5 breed
            $rijen = array_fill(0, HOOG, 0);
            $rijen[8] = 0b10101;
            $uit[$t] = [5, $rijen];
            continue;
        }
        if (!isset(KLEIN_LETTER[$basis])) {
            continue;                                       // kent de kleine letter niet: dat wordt op de lichtkrant het blokje
        }
        $rijen = array_fill(0, HOOG, 0);
        foreach (str_split(KLEIN_LETTER[$basis]) as $k => $c) {
            $rijen[2 + $k] = hexdec($c);
        }
        if ($accent !== null) {
            if (isset($accent['onder'])) {
                $rijen[9] |= hexdec($accent['onder'][0]);
                $rijen[10] |= hexdec($accent['onder'][1]);
            } else {
                $groot = $basis >= 'A' && $basis <= 'Z';
                $bij = $accent[$groot ? 'groot' : 'klein'];
                $rij = $groot ? 0 : 1;
                $rijen[$rij] |= hexdec($bij[0]);
                $rijen[$rij + 1] |= hexdec($bij[1]);
            }
        }
        $uit[$t] = [4, $rijen];
    }
    return $uit;
}

/** Rijen als getallen ($w lampjes breed) lager maken tot $n rijen, zoals druk(). */
function druk_getallen(array $rijen, int $w, int $n): array
{
    $bits = array_map(fn($r) => str_pad(decbin($r), $w, '0', STR_PAD_LEFT), $rijen);
    return array_map('bindec', druk($bits, $n));
}

/** De middelste puntjesletter (5 bij 9): alle tekens, elk [5, [11 rijen als getal]]. */
function puntjes_midden(): array
{
    $basis = [];                                            // teken => [rij op de lichtkrant (1..10) => getal]
    foreach (preg_split('/\n[ \t]*\n/', trim(PUNTJES_9, "\n")) as $blok) {
        $regels = explode("\n", $blok);
        $tekens = preg_split('/ +/u', trim($regels[0]));
        if (count($regels) !== 11) {
            throw new RuntimeException('PUNTJES_9: een blok heeft geen 11 regels (bij ' . $regels[0] . ')');
        }
        for ($k = 1; $k <= 10; $k++) {
            $cellen = preg_split('/ +/', trim($regels[$k]));
            if (count($cellen) !== count($tekens)) {
                throw new RuntimeException("PUNTJES_9: rij $k heeft niet evenveel vakjes als tekens (bij {$regels[0]})");
            }
            foreach ($tekens as $n => $t) {
                if (!preg_match('/^[#.]{5}$/', $cellen[$n])) {
                    throw new RuntimeException("PUNTJES_9: '$t' rij $k is geen 5 lampjes");
                }
                $basis[$t][$k] = bindec(strtr($cellen[$n], '#.', '10'));
            }
        }
    }
    $samen = [];
    foreach (KLEIN_ACCENT as $naam => $accent) {
        $paren = tekens_van($accent['tekens']);
        for ($i = 0; $i + 1 < count($paren); $i += 2) {
            $samen[$paren[$i]] = [$paren[$i + 1], $naam, isset($accent['onder'])];
        }
    }
    $uit = [];
    foreach (tekens_van(TEKENS) as $t) {
        $rijen = array_fill(0, HOOG, 0);
        if ($t === ' ') {
            $uit[$t] = [5, $rijen];
            continue;
        }
        $z = $t;
        $accent = null;
        if (!isset($basis[$t]) && isset($samen[$t])) {
            [$z, $naam, $onder] = $samen[$t];
            $accent = array_map(fn($a) => bindec(strtr($a, '#.', '10')), PUNTJES_9_ACCENT[$naam]);
        }
        if (!isset($basis[$z])) {
            continue;                                       // kent deze letter niet: dat wordt op de lichtkrant het blokje
        }
        foreach ($basis[$z] as $k => $r) {
            $rijen[$k] = $r;
        }
        if ($accent !== null) {
            $aan = array_keys(array_filter($rijen));
            $eerste = min($aan);
            $laatste = max($aan);
            $deel = array_slice($rijen, $eerste, $laatste - $eerste + 1);
            if ($onder) {
                $deel = druk_getallen($deel, 5, min(count($deel), 8 - $eerste + 1));      // de letter eindigt op rij 8
                $rijen = array_fill(0, HOOG, 0);
                array_splice($rijen, $eerste, count($deel), $deel);
                [$rijen[9], $rijen[10]] = $accent;
            } elseif ($eerste >= 4) {
                [$rijen[1], $rijen[2]] = $accent;           // een kleine letter: het accent erboven, rij 3 blijft leeg
            } else {
                $deel = druk_getallen($deel, 5, min(count($deel), $laatste - 3 + 1));     // een hoofdletter: vanaf rij 3
                $rijen = array_fill(0, HOOG, 0);
                array_splice($rijen, $laatste - count($deel) + 1, count($deel), $deel);
                [$rijen[0], $rijen[1]] = $accent;
            }
        }
        $uit[$t] = [5, $rijen];
    }
    return $uit;
}

/** Een bestaande tabel van grootte 11 kleiner maken (als het lettertypebestand er niet is): elke rij en kolom
 *  van een teken wordt naar verhouding minder. Antwoord: [teken => [breedte, [11 rijen als getal]]]. */
function verklein(array $tekens, int $h): array
{
    $boven = boven($h);
    $uit = [];
    foreach ($tekens as $t => [$w, $rijen]) {
        $nw = max(1, (int)round($w * $h / HOOG));
        if (array_sum($rijen) === 0) {
            $uit[$t] = [max(2, $nw), array_fill(0, HOOG, 0)];
            continue;
        }
        $bits = array_map(fn($r) => str_pad(decbin($r), $w, '0', STR_PAD_LEFT), $rijen);
        $bits = druk(smal($bits, $nw), $h);
        $vol = array_fill(0, HOOG, 0);
        foreach ($bits as $k => $s) {
            $vol[$boven + $k] = bindec($s);
        }
        $uit[$t] = [$nw, $vol];
    }
    return $uit;
}

/** Een tabel uit een bestaand uitvoerbestand terugzetten naar [teken => [breedte, [11 rijen als getal]]]. */
function lees_tabel(array $tekens): array
{
    $uit = [];
    foreach ($tekens as $t => [$w, $hex]) {
        $n = intdiv(strlen($hex), HOOG);
        $rijen = [];
        for ($k = 0; $k < HOOG; $k++) {
            $rijen[] = $n > 0 ? hexdec(substr($hex, $k * $n, $n)) : 0;
        }
        $uit[(string)$t] = [$w, $rijen];
    }
    return $uit;
}

$bestaand = is_file($uit) ? (include $uit) : [];
/* $klaar: id => ['naam', 'maten' => [h => ['ruimte', 'spatie', 'tekens' => [teken => [breedte, [11 rijen]]], 'mist']]] */
$klaar = [];
foreach ($letters as $id => $l) {
    if ($l['bestand'] === '' || !is_file($l['bestand'])) {
        $oud = $bestaand[$id] ?? null;
        $maten = [];
        if (is_array($oud)) {
            $maten = (isset($oud['tekens']) ? [HOOG => $oud] : []) + (is_array($oud['maten'] ?? null) ? $oud['maten'] : []);
        }
        if (!$maten) {
            echo "$id: OVERGESLAGEN, het lettertypebestand staat hier niet" . ($l['bestand'] !== '' ? " ({$l['bestand']})" : '') . "\n";
            continue;
        }
        $klaar[$id] = ['naam' => $oud['naam'], 'maten' => []];
        foreach ($maten as $h => $m) {
            $klaar[$id]['maten'][(int)$h] = ['ruimte' => (int)$m['ruimte'], 'tekens' => lees_tabel($m['tekens']), 'mist' => []];
        }
        $gemaakt = [];
        if (isset($klaar[$id]['maten'][HOOG])) {
            foreach ($klaar[$id]['maten'] as $h => $m) {
                if (!in_array($h, $l['maten'] ?? MATEN, true)) {
                    unset($klaar[$id]['maten'][$h]);        // een maat die niet meer meedoet
                }
            }
            foreach ($l['maten'] ?? MATEN as $h) {
                if ($h !== HOOG && (!isset($klaar[$id]['maten'][$h]) || !empty($maten[$h]['verkleind']))) {
                    $klaar[$id]['maten'][$h] = ['ruimte' => 1, 'tekens' => verklein($klaar[$id]['maten'][HOOG]['tekens'], $h),
                                                'mist' => [], 'verkleind' => true];
                    $gemaakt[] = $h;
                }
            }
        }
        echo "$id: het lettertypebestand staat hier niet; de tabellen die er al waren blijven staan"
            . ($gemaakt ? ' (verkleind van grootte 11: ' . implode(', ', $gemaakt) . ')' : '') . "\n";
        continue;
    }
    $klaar[$id] = ['naam' => $l['naam'], 'maten' => []];
    foreach ($l['maten'] ?? MATEN as $h) {
        try {
            $klaar[$id]['maten'][$h] = zet_om($l['bestand'], $l, $h);
        } catch (Throwable $e) {
            echo "$id, grootte $h: MISLUKT, " . $e->getMessage() . "\n";
            continue;
        }
        $m = $klaar[$id]['maten'][$h];
        printf("%s %d: punt %.2f, %d tekens%s\n", $id, $h, $m['pt'], count($m['tekens']), $m['mist'] ? ', ontbreekt: ' . implode('', $m['mist']) : '');
    }
}
foreach ($letters as $id => $l) {                           // aanvullen uit een ander lettertype, per grootte
    if (!isset($klaar[$id], $l['vul'], $klaar[$l['vul']])) {
        continue;
    }
    foreach ($klaar[$id]['maten'] as $h => $m) {
        $bron = $klaar[$l['vul']]['maten'][$h]['tekens'] ?? null;
        if ($bron === null) {
            continue;
        }
        $over = array_merge($m['mist'], tekens_van($l['ook'] ?? ''));
        if (!empty($m['verkleind'])) {
            // verkleind van grootte 11: wat daar uit het andere lettertype kwam (de cijfers), komt er op deze grootte ook
            // vandaan, echt getekend; een verkleind cijfer is niet te lezen
            $over = [];
            $groot = $klaar[$id]['maten'][HOOG]['tekens'] ?? [];
            foreach ($klaar[$l['vul']]['maten'][HOOG]['tekens'] ?? [] as $t => $g) {
                if ((string)$t !== ' ' && isset($groot[$t]) && $groot[$t] === $g) {
                    $over[] = (string)$t;
                }
            }
        }
        foreach ($over as $t) {
            if (isset($bron[$t])) {
                $klaar[$id]['maten'][$h]['tekens'][$t] = $bron[$t];
            }
        }
    }
}

// de eigen puntjesletter: de grote (6 bij 11) staat in lichtkrant_gif.php zelf, hier de middelste en de kleine
$puntjes = ['naam' => 'Puntjesletter', 'maten' => [
    9 => ['ruimte' => 1, 'tekens' => puntjes_midden(), 'vast' => true],
    7 => ['ruimte' => 1, 'tekens' => puntjes_klein(), 'vast' => true],
]];
krsort($puntjes['maten']);
$klaar = ['lichtkrant' => $puntjes] + $klaar;

$tekst = "<?php\n/**\n * LAB-1 Lobby — de lettertypes van de lichtkranten, als lampjes (voor lichtkrant_gif.php en het paneel).\n"
    . " *\n * Gemaakt met tools/lichtkrant_letters_maken.php (in de repository van de speler); niet met de hand aanpassen.\n"
    . " * Per lettertype: 'naam' (op de knop in het paneel) en de letter op volle grootte (een hoofdletter is 11 lampjes\n"
    . " * hoog, de hele lichtkrant): 'ruimte' (lampjes tussen twee tekens), 'samen' (zoveel lege kolommen of minder\n"
    . " * tussen twee tekens: nog hetzelfde stuk tekst, dus één spatie) en 'tekens':\n"
    . " * teken => [breedte in lampjes, de 11 rijen van boven naar beneden als hex]. Elke rij heeft evenveel\n"
    . " * hex-cijfers (1 per 4 lampjes breedte, naar boven afgerond); het laatste bit is de rechterkolom. Leeg = een\n"
    . " * spatie. Onder 'maten' staat hetzelfde voor de kleinere groottes (de − en + in het paneel): de hoogte van een\n"
    . " * hoofdletter => ['ruimte', 'samen', 'tekens']. 'lichtkrant' is de eigen puntjesletter: zijn volle grootte staat\n"
    . " * in lichtkrant_gif.php zelf, hier alleen de kleinere.\n"
    . " * Batavia is van Kong Font; de gratis versie is alleen voor privégebruik en heeft geen cijfers (die komen\n"
    . " * hier uit Arial vet). Voor gebruik door LAB-1 hoort daar een gekochte licentie bij.\n */\n\nreturn [\n";
$totaal = 0;
$tabel = function (array $m, string $in) use (&$totaal): string {
    $ruimte = (int)$m['ruimte'];
    $spatie = $m['tekens'][' '][0] ?? 3;
    $samen = !empty($m['vast']) ? 2 * ($spatie + $ruimte) : $spatie + 2 * $ruimte;      // vaste breedte: de spatie is een heel teken
    $uit = "'ruimte' => $ruimte, 'samen' => $samen, " . (!empty($m['verkleind']) ? "'verkleind' => true, " : '') . "'tekens' => [\n";
    $regel = '';
    foreach ($m['tekens'] as $t => [$w, $rijen]) {
        if ($w > 35) {
            throw new RuntimeException("teken '$t' is $w lampjes breed: meer dan 35 kan het paneel niet tellen");
        }
        $cijfers = intdiv($w + 3, 4);                       // zoveel hex-cijfers per rij
        $hex = array_sum($rijen) === 0 ? '' : implode('', array_map(fn($r) => sprintf('%0' . $cijfers . 'X', $r), $rijen));
        $stuk = var_export((string)$t, true) . " => [$w, '$hex'], ";
        if (strlen($regel) + strlen($stuk) > 150) {
            $uit .= $in . '    ' . rtrim($regel) . "\n";
            $regel = '';
        }
        $regel .= $stuk;
    }
    $totaal++;
    return $uit . $in . '    ' . rtrim($regel) . "\n" . $in . ']';
};
foreach ($klaar as $id => $f) {
    if (!$f['maten']) {
        continue;
    }
    krsort($f['maten']);
    $tekst .= '    ' . var_export((string)$id, true) . ' => [\'naam\' => ' . var_export($f['naam'], true) . ', ';
    if (isset($f['maten'][HOOG])) {
        $tekst .= $tabel($f['maten'][HOOG], '    ') . ', ';
        unset($f['maten'][HOOG]);
    }
    $tekst .= "'maten' => [\n";
    foreach ($f['maten'] as $h => $m) {
        $tekst .= "        $h => [" . $tabel($m, '        ') . "],\n";
    }
    $tekst .= "    ]],\n";
}
$tekst .= "];\n";
file_put_contents($uit, $tekst);
echo "geschreven: $uit (" . strlen($tekst) . " bytes, " . count($klaar) . " lettertypes, $totaal tabellen)\n";

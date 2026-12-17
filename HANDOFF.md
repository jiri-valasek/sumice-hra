# HANDOFF: mapová data Šumic pro další projekty

Tenhle dokument předává všechno, co jsme se naučili při stavbě hry **Šumice** (3D projížďka po vesnici v prohlížeči),
dalšímu projektu: **retro zombie FPS v Šumicích na enginu Doomu (GZDoom, total conversion .pk3) pro Odroid Go Super s Batocerou**.
Je psaný tak, aby ho pochopil někdo, kdo o projektu nic neví.

- Repozitář: https://github.com/jiri-valasek/sumice-hra (veřejný)
- **Pracovní větev: `prototyp`** (větev `main` obsahuje jen prázdné README)
- Hra běží na GitHub Pages: https://jiri-valasek.github.io/sumice-hra/ (Pages je nastavené na větev `prototyp`)
- Stav k 17. 12. 2026

---

## 1. Shrnutí projektu

### O které Šumice jde

**Šumice, okres Uherské Hradiště, Zlínský kraj** (obec v údolí řeky Olšavy, mezi Uherským Brodem a Bojkovicemi;
nezaměňovat se Šumicemi u Brna). Obec leží podél řeky Olšavy a železniční trati, severní část vsi stoupá
podél potoka Ovčírka k obecním rybníkům.

| Místo | Zeměpisná šířka (N) | Zeměpisná délka (E) | Pozn. |
|---|---|---|---|
| **Střed obce (náves, kostel Narození Panny Marie)** | **49.02855** | **17.72342** | doporučený „střed" |
| Obecní úřad Šumice | 49.02927 | 17.72380 | |
| Uzel `place=village` v OSM | 49.02858 | 17.72205 | |
| Zastávka vlaku Šumice | 49.03002 | 17.72379 | |

Nadmořská výška návsi je zhruba **224 m n. m.**, celé herní území má **213–362 m n. m.** (údolí Olšavy vs. kopce na severu a jihu).

### Ohraničení herního území (bounding box, WGS84)

| | Západ | Východ | Jih | Sever |
|---|---|---|---|---|
| **Herní mapa** | lon **17.700** | lon **17.745** | lat **49.021** | lat **49.0485** |
| Stahování OSM (s okrajem 0,004°) | 17.696 | 17.749 | 49.017 | 49.0525 |
| Stahování výškopisu (s okrajem 0,002°) | 17.698 | 17.747 | 49.019 | 49.0505 |

Herní mapa má **3 287 × 3 058 m**. Zahrnuje celou zástavbu Šumic, pole kolem, údolí Olšavy a na severu
obecní rybníky a louky a les nad nimi (kvůli rodinným loukám). Na jihovýchodě byl výřez záměrně zastaven
před sousedními Nezdenicemi.

### Struktura repozitáře (větev `prototyp`)

```
index.html              stránka hry: menu, HUD, dotyková tlačítka (Three.js z CDN jsDelivr)
src/
  main.js               hlavní smyčka: načtení dat, kamera, HUD, minimapa, nastupování/vystupování
  world.js              stavba světa z dat: terén, malovaný povrch, silnice, budovy, stromy, mosty,
                        voda, koleje, rybníky, hřiště, popisky, srážky (největší soubor)
  vehicles.js           motokára, krosska, traktor, traktor se sekačkou: modely a jízdní fyzika
  player.js             chůze pěšky, motorová pila, poleno
  activities.js         kosení louky, kácení stromů, hromada dřeva
  traffic.js            auta a chodci (graf silnic a chodníků z OSM)
  train.js              vláček na trati se zastávkou Šumice
  input.js, audio.js    ovládání (klávesnice, myš, dotyk), syntetizované zvuky
tools/
  build_data.py         ★ stáhne a zpracuje veškerá data (OSM + ČÚZK) -> data/map.json + data/heights.bin
  export_geojson.py     export herních dat do GeoJSON/CSV/PNG (pro QGIS, Doom a další nástroje)
  render_relief.py      kontrolní stínovaná mapa reliéfu s vrstevnicemi
data/
  raw/                  ★ surová stažená data (vstup pro build_data.py)
    osm.xml             OpenStreetMap, odpověď API /api/0.6/map (5,7 MB)
    dmr5g_1000x643.tif  výškopis ČÚZK DMR 5G, Float32 GeoTIFF bez georeferencí, WGS84 mřížka
    dmr5g_1000x643.json metadata k TIFFu: skutečný výřez (extent), který server vrátil
  map.json              ★ zpracovaná herní data (vektory v metrech), formát viz kap. 2.4
  heights.bin           ★ zpracovaný výškový model (uint16, centimetry), formát viz kap. 2.4
  export/               výstupy tools/export_geojson.py a render_relief.py
    sumice.geojson      všechny vrstvy ve WGS84 s vlastnostmi
    places.csv          pojmenovaná místa
    heightmap_16bit.png výšková mapa jako 16bitový PNG
    heightmap.json      jak číst výškovou mapu
    relief.png          kontrolní mapa reliéfu
README.md               krátký popis hry a ovládání
HANDOFF.md              tento dokument
```

Data jsou **reprodukovatelná**: 17. 12. 2026 jsme surová data stáhli znovu a `build_data.py` z nich vyrobil
`map.json` i `heights.bin` **bajtově shodné** s těmi, které hra používá od listopadu 2026.
Náhodné prvky (rozmístění stromů, barvy domů) mají pevné semínko, takže výsledek je vždy stejný.

---

## 2. Mapová data

### 2.1 Zdroje

| Data | Zdroj | Licence | Kde v repu |
|---|---|---|---|
| Silnice, cesty, chodníky, budovy (půdorysy, počty pater), plochy (pole, louky, lesy, sady, hřiště…), vodní toky a plochy, železnice, mosty, jména míst | **OpenStreetMap**, API v0.6 | ODbL, „© přispěvatelé OpenStreetMap" | `data/raw/osm.xml` |
| Výškový model terénu (bez budov a stromů) | **ČÚZK DMR 5G** (Digitální model reliéfu 5. generace, laserové skenování, přesnost desítky cm) | otevřená data ČÚZK | `data/raw/dmr5g_*.tif` |
| Vzhled dominant (barvy, tvar, věž, okna) | **virtuální prohlídka obce na sumice.cz** (360° panoramata) | jen jako předloha, **nic z ní není v repu ani ve hře** | — |
| Opravy podle znalosti místa | zákresy a screenshoty autora (Mapy.cz, Panorama) | jen jako předloha | ručně v `build_data.py` |

#### OpenStreetMap: přesný dotaz

**Overpass jsme nepoužili.** `overpass-api.de` byl v našem cloudovém prostředí nedostupný (proxy shazovala spojení),
proto se stahuje přímo z hlavního API OSM jedním dotazem na celý obdélník (vrací všechny uzly, cesty a relace):

```
GET https://api.openstreetmap.org/api/0.6/map?bbox=17.696,49.017,17.749,49.0525
User-Agent: sumice-hra-builder/1.0
```

Pořadí v `bbox` je `západ,jih,východ,sever`. Limit API je 50 000 uzlů a 0,25 čtverečních stupňů, my máme asi 24 600 uzlů.
Odpověď je OSM XML (`data/raw/osm.xml`: 24 602 uzlů, 1 401 cest, 68 relací).

Kdyby se v novém projektu hodil Overpass, ekvivalentní dotaz (**nevyzkoušený**, sestavený pro pohodlí) je:

```
[out:xml][timeout:120][bbox:49.017,17.696,49.0525,17.749];
(
  node;
  way;
  relation;
);
(._;>;);
out meta;
```

Užší varianta jen s tím, co skript skutečně používá:

```
[out:xml][timeout:120][bbox:49.017,17.696,49.0525,17.749];
(
  way[highway];
  way[building];
  way[railway];
  way[waterway];
  way[natural~"^(water|wood|scrub|grassland|tree_row)$"];
  way[landuse];
  way[leisure];
  way[amenity];
  relation[type=multipolygon];
  node[natural=tree];
  node[railway~"^(halt|station)$"];
  node[name];
);
(._;>;);
out body;
```

#### ČÚZK DMR 5G: přesný dotaz

ArcGIS ImageServer ČÚZK, služba `dmr5g`. Stahuje se **ve dvou krocích**:

1. Dotaz s `f=json` vrátí odkaz na vygenerovaný soubor a **skutečný výřez**, který server vrátil:
   ```
   https://ags.cuzk.cz/arcgis2/rest/services/dmr5g/ImageServer/exportImage
     ?bbox=17.698,49.019,17.747,49.0505&bboxSR=4326&imageSR=4326
     &size=1000,643&format=tiff&pixelType=F32
     &interpolation=RSP_BilinearInterpolation&f=json
   ```
2. Stáhne se soubor z `href` v odpovědi (Float32 TIFF, hodnoty = metry n. m.).

> ⚠️ **Past, do které jsme spadli:** ArcGIS si výřez **potichu upraví**, aby pixely byly čtvercové ve stupních.
> Pokud `size` neodpovídá poměru stran bboxu, vrátí větší výřez, než jste chtěli. Terén se pak při přepočtu
> roztáhne a kopce se objeví na špatných místech. U nás byl první měsíc terén svisle zmáčknutý asi 1,5×
> (pod kostelem byl 20m kopec, který tam není). Řešení: `size` počítat ze stejného poměru stran jako bbox
> a **vždy číst skutečný `extent` z JSON odpovědi** a podle něj převzorkovat. Obojí dělá `build_heights()`.

Uložený skutečný výřez (`data/raw/dmr5g_1000x643.json`): lon 17.698–17.747, lat 49.0189965–49.0505035,
1000 × 643 px (asi 3,6 × 5,4 m na pixel). Pixel `i` má střed na `xmin + (i + 0,5) · dx` (pixel-is-area).

### 2.2 Převod souřadnic do herních (projekce)

Používáme **jednoduchou lokální ekvidistantní projekci** (tečná rovina ve středu mapy). Na 3 km je chyba proti
přesné projekci v řádu centimetrů.

```
LAT0 = (49.021 + 49.0485) / 2 = 49.03475      # počátek = střed herní mapy
LON0 = (17.700 + 17.745) / 2  = 17.7225

M_PER_DEG_LAT = 111132.954 − 559.822 · cos(2 · LAT0)  ≈ 111 199.3 m
M_PER_DEG_LON = 111412.84 · cos(LAT0)                  ≈  73 042.4 m

x = (lon − LON0) · M_PER_DEG_LON      # metry, kladně na VÝCHOD
z = −(lat − LAT0) · M_PER_DEG_LAT     # metry, kladně na JIH  (sever = záporné z)

zpět:  lat = LAT0 − z / M_PER_DEG_LAT,   lon = LON0 + x / M_PER_DEG_LON
```

- **Jednotky:** 1 herní jednotka = 1 metr.
- **Osa y (výška)** = metry nad nejnižším bodem terénu: `výška_n_m = 213.0 + y`.
  (213,0 m n. m. je `terrain.min` v `map.json`.)
- Osy odpovídají Three.js (pravotočivý systém, y nahoru, −z sever). **Pro Doom:** Doom má osu Y kladně
  na sever, takže `doom_y = −z · měřítko`, `doom_x = x · měřítko`, `doom_z (výška) = y · měřítko`.
- Herní mapa sahá od x = −1643,5 do +1643,5 a od z = −1529,2 (sever) do +1529,2 (jih).

### 2.3 Úprava terénu (co se děje s výškopisem)

Výškopis ČÚZK je surový laserový sken. Pro hru se upravuje v tomto pořadí (`main()` v `build_data.py`):

1. **Převzorkování** na herní mřížku **658 × 613 bodů po ~5 m** (`DEM_RES = 5`), bilineárně, podle skutečného výřezu.
2. **Zahlazení** binomickým filtrem 3 × 3, dvakrát (`smooth_dem`), aby zmizely drobné hrbolky z měření.
3. **Koryta řek a potoků** (`carve_water`): dno = zahlazený profil terénu podél toku minus hloubka
   (Olšava 1,4 m, potok 0,8 m, ostatní 0,4 m). Hladina = dno + 0,45 · hloubka. Koryto má šířku toku a plynulé
   svahy. Propustky a potoky v potrubí se nehloubí.
4. **Rybníky** (`ponds_and_pitches`): hladina = 15. percentil výšky břehu − 0,35 m, dno 0,8 m pod hladinou.
   **Hřiště** se srovnají na medián výšky.
5. **Podélné profily silnic** (`road_profiles`): výška podél každé cesty zahlazená klouzavým průměrem
   (silnice ±24 m, polní cesty ±15 m, koleje ±36 m). **Mosty** vedou rovně mezi opěrami a jsou aspoň 1,6 m nad hladinou.
6. **Srovnání terénu** (`flatten`): pod každým domem rovná plošina (medián výšky půdorysu, plynulý přechod 5 m),
   silnice a koleje přebijí plošiny. Koridor má šířku silnice + 1,5 m, napříč je vodorovný a do okolí přechází
   plynule (7 m u silnic, 5 m u polních cest). Pod mosty se terén nesrovnává, aby tam tekla voda.
7. **Napojení mostů** (`fix_bridges`): konce mostovky dostanou výšku navazující cesty a uprostřed se most
   mírně prohne nahoru nad vodu.

Výsledek: náklon silnic do strany klesl z průměrných 1,71 m na 0,34 m a hrbolatost podél jízdy asi 6×.
**Surový** výškopis bez úprav je v `data/raw/dmr5g_*.tif`, **upravený** v `data/heights.bin`
(a jako PNG v `data/export/heightmap_16bit.png`).

### 2.4 Formát uložených dat

#### `data/heights.bin`: výšková mapa

- Pole **uint16, little-endian**, `terrain.h` řádků × `terrain.w` sloupců (613 × 658), bez hlavičky.
- **Řádek 0 = sever** (lat 49.0485), **sloupec 0 = západ** (lon 17.700), mřížka pokrývá přesně celou herní mapu
  včetně okrajů (první a poslední bod leží na hranici).
- Hodnota = **centimetry nad `terrain.min`**: `výška_n_m = 213.0 + hodnota · 0.01`.
- Bod mřížky `(i, j)` leží na herních souřadnicích `x = −W/2 + i · W/(w−1)`, `z = −H/2 + j · H/(h−1)`.
- Hra si ho převzorkuje na mřížku po 5 m (na slabých zařízeních po 10 m) a výšku mezi body počítá
  **po trojúhelnících** stejně jako vykreslovaná síť (`Terrain.height()` v `world.js`).

#### `data/map.json`: všechna vektorová data

JSON, souřadnice **v herních metrech** `[x, z]` (viz 2.2), výšky v metrech nad `terrain.min`.

```jsonc
{
  "name": "Šumice",
  "attribution": "Mapová data © přispěvatelé OpenStreetMap (ODbL), výškopis © ČÚZK (DMR 5G)",
  "origin": { "lat": 49.03475, "lon": 17.7225 },   // počátek projekce = střed mapy
  "size": [3286.91, 3058.32],                       // šířka (x) a výška (z) mapy v m
  "terrain": { "w": 658, "h": 613, "min": 213.0, "scale": 0.01, "file": "heights.bin" },

  "roads": [ {                 // 190 cest
      "t": "residential",      // OSM highway=*
      "w": 5,                  // šířka v m (tabulka ROAD_WIDTH, kap. 3.6)
      "s": 1,                  // 1 = zpevněná (asfalt), 0 = nezpevněná
      "b": 1,                  // jen u mostů
      "p": [[x, z], ...],      // body zhuštěné po 3 m
      "h": [y, ...]            // výška každého bodu (srovnaný profil); chybí u chodníků a pěšin
  } ],
  "buildings": [ {             // 846 budov
      "p": [[x, z], ...],      // půdorys (polygon, proti směru hodinek, bez opakování 1. bodu)
      "t": "house",            // OSM building=* (church/chapel podle amenity)
      "y": 11.36,              // nejnižší terén pod půdorysem (po srovnání)
      "dy": 0.2,               // rozdíl nejvyšší a nejnižší výšky terénu pod půdorysem
      "l": 2,                  // počet pater (OSM building:levels nebo ruční oprava) – u 551 budov
      "h": 9.5,                // výška z OSM (height=*), jen výjimečně
      "n": "Obecní úřad Šumice",  // jméno z OSM, jen některé
      "st": "ou"               // ruční styl dominanty (kap. 3.2), jen 7 budov
  } ],
  "areas": [ {                 // 127 ploch
      "c": "farmland",         // třída: farmland, meadow, forest, orchard, water, pitch, grass, parking,
                               //   farmyard, residential, playground, cemetery, pumptrack, scrub…
      "id": 123,               // OSM id mod 997 (jen pro barvu pole)
      "p": [[[x, z], ...]],    // vnější obrysy (multipolygon může mít víc)
      "holes": [[[x, z], ...]],// díry (jen multipolygony)
      "sp": "tennis", "su": "clay",  // sport a povrch u hřišť
      "pond": 1                // u vodních ploch, které jsou rybníky
  } ],
  "water": [ {                 // 42 úseků toků
      "w": 7, "d": 1.4,        // šířka a hloubka (Olšava 7 m / 1,4 m, potok 2 m / 0,8 m)
      "p": [[x, z], ...],      // body po 2,5 m (jen uvnitř mapy)
      "h": [y, ...],           // výška hladiny
      "u": 1                   // pod zemí (propustek nebo potrubí) – nevykresluje se
  } ],
  "ponds": [ { "p": [[x, z], ...], "h": 25.45 } ],   // 5 rybníků s výškou hladiny
  "pitches": [ { "c": "pitch", "sp": "soccer", "su": null, "p": [[x, z], ...] } ],  // 9 hřišť
  "rails": [ { "p": [[x, z], ...], "h": [y, ...], "b": 0 } ],                  // 16 úseků kolejí
  "trainLine": [[x, z, y], ...],   // spojitá trať pro vláček, body po 4 m
  "pois": [ { "n": "COOP", "k": "convenience", "x": -59.1, "z": 698.1 } ],    // 17 míst
  "trees": [[x, z, kind, scale, cuttable?], ...],   // 28 999 stromů; kind: 0 listnatý, 1 les listnatý,
                                                    //   2 ovocný, 3 keř, 4 jehličnan; 5. prvek 1 = dá se pokácet
  "zones": {                       // herní zóny nad rybníky (kap. 3.4)
      "meadow": [[x, z], ...], "forest": [[x, z], ...],
      "tractor": [x, z, směr], "saw": [x, z], "pile": [x, z]
  }
}
```

#### `data/export/`: obecné formáty (vyrábí `tools/export_geojson.py`)

- **`sumice.geojson`**: všechny vrstvy ve **WGS84 `[lon, lat]`**. Vlastnost `layer` rozlišuje
  `road`, `building`, `area`, `waterway`, `pond`, `railway`, `poi`, `zone` a `trees`. Budovy mají navíc
  `wall_height_est_m` (odhad výšky stěn stejným pravidlem jako hra), `levels`, `ground_m` a `landmark_style`.
  Silnice a koleje mají `profile_m` (výška každého bodu). Otevře se přímo v QGIS nebo na geojson.io.
- **`places.csv`**: jména míst s lat/lon i herními souřadnicemi.
- **`heightmap_16bit.png` + `heightmap.json`**: upravený terén jako 16bitový šedotónový PNG, popis v JSON.
- **`relief.png`**: kontrolní mapa reliéfu (vrstevnice po 10 m).

### 2.5 Co data obsahují (souhrn)

| Vrstva | Počet | Podrobnosti |
|---|---|---|
| Silnice a cesty | 190 | 15× secondary (hlavní silnice údolím), 41× residential, 41× track (polní cesty), 68× footway (chodníky), 13× service, 6× cycleway, 2× unclassified, 2× path, 2× steps. 21 mostů (11 silničních a 10 lávek). |
| Budovy | 846 | **půdorysy z OSM** (polygony). Typ: 499 house, 219 yes, 54 residential, 37 barn, 11 civic, 11 garage… **Počet pater** zná OSM u 551 budov. Výška v metrech v OSM skoro nikde není, hra ji **odhaduje** (kap. 3.6). |
| Plochy | 127 | 42 louky, 35 polí, 12 sadů, 7 lesů, 7 vodních ploch (z toho 5 rybníků), 6 hřišť, 5 trávníků, 4 parkoviště, 2 dvory, hřbitov, pumptrack… |
| Vodní toky | 42 úseků | řeka **Olšava** (7 m), potoky **Ovčírka**, **Ledský potok** a bezejmenné, propustky (`u`). |
| Rybníky | 5 | obecní rybníky na Ovčírce, hladiny 19,8–25,5 m nad min. terénu |
| Železnice | 16 úseků | trať údolím Olšavy (jednokolejná, neelektrizovaná), 6 železničních mostů, zastávka **Šumice**, 6 přejezdů v OSM |
| Stromy | 28 999 | generované: lesy (1 strom / 105 m²), sady (mřížka 9 m), zahrady (1 / 260 m²), aleje, kolem rybníků; 437 v lese ke kácení |
| Místa (POI) | 17 | viz kap. 3.1 |
| Výškový profil | 658 × 613 | 213–362 m n. m., mřížka 5 m |

---

## 3. Ruční úpravy a detaily

Všechny ruční úpravy jsou **v kódu**, ne v datech: konstanty v `tools/build_data.py` a styly v `src/world.js`.
Po novém stažení OSM se tedy zase použijí.

### 3.1 Pojmenovaná místa (POI)

Z OSM plus ručně doplněné (★). Souřadnice jsou těžiště budovy nebo plochy.

| Místo | Typ | Lat | Lon | Herní x, z (m) |
|---|---|---|---|---|
| Kostel Narození Panny Marie | church | 49.028548 | 17.723417 | 67.0, 689.7 |
| Obecní úřad Šumice | townhall | 49.029272 | 17.723797 | 94.7, 609.2 |
| Šumické muzeum | museum | 49.028229 | 17.723924 | 104.0, 725.2 |
| Pošta Šumice | post_office | 49.028267 | 17.723861 | 99.4, 721.0 |
| COOP (obchod) | convenience | 49.028473 | 17.721691 | −59.1, 698.1 |
| ★ Základní škola | school | 49.028591 | 17.722408 | −6.7, 685.0 |
| ★ Mateřská škola | kindergarten | 49.030441 | 17.722077 | −30.9, 479.2 |
| ★ Válcový mlýn | mill | 49.029714 | 17.727121 | 337.5, 560.1 |
| ★ Hasoňova chalupa (lidová stavba, jedna ze dvou tradičních ve vsi) | museum | 49.027800 | 17.723962 | 106.8, 772.9 |
| Hřbitovní kaple | church | 49.027474 | 17.728232 | 418.7, 809.2 |
| Zastávka vlaku Šumice | halt | 49.030025 | 17.723791 | 94.3, 525.5 |
| ★ Fotbalové hřiště (sportovní areál, vedle tenisové kurty) | pitch | 49.028119 | 17.727709 | 380.5, 737.4 |
| ★ Dětské hřiště (u školy) | playground | 49.028478 | 17.720742 | −128.4, 697.5 |
| ★ Dětské hřiště (hasičské hřiště Skalka) | playground | 49.029902 | 17.717841 | −340.3, 539.2 |
| ★ Pumptrack (u Skalky) | pumptrack | 49.030020 | 17.716972 | −403.8, 526.0 |
| Z-Box (výdejní box) | parcel_locker | 49.028333 | 17.721454 | −76.4, 713.7 |
| Slovácká maringotka | static_caravan | 49.028376 | 17.710304 | −890.8, 708.9 |

Další místa z virtuální prohlídky obce (souřadnice stanoviště fotografa, ne budovy):
obecní jezera 49.04006 N 17.72459 E, hasičské hřiště Skalka 49.02984 N 17.71615 E, Norkárna 49.03016 N 17.71347 E,
Trchalíkova usedlost 49.02845 N 17.71142 E, hřbitov 49.02791 N 17.72865 E, letecký pohled 49.02918 N 17.72665 E.

> **Hospoda v datech není.** OSM v herním výřezu žádnou hospodu nemá (jména „Dolní hospoda" a „Horní",
> která jsme viděli při prvním průzkumu, patřila do širšího okolí). Pokud ji chcete ve hře, je potřeba ji doplnit ručně.

### 3.2 Dominanty (vymodelované podle virtuální prohlídky sumice.cz)

Konstanta `LANDMARKS` v `build_data.py` (OSM id budovy → styl, popisek, patra) a `STYLE` v `src/world.js` (barvy, střecha).

| Budova | OSM way id | Těžiště (lat, lon) | Půdorys | Patra | Stěny | Střecha | Detaily |
|---|---|---|---|---|---|---|---|
| **Kostel Narození Panny Marie** | 36998573 | 49.028548, 17.723417 | 38 × 18 m | stěny 10 m | teple žlutá `#ecc56a`, bílé římsy `#f7f4ec` | červená taška `#b5452c`, sedlová | věž v průčelí do parku (asi 6 × 6 m, výška stěn + 13 m), hodiny na 4 stranách, tmavá báň `#3a4045` se špičkou, zlatý kříž `#d4b04c`, vysoká okna |
| **Obecní úřad** | 36998624 | 49.029272, 17.723797 | 27 × 44 m | 3 (po 3,1 m) | lososová `#f2a183` | plochá, šedá `#8d8781` | oranžový schodišťový rizalit `#e8703e` do ulice |
| Křídlo úřadu (kulturní část) | 461136373 | 49.029508, 17.723777 | 18 × 19 m | 2 | béžová `#ecdcbc` | červená `#b5452c` | na průčelí reliéf postav (ve hře není) |
| **Základní škola** | 36998576 | 49.028591, 17.722408 | 50 × 42 m | 2 (po 3,4 m) | žlutá `#f5cf4c` | červená `#c4432b` | ve skutečnosti část žlutá, část oranžová (`#ef8a3c`), bílá věž schodiště `#e9e6df` |
| **Mateřská škola** | 255724940 | 49.030441, 17.722077 | 38 × 56 m | 2 | žlutá `#f6d94a` | šedá valbová `#8e9196` | balkony, zahrada s herními prvky |
| Válcový mlýn | 255724922 | 49.029714, 17.727121 | 22 × 20 m | 2 | šedobéžová `#cdc8bc` | tmavě šedá valbová `#4f5358` | nápis „VÁLCOVÝ MLÝN", vila se zahradou |
| Hasoňova chalupa | 255725129 | 49.027800, 17.723962 | 14 × 18 m | 1 | bílá `#f8f6f0` | tmavě hnědá sedlová `#5a4a3c` | tradiční chalupa |
| Hřbitovní kaple | (z OSM `building=chapel`) | 49.027474, 17.728232 | 8 × 12 m | stěny 5 m | jako kostel | jako kostel | malá věžička |

Prostředí kolem kostela podle panoramat: kostel stojí v **parku s velkou lípou**, naproti přes park je škola,
u silnice cihlový plot z tvarovek a lékárna ve žluté budově s červenou valbovou střechou.

### 3.3 Ostatní domy

Autor upřesnil, že **Šumice jsou moderní vesnice**: tradiční slovácké domky jsou jen dva (jeden je Hasoňova chalupa).
Většina domů je z 2. poloviny 20. století, 1–2 patra, světlé omítky, převážně červené tašky.

Pravidla ve hře (`buildBuildings` v `src/world.js`):

- **Patra:** z OSM `building:levels`. Kde chybí: veřejné budovy 2, domy nad 90 m² ze 35 % 2, jinak 1.
- **Výška stěn:** `patra × 2,9 m + 0,4 m` (sokl). Garáže a kůlny 2,5 m, zemědělské budovy (`barn`… nebo plocha nad 400 m²) 4,5 m na podlaží.
- **Střecha:** domy s půdorysem blízkým obdélníku (plocha nad 82 % opsaného obdélníku):
  - „kostkové" domy (poměr stran pod 1,5): ze 70 % **valbová**, jinak sedlová, sklon 34–43°, přesah 0,45 m,
  - nepravidelné půdorysy: plochá.
- **Barvy stěn:** `#f6f3ec #f1e8d2 #f3e2b8 #ece8de #f2d8c4 #e7ebe6 #f5ebca #eadcc8 #f8f1de #e9d3b0`.
- **Barvy střech:** ze 75 % červené (`#b5452c #c0532f #a63d28 #bf5a35 #ad4a2d`), jinak hnědé nebo antracitové (`#6b3f2f #7a4a36 #4b4f55 #5a5e64`).
  Zemědělské budovy mají šedé stěny `#d8d1c2` a šedou plechovou střechu `#7c7f82`.
- **Okna** po obvodu každé 3,1 m a na každém patře (sklo `#3d4c5c`, rám `#f4f4ef`), dveře `#6b4a33` uprostřed nejdelší stěny, sokl `#a39a8a`.

### 3.4 Ruční opravy dat a herní zóny

| Úprava | Kde | Proč |
|---|---|---|
| Východní hranice mapy 17.745 místo 17.755 | `LON_MAX` | aby do mapy nezasahovaly sousední Nezdenice |
| Severní hranice 49.0485 | `LAT_MAX` | rozšíření k rodinným loukám a lesu nad rybníky |
| **Potok v potrubí** (OSM way **81886238**, bezejmenný potok od soutoku s Ovčírkou ulicí na SV) | `PIPED_STREAMS` | v obci sveden do potrubí asi v 60. letech. Pod zemí je všude, kde je blíž než 45 m k domu (úsek 49.03275 N 17.72486 E až 49.03363 N 17.72947 E). V polích teče dál. |
| ~~Ledský potok~~ | — | **Pozor:** omylem jsme nejdřív schovali Ledský potok (OSM 81893492). Ten ale skutečně teče, takže je zpátky. |
| Propustky (`tunnel=culvert`) | automaticky | potok pod silnicí se nehloubí a nevykresluje |
| Stromy z OSM lesa uvnitř rybníků | automaticky | lesní polygon je v OSM nakreslený přes rybníky a stromy je zakrývaly |
| Stromy na cestách | automaticky | maže se každý strom blíž než polovina šířky cesty + 1,6 m (koleje 3,2 m, voda polovina šířky + 1,2 m) |
| Hřiště a rybníky bez stromů | automaticky | |
| Husté stromy kolem rybníků | automaticky | podle leteckého snímku (každých 4,5 m břehu, 3–7 m od vody) |
| Stromy v zahradách (2 714) | automaticky | podle leteckého snímku je ves plná zeleně; nejméně 3 m od domu |

**Herní zóny nad rybníky** zakreslil autor do screenshotu Mapy.cz a my jsme je přepočítali podle měřítka a kotvy
(křížení cest u malého rybníka **49.0429 N, 17.7248 E**). **Přesnost je zhruba ±10–20 m.**

| Zóna | Význam | Souřadnice |
|---|---|---|
| Louka ke kosení | rodinné louky (traktor se sekačkou) | polygon `MEADOW_ZONE`, zhruba 49.0436–49.0452 N, 17.7237–17.7250 E |
| Les ke kácení | kus lesu mezi potokem a cyklostezkou | polygon `FOREST_ZONE`, zhruba 49.0447–49.0469 N, 17.7248–17.7259 E |
| Traktor se sekačkou | | 49.043601 N, 17.724691 E |
| Motorová pila (pařez) | | 49.044662 N, 17.725512 E |
| Hromada dřeva | | 49.044536 N, 17.725594 E |

### 3.5 Známé chyby a nepřesnosti

- **Výška budov je odhad.** OSM zná jen počty pater (u 2/3 budov), skutečné výšky a tvary střech ne.
- **Věž kostela** se staví na konec lodi naproti apsidě (hra pozná apsidu podle tvaru půdorysu). U šumického
  kostela to sedí s panoramaty, u jiných budov by to mohlo vyjít obráceně.
- **Škola** je ve hře celá žlutá, oranžové křídlo chybí. Reliéf na kulturním domě chybí.
- **Hospoda** v datech není (viz 3.1).
- **Zóny louky a lesa** jsou přepočtené ze screenshotu, ±10–20 m.
- **Stromy jsou generované**, ne skutečné: hustota a druhy jsou odhad, jednotlivé stromy neodpovídají realitě
  (kromě pár stromů a alejí zakreslených v OSM).
- **Šířky silnic** jsou podle typu silnice (kap. 3.6), ne skutečně změřené.
- **Terén pod silnicemi a domy je uměle srovnaný** (kap. 2.3). Na svazích vzniknou malé náspy a zářezy.
- **Koryta potoků jsou vyhloubená uměle.** Laserový sken vodní hladinu nezachytí přesně.
- **Úzké potoky** (2 m) měly v masce povrchu menší rozlišení. Ve hře je maska vody rozšířená na nejméně 3,5 m.
- Overpass API bylo z našeho cloudového prostředí nedostupné, proto se stahuje z hlavního API OSM.
  To má limit 50 000 uzlů, takže pro větší území je potřeba Overpass nebo dlaždice.

### 3.6 Další konstanty

**Šířky cest** (`ROAD_WIDTH`, metry): primary 7,5 · secondary 7 · tertiary 6 · unclassified 5 · residential 5 ·
living_street 4,5 · service 3,5 · track 3 · cycleway 2,2 · footway 1,6 · steps 1,6 · path 1,2 · pedestrian 4.
Zpevněná je cesta, pokud není `track/path/footway`, nebo pokud má `surface` asfalt, beton či dlažbu.

**Barvy povrchu na mapě** (`AREA_COLORS` ve `world.js`): louka `#9ccc65`, les `#4d7838`, sad `#93c562`,
pole střídavě `#dcc66b #c9b262 #a9c75b #8b6b47…`, voda `#4f94c9`, rybníky `#3f5f52`, asfalt `#7d7c78`, polní cesta `#b39c72`.

**Sportovní areál** (podle panoramat): fotbalové hřiště s pruhovaným trávníkem, dva antukové kurty (`#c8663e`)
a jeden tvrdý červený (`#b9483a`) na zelené ploše, zelený plot, klubovna s červenou střechou.
**Dětské hřiště u školy:** zelenočervený pryžový povrch, dřevěná věž se skluzavkou, houpačky, altán s tmavou střechou, trampolíny.
**Rybníky:** zelenohnědá voda, husté vrby a stromy kolem, asfaltová cyklostezka podél.

---

## 4. Skripty a nástroje

Všechno je v repu, větev `prototyp`. Potřebujete **Python 3.10+** s `numpy` a `Pillow` (`pip install numpy pillow`).

| Skript | Co dělá | Spuštění |
|---|---|---|
| `tools/build_data.py` | Načte `data/raw/` (nebo s `--refresh` stáhne znovu z OSM a ČÚZK), zpracuje (kap. 2.3) a zapíše `data/map.json` a `data/heights.bin`. Asi 1 minuta. | `python3 tools/build_data.py` |
| `tools/export_geojson.py` | Z `map.json` a `heights.bin` vyrobí `data/export/` (GeoJSON, CSV, PNG výšková mapa). | `python3 tools/export_geojson.py` |
| `tools/render_relief.py` | Kontrolní mapa reliéfu `data/export/relief.png`. | `python3 tools/render_relief.py` |

Postup v novém projektu:

```bash
git clone -b prototyp https://github.com/jiri-valasek/sumice-hra
```
```bash
cd sumice-hra && pip install numpy pillow
```
```bash
python3 tools/build_data.py && python3 tools/export_geojson.py
```

Výstupy hry si můžete i jen přečíst: `data/map.json` (souřadnice v metrech) nebo `data/export/sumice.geojson` (WGS84).

**Síť:** `--refresh` potřebuje přístup na `api.openstreetmap.org` a `ags.cuzk.cz`.

**Kreslicí mapa:** pro zakreslování změn existuje soukromá interaktivní stránka
https://claude.ai/artifact/33c6qJxoU9C2TcNgxtTY71. Autor do ní kreslí oblasti, čáry a body s poznámkou a Claude
si je přečte z jejího úložiště (kolekce `kresby`, body ve WGS84). Stránka je soukromá a vidí ji jen autor.

---

## 5. Poznámky pro převod do Doomu (GZDoom, Odroid Go Super)

Tohle jsou **podněty, ne ověřená fakta**. V naší hře jsme nic z toho nezkoušeli.

- **Měřítko:** v Doomu je hráč vysoký 56 jednotek, tedy zhruba **32 jednotek = 1 m**. Souřadnice mapy jsou
  omezené na rozsah asi ±32 767 jednotek (65 536 celkem), což při 32 j/m dává jen asi **2 km**. Celé naše
  území (3,3 × 3,1 km) by se tedy vešlo jen při zhruba 19 j/m, jinak je potřeba **vybrat výřez** (např. střed
  obce kolem návsi, asi 1,5 × 1,5 km) nebo mapu rozdělit na víc map (levelů).
- **Přepočet:** `doom_x = x · k`, `doom_y = −z · k` (Doom má sever kladně), výška podlahy `= y · k`.
- **Terén:** výškový rozdíl 150 m je v Doomu 4 800 jednotek, což jde. Terén lze vyrobit z `heightmap_16bit.png`
  jako mřížku sektorů s různou výškou podlahy (schody), nebo v GZDoomu svahy (slopes, UDMF). V samotné vsi je
  terén díky srovnání skoro rovný (náves 224 m, škola, úřad a COOP do ±1 m).
- **Budovy:** půdorysy jsou připravené polygony. Pro Doom je stačí zjednodušit (pár vrcholů) a vytáhnout
  jako sektor s vyšší podlahou nebo stropem. Výška stěn je v `wall_height_est_m` v GeoJSON.
- **Výkon:** Odroid Go Super má slabý ARM procesor (RK3326) a 1 GB RAM. Udržujte nízký počet sektorů a linedefů.
  Jestli Batocera na tomhle zařízení pustí GZDoom, nebo spíš lehčí LZDoom či jiný port, je potřeba ověřit.
- **Licence:** mapová data jsou ODbL, takže v titulcích nebo souboru hry musí být „© přispěvatelé OpenStreetMap".
  Výškopis ČÚZK je otevřená data s uvedením zdroje. Fotky z virtuální prohlídky a Mapy.cz **nepoužívat jako textury**
  (autorská práva), jen jako předlohu.

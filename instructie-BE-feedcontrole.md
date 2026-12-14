# Instructie voor de BE-chat: controle op de B-Living-feed

Geschreven vanuit de NL-chat op 14 december 2026. Peter: "ja bouw de controle
maar en geef het ook door aan de BE chat dan kan die ook een controle
inbouwen". Uitvoeren na Peters akkoord in de BE-chat; het gaat live. Niets in
het NL-project aanraken. Hoort bij `instructie-BE-xml-zonder-tweede-download.md`
(7 dec): de terugval van de XML op de bewaarde kopie moet er al in zitten.

## Waarom

B-Living krijgt op 4 januari 2027, rond 11:00, een nieuw feed-adres. Het oude
adres werkt dan meteen niet meer. Bas zegt dat de inhoud gelijk blijft, maar er
is geen testversie. In de code stond:

    klantprijs_text = product.findtext('klantprijs', '0').strip()

Ontbreekt het veld `<klantprijs>` of heet het anders, dan wordt de klantprijs
**0**. Met de formule wordt de bodem dan (0+2)x1,9+8 = ~EUR 11,80 voor ALLE
artikelen, en een artikel van EUR 100 kan naar EUR 12 zakken. Er was geen
enkele controle op hoe redelijk de feed is. Een feed zonder producten werd
bovendien (na 6 uur) als nieuwe bewaarde kopie opgeslagen, waarmee de
terugval weg was.

## Wat NL gebouwd heeft (`src/phase2_repricing.py`, commit "Controle op de B-Living-feed" in peterhoman/bol-repricing)

In `load_bliving_feed`, na `ET.fromstring`:
1. Producten eerst in een TIJDELIJKE dict inlezen (nog niet in
   `self.bliving_klantprijzen`). Een product wordt overgeslagen bij: geen EAN,
   geen of lege klantprijs, onleesbaar (bijvoorbeeld "12,50"), of niet tussen
   0 en 100000 (ook nan/inf). Nooit meer 0 als standaardwaarde.
2. De bewaarde kopie één keer lezen en `_controleer_feed(prijzen, totaal,
   overgeslagen, kopie)` aanroepen. Die geeft een reden (tekst) of None. De
   feed wordt afgekeurd bij:
   - geen enkel `<product>`;
   - meer dan 10% van de producten overgeslagen (nu ~0,6%);
   - minder dan 1000 artikelen met prijs (nu ~5300);
   - als er een kopie is: minder dan 80% van het aantal in de kopie, minder
     dan 80% van de EAN's uit de kopie teruggevonden, of meer dan 10% van de
     klantprijzen wijkt meer dan 50% af van de kopie.
3. Afgekeurd: logregel `[FEED-CONTROLE] feed van B-Living klopt niet: <reden>`,
   daarna `_load_bliving_cache("feed klopt niet: ...", kopie)`: gewoon de
   bewaarde kopie, zoals bij een storing. De vreemde feed wordt NIET bewaard.
4. Goedgekeurd: tijdelijke dict naar `self.bliving_klantprijzen` /
   `bliving_titels`, `self.bliving_feed_bytes = response.content` (pas NU,
   zodat de XML bij een afgekeurde feed uit de vorige XML plus de kopie wordt
   opgebouwd), en `_save_bliving_cache(kopie)`.
5. `_save_bliving_cache(bestaand=None)` en `_load_bliving_cache(reden,
   cache=None)` krijgen een optionele, al gelezen kopie mee (scheelt een
   GitHub-leesactie). `_load_bliving_cache` zet zelf
   `self.bliving_feed_bytes = None`.
6. `src/scheduled_run.py`: `"[FEED-CONTROLE]"` en `"[FEED] B-Living"` aan de
   lijst met interessante logregels toegevoegd. Dan ziet een chat in
   `automation_log.json` dat er op de kopie gedraaid is.

Grenzen staan als klasse-attributen (`FEED_MIN_ARTIKELEN`,
`FEED_MIN_DEEL_VAN_KOPIE`, `FEED_MAX_OVERGESLAGEN`, `FEED_GROTE_SPRONG`,
`FEED_MAX_DEEL_SPRONGEN`).

Let op: bij een afgekeurde feed komt er GEEN mislukte run en dus ook geen
mail; het systeem draait gewoon door op de kopie. Pas na 72 uur stopt het. De
dagcontrole moet dus op `[FEED-CONTROLE]` letten, zeker op 4 januari.

## Test bij NL (15/15 goed, plus de XML-test van 7 dec opnieuw: 14/14)

Nagemaakt (1200 artikelen, put/post verboden):
1. goede feed: geaccepteerd, kopie ververst;
2. product zonder EAN: geen ''-sleutel meer;
3. 10% zonder klantprijs: overgeslagen, geen 0, geaccepteerd;
4. veld heet anders ("inkoopprijs"): afgekeurd, kopie gebruikt, kopie niet overschreven;
5. komma in plaats van punt: afgekeurd;
6. alle prijzen x2,1: afgekeurd;
7. 30% van de prijzen +80%: afgekeurd;
8. 1% van de prijzen +80% (gewone prijswijziging): geaccepteerd;
9. halve feed: afgekeurd;
10. andere opbouw (geen `<product>`): afgekeurd, kopie niet overschreven;
11. veld anders EN geen kopie: stoppen (geen prijzen = veilig);
12. goede feed zonder kopie: geaccepteerd;
13. "inf" als prijs: overgeslagen.

Echt (alleen lezen): de echte feed gaat door de controle (5284 artikelen, 0
grote sprongen). Vergeleken met de oude manier van inlezen is het enige
verschil dat de lege-EAN-sleutel weg is (die had de prijs van het laatste
EAN-loze product). Prijzen en titels zijn verder identiek.

Let bij de oude XML-test op: die gebruikt een mini-feed van 2 producten. Zet
daar `FEED_MIN_ARTIKELEN = 0`, anders keurt de controle hem terecht af.

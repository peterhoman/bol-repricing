#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import io
import csv
import re
import json
import time
import base64
import hashlib
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

from dotenv import load_dotenv

load_dotenv()

STATUS_WACHT = (5, 10, 20)   # seconden na poging 1, 2 en 3; daarna stoppen


def lees_statusbestand(naam, verwacht, api_eerst=False):
    """
    Lees een statusbestand (of de vorige XML) van GitHub, of STOP de run.

    Waarom (26 dec 2026, eerder gevonden door BE): elke load_* gaf bij een
    storing stilletjes {} / [] terug. De controle vooraf las de bestanden
    apart, dus een 503 vlak DAARNA betekende "geen bevroren winnaars" en
    alles naar volle prijs, en master_tracked/frozen werden overschreven.
    Nu is er een leesbeurt per bestand en die telt. NOOIT een lege waarde
    teruggeven bij een fout: een overgeslagen run is altijd beter.

    Om en om via raw en de Contents-API: dat zijn verschillende servers bij
    GitHub, en op 25 dec duurde de raw-storing langer dan 10 seconden.
    verwacht: dict, list, of "xml" (geeft {ean: klantprijs}).
    api_eerst: voor bestanden die we zelf net geschreven kunnen hebben (raw
    kan minuten achterlopen).
    """
    bronnen = (f"https://raw.githubusercontent.com/peterhoman/bol-repricing/main/{naam}",
               f"https://api.github.com/repos/peterhoman/bol-repricing/contents/{naam}")
    if api_eerst:
        bronnen = bronnen[::-1]
    pogingen = len(STATUS_WACHT) + 1
    for poging in range(pogingen):
        url = bronnen[poging % 2]
        try:
            r = requests.get(url, headers=RepricingEngine._fresh_headers(url), timeout=30)
            if r.status_code != 200:
                reden = f"HTTP {r.status_code}"
            elif verwacht == "xml":
                data = {}
                for product in ET.fromstring(r.content).findall('product'):
                    ean = (product.findtext('ean') or '').strip()
                    try:
                        prijs = float((product.findtext('klantprijs') or '').strip())
                    except ValueError:
                        continue
                    if ean:
                        data[ean] = prijs
                if data:
                    return data
                reden = "geen prijzen in de XML"
            else:
                data = r.json()
                if isinstance(data, verwacht):
                    return data
                reden = f"onverwachte inhoud ({type(data).__name__})"
        except Exception as exc:
            reden = f"{type(exc).__name__}"
        print(f"[STATUS] {naam} poging {poging + 1}/{pogingen} mislukt ({reden})")
        if poging < len(STATUS_WACHT):
            time.sleep(STATUS_WACHT[poging])
    print(f"\n[STATUS] {naam} niet leesbaar - GESTOPT zonder iets te uploaden. "
          f"De vorige prijzen blijven staan.")
    sys.exit(1)


# Oude EAN's bij B-Living-artikelen die sinds 29 dec 2026 "-D" achter het
# nummer hebben en een LEEG ean-veld (poef 7052GGJN01 sinds 24 dec). Zonder
# EAN staan ze niet meer op bol (gemeten 29 dec). Alleen aangevuld als nummer EN lege EAN kloppen en de
# EAN nergens anders in de feed staat; vult B-Living hem weer in, dan doet dit
# vanzelf niets meer. Stopt B-Living met een artikel: regel hier weghalen.
OUDE_EANS_D = {
    "440013-D": "8717774820131",
    "440014-D": "8717774820148",
    "440018-D": "8717774820186",
    "440019-D": "8717774820193",
    "440022-D": "8717774820223",
    "440023-D": "8717774820230",
    "440038-D": "8717774820384",
    "440039-D": "8717774820391",
    "440042-D": "8717774820421",
    "440066-D": "8717774820667",
    "440067-D": "8717774820674",
    "440068-D": "8717774820681",
    "440100-D": "8717774821008",
    "440101-D": "8717774821015",
    "440409-D": "8717774824092",
    "440504-D": "8717774825044",
    "440505-D": "8717774825051",
    "440506-D": "8717774825068",
    "440507-D": "8717774825075",
    "440511-D": "8717774825112",
    "440569-D": "8717774825693",
    "440579-D": "8717774825792",
    "440582-D": "8717774825822",
    "440584-D": "8717774825846",
    "440587-D": "8717774825877",
    "440592-D": "8717774825921",
    "440593-D": "8717774825938",
    "440594-D": "8717774825945",
    "440597-D": "8717774825976",
    "440599-D": "8717774825990",
    "440700-D": "8717774827000",
    "440705-D": "8717774827055",
    "440706-D": "8717774827062",
    "440710-D": "8717774827109",
    "440711-D": "8717774827116",
    "440715-D": "8717774827154",
    "440716-D": "8717774827161",
    "440720-D": "8717774827208",
    "440721-D": "8717774827215",
    "440725-D": "8717774827253",
    "440726-D": "8717774827260",
    "7052GGJN01-D": "8717266380051",
}

# De fotolinks van 28 dec 2026: bij de 41 Sun Arts-artikelen staat sindsdien
# het B-Living-logo in de feed. Alleen gebruikt zolang daar het logo staat
# (LOGO_PAD). Na de feedwissel van 4 jan 2027 kunnen deze links stoppen.
LOGO_PAD = "placeholder/default"
OUDE_FOTO_BASIS = "https://www.b-living.eu/media/catalog/product/"
OUDE_FOTOS_D = {
    "440013-D": "4/4/440013-0-58ea53fe1aeb280cef2893fb423c97da98f74e427a6b60eda0caa00e42630950.jpg",
    "440014-D": "4/4/440014-0-58ea53fe1aeb280cef2893fb423c97da98f74e427a6b60eda0caa00e42630950.jpg",
    "440018-D": "4/4/440018-0-f5b1f6ae0ea86819facf7331a82626badb918f8e940a466c269921a9e3b48df2.jpg",
    "440019-D": "4/4/440019-0-f5b1f6ae0ea86819facf7331a82626badb918f8e940a466c269921a9e3b48df2.jpg",
    "440022-D": "4/4/440022-0-99f8f9a0f6bb75e33752a73bc3f2f9078861e594af8b6d73b770f698c30c9ef4.jpg",
    "440023-D": "4/4/440023-0-99f8f9a0f6bb75e33752a73bc3f2f9078861e594af8b6d73b770f698c30c9ef4.jpg",
    "440038-D": "4/4/440038-0-52b278ca5c94c34acab8c5dfb5b85a8109983a26a6947d30405ccdb793050a4b.jpg",
    "440039-D": "4/4/440039-0-52b278ca5c94c34acab8c5dfb5b85a8109983a26a6947d30405ccdb793050a4b.jpg",
    "440042-D": "4/4/440042-0-b2e51b3ff56ca79044190fc797da5c53e37d4534d30978fbf0c1435bb4fc1f32.jpg",
    "440066-D": "4/4/440066-0-3111231b7e5872e111ac02563e90de02d027788564d9a0dc8c51921a2446e956.jpg",
    "440067-D": "4/4/440067-0-3111231b7e5872e111ac02563e90de02d027788564d9a0dc8c51921a2446e956.jpg",
    "440068-D": "4/4/440068-0-fb1951b407df2c0ca53fc884c2f3abf19939531882f670e6cedc2d5222d6fbf7.jpg",
    "440100-D": "4/4/440100-0-25acbe978ce01a35b3b9cb202ce39bf17b37e32359967f242b9f138547ea4772.jpg",
    "440101-D": "4/4/440101-0-25acbe978ce01a35b3b9cb202ce39bf17b37e32359967f242b9f138547ea4772.jpg",
    "440409-D": "4/4/440409-0-79bb893bb2a4fe50ac14bcdef4c75e63f7d849cca4840c122d5f7afa463d5203.jpg",
    "440504-D": "4/4/440504-0-32f6d68f627e12ef0ff166f3c3ab9c81f864279bfd4ee9eca2b8575bfedfd3d2.jpg",
    "440505-D": "4/4/440505-0-32f6d68f627e12ef0ff166f3c3ab9c81f864279bfd4ee9eca2b8575bfedfd3d2.jpg",
    "440506-D": "4/4/440506-0-746fec2f19fd704a1f3292d942f5a9d9adc1d74ef1ad00f9346b17aa15211f92.jpg",
    "440507-D": "4/4/440507-0-746fec2f19fd704a1f3292d942f5a9d9adc1d74ef1ad00f9346b17aa15211f92.jpg",
    "440511-D": "4/4/440511-0-075c67adbd3d2411786efca0c9a615f59a862a595f7820a9bc49b87376152467.jpg",
    "440569-D": "4/4/440569-0-984a965220db7a751b8fca2b7ca1b8c914d1350493b3014de5e2518e0e3fc8fa.jpg",
    "440579-D": "4/4/440579-0-984a965220db7a751b8fca2b7ca1b8c914d1350493b3014de5e2518e0e3fc8fa.jpg",
    "440582-D": "4/4/440582-0-62e9be04b54ad3e3d6edb3faa0367394fd1ddd5e7705970af2109b3cc10ce168.jpg",
    "440584-D": "4/4/440584-0-10a2bfe8bd4cb346d5b2bb7cccc76584c7742f3eb1c31500cc7e67663061bbdd.jpg",
    "440587-D": "4/4/440587-0-7b7210f904814613b78d0a54f5a7be525ea8be35c6879ff558e2c38b73a84098.jpg",
    "440592-D": "4/4/440592-0-62e9be04b54ad3e3d6edb3faa0367394fd1ddd5e7705970af2109b3cc10ce168.jpg",
    "440593-D": "4/4/440593-0-8d6be5f7a63c1dcb70bb05c55d735f13958c3ec3c91e7ccee911f70bad9ac14e.jpg",
    "440594-D": "4/4/440594-0-10a2bfe8bd4cb346d5b2bb7cccc76584c7742f3eb1c31500cc7e67663061bbdd.jpg",
    "440597-D": "4/4/440597-0-7b7210f904814613b78d0a54f5a7be525ea8be35c6879ff558e2c38b73a84098.jpg",
    "440599-D": "4/4/440599-0-5e97e72fa4901fce1e5a02fe5645bab08bb2880371bd0f878f8fb15ec5d23400.jpg",
    "440700-D": "4/4/440700-0-cb9143eb53fb0972f509b5a60d3228da72ce8434638a732ecb5dc050017c9212.jpg",
    "440705-D": "4/4/440705-0-08692fe3cb9237bef304538976d511c9091bc7b5568be5007b72bc9c49f26387.jpg",
    "440706-D": "4/4/440706-0-8c354074aeb6d6b33950a9a405b1df41802e0602ab7d123fb791c7a865f991eb.jpg",
    "440710-D": "4/4/440710-0-b568a6d3e92c7608d1b70c61e4b0d73e307f8952880579802eaec422de0a9e0c.jpg",
    "440711-D": "4/4/440711-0-581a024e587da5dfe9f502233e82f43e54ed19e5fafb7c8f0925fbe83831eba6.jpg",
    "440715-D": "4/4/440715-0-019fa5b9092e0a5fdadcce86824065cce737270592de083723f93781a9f091d0.jpg",
    "440716-D": "4/4/440716-0-14baaaeb8b2945957bb5fe2f86346bbc8ce9bfe0950f4358b58dfb4164293e92.jpg",
    "440720-D": "4/4/440720-0-fd4997adb8c434dd03a4583da16f2e46379c34e35dcb2f61d8950220581b2fbd.jpg",
    "440721-D": "4/4/440721-0-5a9f18d380df5e616c2f4ad4320cd89832b5abf89e7256710049207beb71a1e1.jpg",
    "440725-D": "4/4/440725-0-38b0c9eee3acfe1cc4a4ed1d94b8324e0745e2bbe21bbda1012bec813da9f476.jpg",
    "440726-D": "4/4/440726-0-65bfe1bdf1f405c0a0e2e6214415ea5a229a6453ec150e8024face13952d7345.jpg",
}


# --- Tijdelijk: oude EAN vasthouden bij 3 kussens (31 dec 2026, Peter: ja) ---
# B-Living gaf ze in de nacht van 31 dec een andere EAN. Bol kent de nieuwe niet
# en verkoopt ze onder de oude (juiste product, van ons), dus met de nieuwe
# verdwijnen ze van bol. De vraag ligt bij Inkoop van B-Living.
# {nummer: (EAN uit de feed, EAN die wij gebruiken)}. Werkt alleen zolang de
# feed precies die eerste EAN geeft; elke andere waarde van B-Living gaat voor.
# Blijken de nieuwe EAN's goed: regels hier weghalen.
EAN_VASTHOUDEN = {
    "7003GFBS21": ("8717266006531", "8717266386343"),   # Jumbo Dots kussen geel
    "7003GGRA05": ("8717266009020", "8717266433382"),   # Boston kussen groen
    "7003GGRH33": ("8717266009365", "8717266001659"),   # Twisted Brooklyn kussen groen
}


def houd_oude_eans_vast(producten, redenen):
    """Zet bij EAN_VASTHOUDEN de oude EAN terug. Geeft het aantal wijzigingen."""
    in_gebruik = {(p.findtext('ean') or '').strip() for p in producten}
    aantal = 0
    for product in producten:
        sku = (product.findtext('sku') or '').strip()
        feed_ean, ean = EAN_VASTHOUDEN.get(sku, (None, None))
        if not ean or (product.findtext('ean') or '').strip() != feed_ean:
            continue
        if ean in in_gebruik:
            redenen[sku] = f"oude EAN {ean} staat al bij een ander artikel"
            continue
        product.find('ean').text = ean
        in_gebruik.add(ean)
        aantal += 1
    if aantal:
        print(f"   [FEED] oude EAN vastgehouden bij {aantal} artikelen (EAN_VASTHOUDEN)")
    return aantal


# --- Geheugen voor "-D"-artikelen (30 dec 2026) ---
# B-Living zet per nacht groepen artikelen op "-D", met lege EAN en het logo
# als foto (29 dec 41, 30 dec 38). Daarom onthouden we per nummer de laatste
# EAN en foto die B-Living ZELF gaf, in feed_geheugen.json op GitHub:
# {"artikelen": {nummer: [ean, foto]}, "niet_aangevuld": {nummer: reden}}.
# Regels:
#  - een lege EAN, het logo of een EAN die dubbel in de feed staat (30 dec:
#    7003GFBC02 kreeg de EAN van 7001BA009) overschrijft nooit iets bekends;
#  - wat wij zelf invullen wordt niet onthouden, alleen de feed zelf;
#  - geen prijzen of inkoopgegevens in dit bestand: de repo is openbaar.
# De twee vaste lijsten hierboven blijven als vangnet.
GEHEUGEN_FILE = "feed_geheugen.json"
GEHEUGEN_FOTO_UREN = 20     # ~180 fotolinks wisselen dagelijks: daarvoor hooguit 1x per dag opslaan
D_NIET_AANVULLEN = set()    # artikel echt laten stoppen: nummer MET -D hier zetten


def _is_logo(foto):
    return not foto or LOGO_PAD in foto


def lees_feedwaarden(root):
    """{nummer: [ean, foto]} zoals de feed ze geeft; '' = leeg, logo of dubbele EAN."""
    producten = root.findall('product')
    eans = [(p.findtext('ean') or '').strip() for p in producten]
    vaak = {}
    for ean in eans:
        vaak[ean] = vaak.get(ean, 0) + 1
    waarden = {}
    for product, ean in zip(producten, eans):
        sku = (product.findtext('sku') or '').strip()
        if not sku:
            continue
        foto = (product.findtext('image') or '').strip()
        foto = '' if _is_logo(foto) else foto.replace(OUDE_FOTO_BASIS, '', 1)
        waarden[sku] = [ean if ean.isdigit() and vaak[ean] == 1 else '', foto]
    return waarden


def werk_geheugen_bij(artikelen, waarden):
    """Neem nieuwe waarden over. Geeft (ean of nummer gewijzigd, alleen foto gewijzigd)."""
    belangrijk = alleen_foto = False
    for sku, (ean, foto) in waarden.items():
        oud = artikelen.get(sku)
        nieuw = [ean or (oud[0] if oud else ''), foto or (oud[1] if oud else '')]
        if nieuw == oud or nieuw == ['', '']:
            continue
        if oud is None or oud[0] != nieuw[0]:
            belangrijk = True
        else:
            alleen_foto = True
        artikelen[sku] = nieuw
    return belangrijk, alleen_foto


def vul_oude_eans_aan(root, artikelen=None, redenen=None, fotos_leven=None):
    """
    Zet oude EAN en foto terug bij de -D-artikelen. Geeft het aantal wijzigingen.

    artikelen: het geheugen (zie GEHEUGEN_FILE); zonder geheugen alleen de
    vaste lijsten. redenen: dict die gevuld wordt met wat niet kon.
    fotos_leven: functie die van een lijst links zegt of ze nog bestaan.
    """
    artikelen = artikelen or {}
    redenen = {} if redenen is None else redenen
    producten = root.findall('product')
    vastgehouden = houd_oude_eans_vast(producten, redenen)
    in_gebruik = {(p.findtext('ean') or '').strip() for p in producten}
    nummers = {(p.findtext('sku') or '').strip() for p in producten}
    aantal = 0
    fotos = []
    for product in producten:
        sku = (product.findtext('sku') or '').strip()
        if not sku.endswith('-D') or sku in D_NIET_AANVULLEN:
            continue
        basis = sku[:-2]
        eigen, oud = artikelen.get(sku) or ['', ''], artikelen.get(basis) or ['', '']
        heeft_ean = (product.findtext('ean') or '').strip()
        if not heeft_ean and basis in nummers:
            # Oude nummer staat er zelf nog: dan zou de EAN dubbel komen.
            redenen[sku] = "oude nummer staat nog in de feed"
            continue

        elem = product.find('image')
        if elem is not None and _is_logo((elem.text or '').strip()):
            link = eigen[1] or oud[1] or OUDE_FOTOS_D.get(sku, '')
            if link:
                fotos.append((elem, link if link.startswith('http') else OUDE_FOTO_BASIS + link))

        if heeft_ean:
            continue
        ean = eigen[0] or oud[0] or OUDE_EANS_D.get(sku, '')
        if not ean:
            redenen[sku] = "geen oude EAN bekend"
            continue
        if ean in in_gebruik:
            redenen[sku] = f"EAN {ean} staat al bij een ander artikel"
            continue
        elem = product.find('ean')
        if elem is None:
            elem = ET.SubElement(product, 'ean')
        elem.text = ean
        in_gebruik.add(ean)
        aantal += 1
    if fotos and fotos_leven and not fotos_leven([link for _, link in fotos]):
        print(f"   [FEED] LET OP: oude fotolinks bestaan niet meer, logo blijft staan bij {len(fotos)} artikelen met -D")
        fotos = []
    for elem, link in fotos:
        elem.text = link
    if aantal:
        print(f"   [FEED] oude EAN aangevuld bij {aantal} artikelen met -D")
    if fotos:
        print(f"   [FEED] oude foto i.p.v. logo bij {len(fotos)} artikelen met -D")
    for sku, reden in sorted(redenen.items()):
        print(f"   [FEED] LET OP: {sku} niet aangevuld: {reden}")
    return vastgehouden + aantal + len(fotos)


# --- Artikelen die bol verbergt (31 dec 2026, Peter: "ook door NL laten bouwen") ---
# Zijn wij de enige verkoper en te duur, dan verbergt bol het artikel. Vroeger
# meldde de controle dan "no product url in search results"; sinds eind november
# geeft bol HTTP 404. Alleen de oude tekst telde, dus er kwam niets meer op
# no_competitor.json en die artikelen begonnen elke ochtend op de volle prijs.
# Nu tellen beide, maar pas na TWEE ochtenden achter elkaar (BE mat 10 keer een
# 404 van maar 1 ochtend). Een time-out of 403 telt nooit.
# verborgen.json: {"date", "eans", "vorige": {"date", "eans"}} - "vorige" is er
# zodat een tweede keer draaien op dezelfde dag niet als tweede ochtend telt.
VERBORGEN_FILE = "verborgen.json"
VERBORGEN_FOUTEN = ("no product url in search results", "search status 404")
VERBORGEN_MAX_DAGEN = 3     # vorige ochtend mag hooguit zo oud zijn
VERBORGEN_MAX_NIEUW = 20    # meer nieuwe op 1 ochtend = storing bij bol of winkel uit: niets doen


def nieuw_verborgen(vandaag, verborgen, bestand, al_op_lijst):
    """
    Geeft (EAN's die nu op no_competitor mogen, nieuw verborgen.json, melding).

    verborgen: EAN's die bol vanochtend verbergt. bestand: het oude
    verborgen.json, of None als het er niet is / niet te lezen was.
    """
    bestand = bestand if isinstance(bestand, dict) else {}
    vorige = bestand
    if bestand.get("date") == vandaag.isoformat():
        vorige = bestand.get("vorige") if isinstance(bestand.get("vorige"), dict) else {}
    vorige = {"date": vorige.get("date"), "eans": vorige.get("eans") or []}
    nieuw_bestand = {"date": vandaag.isoformat(), "eans": sorted(verborgen), "vorige": vorige}
    try:
        dagen = (vandaag - datetime.strptime(vorige["date"], "%Y-%m-%d").date()).days
    except (TypeError, ValueError):
        return set(), nieuw_bestand, "geen vorige ochtend bekend - vandaag alleen onthouden"
    if not 1 <= dagen <= VERBORGEN_MAX_DAGEN:
        return set(), nieuw_bestand, f"vorige ochtend is {dagen} dagen geleden - vandaag alleen onthouden"
    nieuw = (set(verborgen) & set(vorige["eans"])) - set(al_op_lijst)
    if len(nieuw) > VERBORGEN_MAX_NIEUW:
        return set(), nieuw_bestand, (f"{len(nieuw)} nieuwe is te veel (max {VERBORGEN_MAX_NIEUW}): "
                                      f"storing bij bol of winkel uit? Niets toegevoegd")
    return nieuw, nieuw_bestand, f"{len(nieuw)} nieuw naar de bodemprijs: {sorted(nieuw)}"


OPSLAAN_WACHT = (5, 15, 30)   # seconden na poging 1, 2 en 3; daarna opgeven


def zet_op_github(naam, inhoud, bericht, wacht=OPSLAAN_WACHT):
    """
    Zet een bestand (bytes) op GitHub; geeft (gelukt, reden).

    Waarom (30 dec 2026, Peter: "ja bouw maar"): GitHub gaf op 29 en 30 dec
    een fout 500 bij het uploaden van de prijslijst en er was maar een poging.
    Opnieuw proberen bij 5xx, 429 en verbindingsfouten; een andere 4xx is geen
    storing en stopt meteen.

    Elke poging haalt een verse sha op. Is die sinds de eerste poging veranderd,
    dan is onze vorige poging toch gelukt (zelfde inhoud: klaar), of iemand
    anders heeft het bestand bijgewerkt: dan NIET overschrijven.
    """
    api_url = f"https://api.github.com/repos/{os.getenv('GITHUB_REPO')}/contents/{naam}"
    headers = {
        "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}",
        "Accept": "application/vnd.github+json"
    }
    payload = {"message": bericht, "content": base64.b64encode(inhoud).decode("ascii")}
    eigen_sha = hashlib.sha1(b"blob %d\0" % len(inhoud) + inhoud).hexdigest()
    geprobeerd = False   # is er al een PUT verstuurd?
    eerste_sha = None
    pogingen = len(wacht) + 1
    for poging in range(pogingen):
        try:
            r = requests.get(api_url, headers=headers, timeout=15)
            if r.status_code == 429 or r.status_code >= 500:
                reden = f"HTTP {r.status_code} bij opvragen"
            else:
                sha = r.json().get("sha") if r.status_code == 200 else None
                if geprobeerd and sha != eerste_sha:
                    if sha == eigen_sha:
                        return True, "vorige poging was toch gelukt"
                    return False, "bestand is intussen door iets anders bijgewerkt"
                payload.pop("sha", None)
                if sha:
                    payload["sha"] = sha
                geprobeerd, eerste_sha = True, sha
                r = requests.put(api_url, headers=headers, json=payload, timeout=30)
                if r.status_code in (200, 201):
                    return True, ""
                reden = f"HTTP {r.status_code}"
                if r.status_code != 429 and r.status_code < 500:
                    return False, f"{reden}: {r.text[:300]}"
        except (requests.exceptions.RequestException, ValueError) as exc:
            reden = type(exc).__name__
        print(f"   [OPSLAAN] {naam} poging {poging + 1}/{pogingen} mislukt ({reden})")
        if poging < len(wacht):
            time.sleep(wacht[poging])
    return False, reden


class RepricingEngine:
    """Main repricing engine for Bol.com buybox optimization."""

    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.products = {}
        self.price_history = {}
        self.bliving_klantprijzen = {}
        self.bliving_titels = {}
        self.bliving_feed_bytes = None   # ruwe feed van deze run (zie generate_reprice_xml)
        # feed_alarm (14 dec 2026, Peter: "ja bouw en test"): reden als de feed
        # zo fout is dat er iemand naar moet kijken (afgekeurd door de
        # controle, adres ontbreekt, adres bestaat niet meer, geen XML). De
        # run rekent dan door met de bewaarde kopie, maar github_action_reprice
        # maakt hem NA de upload bewust rood, zodat GitHub Peter mailt. Zonder
        # dit bleef het 72 uur stil terwijl de voorraad stilstond. Een
        # kwartiertje onbereikbaar (time-out, 5xx) geeft GEEN alarm: dat lost
        # zichzelf op en gebeurt vanaf GitHub geregeld.
        self.feed_alarm = None
        self.load_products()
        self.load_bliving_feed()

    @staticmethod
    def _fresh_headers(url: str) -> dict:
        """
        Headers om een GitHub Contents-API-URL als kale bestandsinhoud te lezen.

        Waarom: raw.githubusercontent.com zit achter een CDN die minutenlang een
        oude versie kan serveren - ook van een bestand dat WIJZELF net via de
        API hebben geschreven. Dat beet ons op 18 augustus: add_eans_to_csv las
        de CSV via raw vlak na remove_eans_from_csv's API-write, kreeg de oude
        versie, en zette daarmee de zojuist verwijderde sync-winnaars terug in
        de CSV - waarna de cloud-run ze allemaal auto-ontdooide (in BE 18
        winnaars gewist, 23 seconden na de sync; NL ontsnapte op geluk).

        Met `Accept: application/vnd.github.raw` geeft de Contents-API dezelfde
        kale tekst als de raw-URL, maar altijd vers. Voor niet-API-URLs (zoals
        de B-Living-feed) geeft dit lege headers en verandert er niets.
        """
        if "api.github.com" not in url:
            return {}
        headers = {"Accept": "application/vnd.github.raw"}
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _get_with_retries(self, url: str, timeout: int = 30, retries: int = 7, backoff: int = 10):
        """
        GET a URL with a few retries on connection failures (timeouts,
        DNS hiccups, etc.) before giving up. Added after a couple of
        confusing "Bol.com Repricing failed" emails that were actually just
        the B-Living SUPPLIER server briefly timing out, not a real problem
        with our code or the repricing logic - retrying a couple of times
        with a short pause turns most of those transient blips into a
        silent success instead of a failed GitHub Actions run.

        The wait DOUBLES per attempt (10s, 20s, 40s, 80s, 160s, 320s). The
        old flat 3x10s only covered about 2 minutes of supplier downtime,
        and both failed runs on 25 and 26 July were B-Living being
        unreachable for just over that. 5 attempts (~2.5 min) rode out most
        blips, but on 11 Sept (23:02) all 5 burned again, and BE measured
        the same week 4 failures in 48 afternoon runs (13:00-15:00) against
        0 in 152 outside it - B-Living has short afternoon outages that
        outlast 2.5 minutes. 7 attempts with doubling backoff wait ~10.5
        minutes in total (12 Sept, Peter's approval). Cron runs are 30
        minutes apart, so the longest chain still can never overlap the
        next run; never push this past ~20 minutes.
        """
        # Ook opnieuw proberen bij een NETTE foutmelding van de server die
        # vrijwel altijd tijdelijk is: 5xx (server overbelast/onderhoud) en
        # 429 (te veel verzoeken). Op 21 okt gaf B-Living een 503; dat kwam
        # hier terug als een gewone response, de aanroeper zag "!= 200" en de
        # run stopte zonder ook maar een keer te wachten - terwijl zo'n 503
        # meestal binnen een minuut voorbij is. Een 404 of andere 4xx is geen
        # storing en wordt direct teruggegeven. (Peter, 21 okt: "ja bouw maar".)
        RETRY_STATUSES = {429, 500, 502, 503, 504}
        last_exception = None
        last_response = None
        wait = backoff
        for attempt in range(1, retries + 1):
            try:
                response = requests.get(url, timeout=timeout, headers=self._fresh_headers(url))
                if response.status_code not in RETRY_STATUSES:
                    return response
                last_response = response
                reden = f"HTTP {response.status_code}"
            except requests.exceptions.RequestException as e:
                last_exception = e
                reden = self._verberg(str(e))
            if attempt < retries:
                print(f"   Attempt {attempt}/{retries} failed ({reden}), retrying in {wait}s...")
                time.sleep(wait)
                wait *= 2
        if last_response is not None:
            return last_response      # aanroeper ziet status != 200 en stopt netjes
        raise last_exception

    def load_products(self):
        """Load products from CSV (330 without buybox) via GitHub."""
        print(f"\n[LOAD] Reading CSV from GitHub...")

        try:
            # Download from GitHub
            response = self._get_with_retries(self.csv_path)
            if response.status_code != 200:
                print(f"   Error: {response.status_code}")
                return False

            # Parse CSV from response - auto-detect the delimiter (Peter
            # sometimes uploads a manual backup CSV built from a spreadsheet
            # export, which typically uses commas, unlike Bol.com's own
            # semicolon-delimited export) so both work without him having to
            # get the exact format right.
            sample = response.text[:2000]
            try:
                delimiter = csv.Sniffer().sniff(sample, delimiters=';,').delimiter
            except csv.Error:
                delimiter = ';'

            lines = response.text.split('\n')
            reader = csv.DictReader(lines, delimiter=delimiter)

            for row in reader:
                try:
                    ean = (row.get('EAN') or row.get('ean') or '').strip()
                    if not ean:
                        continue

                    product_name = (row.get('Productnaam') or row.get('productnaam') or '')[:50]

                    self.products[ean] = {
                        'ean': ean,
                        'name': product_name,
                        'current_price': None,
                        'has_buybox': False,
                        'last_check': None
                    }
                except:
                    pass

            print(f"   Loaded {len(self.products)} products")
            return True
        except Exception as e:
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            return False

    def load_bliving_feed(self):
        """Download B-Living XML feed and extract klantprijzen + titles."""
        print(f"\n[FEED] Downloading B-Living feed...")

        # Het feed-adres staat NIET in de code (14 dec 2026, Peter: "Ja, toch
        # bouwen"). De repo is openbaar en wie het adres heeft, kan B-Livings
        # feed met al onze inkoopprijzen downloaden. Het staat in .env op de
        # pc en als GitHub-secret BLIVING_FEED_URL in de cloud. Op 4 jan 2027
        # krijgt B-Living een nieuw adres: dan alleen die twee bijwerken.
        feed_url = os.getenv("BLIVING_FEED_URL", "").strip()
        if not feed_url:
            print("   [FEED] BLIVING_FEED_URL ontbreekt (.env op de pc / GitHub-secret in de cloud)")
            self.feed_alarm = "feed-adres ontbreekt (BLIVING_FEED_URL)"
            return self._load_bliving_cache("feed-adres ontbreekt")

        try:
            response = self._get_with_retries(feed_url)
            if response.status_code != 200:
                print(f"   Error: {response.status_code}")
                # Alarm bij elke blijvende 4xx (18 dec 2026, Peter: "ja bouw en
                # test"): een dode link kan ook 401/403 geven i.p.v. 404/410.
                # Niet bij 408 (time-out) en 429 (te veel verzoeken): die zijn
                # tijdelijk. 5xx blijft zonder alarm (tijdelijke storing).
                if 400 <= response.status_code < 500 and response.status_code not in (408, 429):
                    self.feed_alarm = (f"feed-adres geeft HTTP {response.status_code}: "
                                       f"bestaat niet (meer), geen toegang, adres verlopen of verkeerd?")
                return self._load_bliving_cache(f"HTTP {response.status_code}")

            root = ET.fromstring(response.content)
            waarden = lees_feedwaarden(root)     # voor het aanvullen: alleen wat B-Living zelf geeft
            # Niet leesbaar = run stopt (net als bij frozen.json), anders
            # raken de -D-artikelen hun EAN kwijt en gaan ze van bol af.
            geheugen = lees_statusbestand(GEHEUGEN_FILE, dict, api_eerst=True)
            artikelen, redenen = dict(geheugen.get("artikelen") or {}), {}
            aangevuld = vul_oude_eans_aan(root, artikelen, redenen, self._fotos_leven)

            # Controle op de feed (14 dec 2026, Peter: "ja bouw de controle
            # maar"). Aanleiding: B-Living krijgt op 4 jan 2027 een nieuw
            # feed-adres. Vroeger werd een ontbrekende <klantprijs> gelezen
            # als 0 (findtext(..., '0')): dan zakt de bodemprijs van ALLES naar
            # ~EUR 11,80. Nu: geen/lege/onleesbare/nul-prijs of geen EAN = dat
            # product overslaan, en daarna de hele feed toetsen
            # (_controleer_feed). Klopt hij niet, dan rekenen we met de
            # bewaarde kopie, alsof B-Living onbereikbaar is, en de vreemde
            # feed wordt NIET als nieuwe kopie bewaard.
            prijzen, titels, totaal, overgeslagen = {}, {}, 0, 0
            for product in root.findall('product'):
                totaal += 1
                ean = (product.findtext('ean') or '').strip()
                tekst = (product.findtext('klantprijs') or '').strip()
                try:
                    klantprijs = float(tekst)
                except ValueError:
                    klantprijs = 0.0
                if not ean or not (0 < klantprijs < 100000):   # ook nan/inf eruit
                    overgeslagen += 1
                    continue
                prijzen[ean] = klantprijs
                titels[ean] = (product.findtext('titel', '') or '').strip()

            kopie = self._read_bliving_cache()
            fout = self._controleer_feed(prijzen, totaal, overgeslagen, kopie)
            if fout:
                print(f"   [FEED-CONTROLE] feed van B-Living klopt niet: {fout}")
                self.feed_alarm = f"feed afgekeurd door de controle: {fout}"
                return self._load_bliving_cache(f"feed klopt niet: {fout}", kopie)

            self.bliving_klantprijzen = prijzen
            self.bliving_titels = titels
            # Met aangevulde EAN's/foto's: die versie gebruiken, zodat ze ook in de XML
            # voor Channable komen. Anders de feed byte voor byte.
            self.bliving_feed_bytes = (ET.tostring(root, encoding='utf-8') if aangevuld
                                       else response.content)
            print(f"   Loaded {len(self.bliving_klantprijzen)} klantprijzen from B-Living"
                  f" ({overgeslagen} van {totaal} producten zonder EAN of prijs overgeslagen)")
            self._save_bliving_cache(kopie)
            self._save_feed_geheugen(geheugen, artikelen, waarden, redenen)
            return True
        except ET.ParseError as e:
            # Antwoord is geen leesbare XML (bv. een webpagina i.p.v. de feed)
            print(f"   [FEED-CONTROLE] feed van B-Living is geen leesbare XML: {self._verberg(str(e))}")
            self.feed_alarm = "feed is geen leesbare XML"
            return self._load_bliving_cache("feed is geen leesbare XML")
        except Exception as e:
            print(f"   Error: {self._verberg(str(e))}")
            return self._load_bliving_cache(self._verberg(str(e)))

    # --- Bewaarde feed als terugval (21 okt 2026, Peter: "ja bouw maar") ---
    # Op 21 okt ging B-Living (en half Nederland) offline om een PHP-lek; elke
    # run mislukte met "No klantprijzen loaded" en het hele systeem stond
    # stil. Zolang hun site plat ligt kan hun inkoopprijs ook niet wijzigen,
    # dus een bewaarde feed is dan net zo goed als een verse. Daarom: elke
    # geslaagde run bewaart de feed op GitHub (hooguit elke CACHE_MIN_UREN
    # uur, om commits te sparen), en lukt het ophalen niet, dan rekenen we
    # met die kopie zolang hij jonger is dan CACHE_MAX_UREN. Ouder -> stoppen
    # zoals voorheen (geen kostbasis = geen prijzen publiceren). De logregel
    # "[FEED] B-Living onbereikbaar - bewaarde feed van ... gebruikt" maakt
    # het zichtbaar in automation_log.json en het Actions-log.
    @staticmethod
    def _verberg(tekst):
        """Haal het feed-adres (en het pad/de query ervan) uit een melding."""
        url = os.getenv("BLIVING_FEED_URL", "").strip()
        if url:
            tekst = tekst.replace(url, "[feed-adres]")
            rest = url.split("://", 1)[-1]
            pad = rest[rest.find("/"):] if "/" in rest else ""
            if len(pad) > 8:
                tekst = tekst.replace(pad, "[feed-adres]")
        return re.sub(r"/feeds/[^\s'\")]+", "[feed-adres]", tekst)

    BLIVING_CACHE_FILE = "bliving_cache.json"
    CACHE_MAX_UREN = 72
    CACHE_MIN_UREN = 6

    # Grenzen van de feedcontrole (14 dec 2026). Ruim gekozen: in een gewone
    # week wijzigt B-Living een handvol prijzen; deze grenzen gaan pas af als
    # er iets structureel mis is (ander veld, andere betekenis, halve feed).
    FEED_MIN_ARTIKELEN = 1000          # absolute ondergrens (nu ~5200)
    FEED_MIN_DEEL_VAN_KOPIE = 0.80     # minstens 80% van het aantal in de kopie
    FEED_MAX_OVERGESLAGEN = 0.10       # hooguit 10% producten zonder EAN/prijs (nu ~0,6%)
    # 15% i.p.v. 50% (14 dec, tip van de BE-chat): zo valt ook een feed MET
    # btw (alles x1,21) af. Gemeten: in 160 bewaarde kopieen van 21 okt t/m
    # 14 dec is GEEN ENKELE klantprijs veranderd, dus een strakke grens geeft
    # geen vals alarm.
    FEED_GROTE_SPRONG = 0.15           # een prijs die >15% afwijkt van de kopie ...
    FEED_MAX_DEEL_SPRONGEN = 0.10      # ... mag bij hooguit 10% van de artikelen

    def _controleer_feed(self, prijzen, totaal, overgeslagen, kopie):
        """Geeft een reden (tekst) als de feed niet klopt, anders None."""
        n = len(prijzen)
        if totaal == 0:
            return "geen enkel <product> gevonden (andere opbouw?)"
        if overgeslagen > self.FEED_MAX_OVERGESLAGEN * totaal:
            return (f"{overgeslagen} van {totaal} producten zonder EAN of bruikbare klantprijs "
                    f"(ander veld of andere schrijfwijze?)")
        if n < self.FEED_MIN_ARTIKELEN:
            return f"maar {n} artikelen met prijs (minimaal {self.FEED_MIN_ARTIKELEN})"
        oud = (kopie or {}).get("klantprijzen") or {}
        oud = {k: float(v) for k, v in oud.items() if k and float(v) > 0}
        if not oud:
            return None   # geen kopie om mee te vergelijken: alleen de vaste grenzen
        if n < self.FEED_MIN_DEEL_VAN_KOPIE * len(oud):
            return f"maar {n} artikelen, de bewaarde kopie had er {len(oud)}"
        samen = [e for e in prijzen if e in oud]
        if len(samen) < self.FEED_MIN_DEEL_VAN_KOPIE * len(oud):
            return f"maar {len(samen)} van de {len(oud)} EAN's uit de kopie teruggevonden (andere EAN's?)"
        sprongen = sum(1 for e in samen if abs(prijzen[e] - oud[e]) > self.FEED_GROTE_SPRONG * oud[e])
        if sprongen > self.FEED_MAX_DEEL_SPRONGEN * len(samen):
            return (f"{sprongen} van {len(samen)} klantprijzen wijken meer dan "
                    f"{self.FEED_GROTE_SPRONG:.0%} af van de bewaarde kopie (andere betekenis van de prijs?)")
        return None

    def _bliving_cache_url(self):
        repo = os.getenv("GITHUB_REPO")
        return f"https://api.github.com/repos/{repo}/contents/{self.BLIVING_CACHE_FILE}" if repo else None

    def _read_bliving_cache(self):
        url = self._bliving_cache_url()
        if not url:
            return None
        try:
            headers = dict(self._fresh_headers(url))
            token = os.getenv("GITHUB_TOKEN")
            if token:
                headers["Authorization"] = f"Bearer {token}"
            r = requests.get(url, headers=headers, timeout=20)
            if r.status_code != 200:
                return None
            return json.loads(r.text)
        except Exception:
            return None

    def _save_bliving_cache(self, bestaand=None):
        try:
            if bestaand is None:
                bestaand = self._read_bliving_cache()
            if bestaand and bestaand.get("bewaard"):
                leeftijd = datetime.now() - datetime.fromisoformat(bestaand["bewaard"])
                if leeftijd < timedelta(hours=self.CACHE_MIN_UREN):
                    return
            data = {"bewaard": datetime.now().isoformat(timespec="seconds"),
                    "aantal": len(self.bliving_klantprijzen),
                    "klantprijzen": self.bliving_klantprijzen,
                    "titels": self.bliving_titels}
            if self.upload_json_to_github(data, self.BLIVING_CACHE_FILE):
                print(f"   [FEED] bewaarde feed ververst ({len(self.bliving_klantprijzen)} klantprijzen)")
        except Exception as e:
            print(f"   [FEED] bewaarde feed niet ververst ({e}) - geen gevolg")

    @staticmethod
    def _fotos_leven(links):
        """
        False als drie proeflinks alle drie zeker weg zijn; bij twijfel True.
        B-Living geeft bij een verdwenen foto geen 404 maar het logo (gemeten
        30 dec 2026), dus de inhoud wordt met het logo vergeleken.
        """
        logo = None
        for link in links[::max(1, len(links) // 3)][:3]:
            try:
                r = requests.get(link, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code in (404, 410):
                    continue
                if r.status_code != 200:
                    return True
                if "html" in (r.headers.get("Content-Type") or "").lower():
                    continue
                if logo is None:
                    logo = requests.get(OUDE_FOTO_BASIS + LOGO_PAD + "/placholder_BL.png", timeout=8,
                                        headers={"User-Agent": "Mozilla/5.0"}).content
                if r.content != logo:
                    return True
            except Exception:
                return True
        return False

    def _save_feed_geheugen(self, geheugen, artikelen, waarden, redenen):
        """Pas aanroepen als de feed is goedgekeurd. Mislukken heeft geen gevolg."""
        try:
            belangrijk, alleen_foto = werk_geheugen_bij(artikelen, waarden)
            if alleen_foto and not belangrijk:
                leeftijd = datetime.now() - datetime.fromisoformat(geheugen.get("bijgewerkt") or "2000-01-01")
                belangrijk = leeftijd > timedelta(hours=GEHEUGEN_FOTO_UREN)
            if not belangrijk and redenen == (geheugen.get("niet_aangevuld") or {}):
                return
            data = {"bijgewerkt": datetime.now().isoformat(timespec="seconds"),
                    "niet_aangevuld": redenen, "artikelen": artikelen}
            if self.upload_json_to_github(data, GEHEUGEN_FILE):
                print(f"   [FEED] geheugen EAN/foto bijgewerkt ({len(artikelen)} nummers)")
            else:
                print("   [FEED] geheugen EAN/foto niet opgeslagen - volgende run opnieuw")
        except Exception as e:
            print(f"   [FEED] geheugen EAN/foto niet opgeslagen ({e}) - volgende run opnieuw")

    def _load_bliving_cache(self, reden, cache=None):
        self.bliving_feed_bytes = None   # XML dan opbouwen uit de vorige XML + kopie
        if cache is None:
            cache = self._read_bliving_cache()
        if not cache or not cache.get("klantprijzen"):
            print(f"   [FEED] B-Living onbereikbaar ({reden}) en geen bewaarde feed - stoppen")
            return False
        try:
            bewaard = datetime.fromisoformat(cache["bewaard"])
        except Exception:
            print("   [FEED] bewaarde feed zonder bruikbare datum - stoppen")
            return False
        uren = (datetime.now() - bewaard).total_seconds() / 3600
        if uren > self.CACHE_MAX_UREN:
            print(f"   [FEED] B-Living onbereikbaar ({reden}); bewaarde feed van {bewaard:%d-%m %H:%M} is "
                  f"{uren:.0f} uur oud (> {self.CACHE_MAX_UREN}) - stoppen")
            return False
        self.bliving_klantprijzen = {k: float(v) for k, v in cache["klantprijzen"].items()}
        self.bliving_titels = dict(cache.get("titels", {}))
        print(f"   [FEED] B-Living onbereikbaar ({reden}) - bewaarde feed van {bewaard:%d-%m %H:%M} gebruikt "
              f"({uren:.0f} uur oud, {len(self.bliving_klantprijzen)} klantprijzen)")
        print(f"   Loaded {len(self.bliving_klantprijzen)} klantprijzen from B-Living (bewaarde kopie)")
        return True

    def is_excluded_from_big_steps(self, ean: str) -> bool:
        """
        2Lif and Sun Arts vliegengordijnen never get the aggressive big-step
        reduction, even when the price gap to a competitor is large. Peter's
        purchase cost on these specific items is too high to ever compete on
        price against the dropshipping competitor that targets them - jumping
        toward the price floor in big steps would just burn margin for
        nothing, since the buybox was never winnable there in the first place.
        """
        titel = self.bliving_titels.get(ean, '')
        return 'vliegengordijn' in titel.lower()

    def calculate_normal_price(self, klantprijs: float) -> float:
        """Calculate normal price using Channable formula for this account."""
        if klantprijs < 4:
            # (klantprijs + 2) × 2.4 + 8
            return round(((klantprijs + 2) * 2.4) + 8, 2)
        else:
            # klantprijs × 2.4 + 8
            return round((klantprijs * 2.4) + 8, 2)

    def calculate_minimum_price(self, klantprijs: float) -> float:
        """
        Calculate minimum price using the same Channable formula branch as
        calculate_normal_price: klantprijs < 4 gets +2 added first, before
        the multiply+add. Previously this was a flat klantprijs × 1.9 + 8
        with no <4 branch, which didn't match Channable's actual bodemprijs
        rule for cheap articles (Peter caught this 23 July via a real sold
        article's klantprijs).
        """
        if klantprijs < 4:
            return round(((klantprijs + 2) * 1.9) + 8, 2)
        else:
            return round((klantprijs * 1.9) + 8, 2)

    def clamp_frozen_to_floor(self, frozen: dict) -> list:
        """
        Lift any frozen article that has drifted BELOW its current minimum
        price back up to exactly that floor. Modifies `frozen` in place and
        returns a list of (ean, old_price, new_price) for whatever was lifted.

        Why this is needed: a frozen article (buybox won) is held at its
        winning klantprijs - never reduced, never reset. Every OTHER code path
        recomputes the floor each run from the FRESH B-Living klantprijs and
        clamps against it, so a supplier price increase corrects itself there
        within one run. Frozen articles had no such check: if B-Living raises
        the purchase price of something frozen last week, we'd keep selling at
        the old price - possibly for months, under the margin floor, with
        nothing noticing.

        ONLY UPWARDS, never down. A frozen article sitting comfortably above
        its floor is a winner making margin - it stays exactly where it is.

        The tolerance is 0.005, deliberately SMALLER than a cent. With
        `< floor - 0.01` an article sitting exactly one cent under the floor
        slips through - and whether it slips through depends on float
        representation, so it catches some values and misses others. That is
        what hid the rounding bug for so long: on 27 July the 0.01 margin
        reported 0 articles under the floor while 6 were actually a cent
        under. (BE hit the same thing: 3 reported instead of 85.)

        Checked on 27 July: 147 frozen articles in NL, none below their floor
        (same as BE). So this closes a gap rather than repairing known damage.

        Note the consequence: lifting a frozen winner raises its price and may
        cost us that buybox. That is deliberate - Peter's hard rule is that we
        never sell below the minimum price, and that outranks keeping a buybox.
        """
        lifted = []
        for ean, held_klantprijs in list(frozen.items()):
            fresh_klantprijs = self.bliving_klantprijzen.get(ean)
            if fresh_klantprijs is None:
                continue
            floor = self.calculate_minimum_price(fresh_klantprijs)
            held_price = self.calculate_normal_price(held_klantprijs)
            if held_price < floor - 0.005:
                frozen[ean] = self.calculate_klantprijs_for_target_price(floor)
                lifted.append((ean, held_price, floor))
                print(f"   [FLOOR] {ean}: EUR{held_price:.2f} -> EUR{floor:.2f} "
                      f"(supplier price rose, lifted to minimum)")
        if lifted:
            print(f"[FLOOR] Lifted {len(lifted)} frozen article(s) back to their minimum price")
        return lifted

    def clamp_frozen_to_normal_price(self, frozen: dict) -> list:
        """
        Counterpart to clamp_frozen_to_floor: lower any frozen article that
        sits ABOVE its own current normal price back down to that price.
        Modifies `frozen` in place, returns (ean, old_price, new_price) tuples.

        Why: a frozen price is held forever and, until now, was only ever
        revised UPWARDS. So when B-Living LOWERS a purchase price, the frozen
        article keeps its old, now too-high price. Nothing corrects that while
        it stays frozen.

        That is not extra margin - it is a leftover from an old cost basis. The
        normal price is by definition what we would ask for that article at its
        current purchase price, so coming back down to it gives up nothing we
        would otherwise have charged.

        Measured on 29 July over 58 snapshots of frozen.json (1-28 July):
        10 of 155 frozen articles sat above their own normal price, on average
        EUR2.66 too high (one B-Living price drop on a whole folie range hit
        four of them at once). They lost the buybox far more often than the
        rest: 80% had 5+ buybox flips against 33% for the others, averaging
        12.9 flips against 3.8. The cycle was: hold too high -> lose the buybox
        -> auto-unfreeze next day -> grind back down -> win -> freeze -> repeat.

        Note we assign the FRESH klantprijs directly instead of inverting
        calculate_klantprijs_for_target_price(normal_price). The fresh
        klantprijs IS the value that produces the normal price, so this is
        exact and idempotent; going through the inverse would round a cent up
        and re-trigger this same correction on every following run.
        """
        lowered = []
        for ean, held_klantprijs in list(frozen.items()):
            fresh_klantprijs = self.bliving_klantprijzen.get(ean)
            if fresh_klantprijs is None:
                continue
            normal_price = self.calculate_normal_price(fresh_klantprijs)
            held_price = self.calculate_normal_price(held_klantprijs)
            if held_price > normal_price + 0.005:
                frozen[ean] = fresh_klantprijs
                lowered.append((ean, held_price, normal_price))
                print(f"   [DRIFT] {ean}: EUR{held_price:.2f} -> EUR{normal_price:.2f} "
                      f"(supplier price fell, back to normal price)")
        if lowered:
            print(f"[DRIFT] Lowered {len(lowered)} frozen article(s) to their current normal price")
        return lowered

    def calculate_klantprijs_for_target_price(self, target_price: float) -> float:
        """
        Calculate the klantprijs needed to make Channable produce target_price
        as the selling price.

        Channable uses:
          if klantprijs < 4: price = (klantprijs + 2) * 2.4 + 8
          else: price = klantprijs * 2.4 + 8

        We solve for klantprijs directly from the DESIRED target_price
        (not from a "reduction relative to the original price" - that was
        a bug, since it ignored all previous iterations and always reset
        back to "original price - 0.50").

        The klantprijs has to be whole cents and Channable recomputes the
        price FROM that rounded value, so plain rounding lands the result a
        cent BELOW the target for about a quarter of all targets. Harmless
        for a EUR0.50 step, but NOT when the target IS the minimum price -
        then we publish a cent under the floor, which breaks Peter's hard
        rule. The audit safety net caught exactly this on its first live run
        (27 July): 5 articles at EUR14.79 against a EUR14.80 floor.

        So: round, then nudge up a cent at a time until the round-trip no
        longer undershoots. Never below the requested target, at most a cent
        or two above. Some targets are simply not reachable to the cent -
        EUR14.80 needs klantprijs 2.8333, and the nearest cent that doesn't
        undershoot is 2.84, giving EUR14.82.
        """
        # Try the >= 4 branch first (most products fall here)
        candidate = (target_price - 8) / 2.4
        if candidate >= 4:
            klantprijs = round(max(candidate, 0), 2)
        else:
            # Otherwise use the < 4 branch
            klantprijs = round(max(((target_price - 8) / 2.4) - 2, 0), 2)

        # Round-trip through the real formula and nudge up if we undershot.
        # A cent or two is always enough; the loop bound is just a guard.
        for _ in range(4):
            if self.calculate_normal_price(klantprijs) >= target_price - 0.001:
                break
            klantprijs = round(klantprijs + 0.01, 2)

        return klantprijs

    def generate_reprice_xml(self, output_path: str, adjustments: dict) -> bool:
        """
        Generate XML for Channable import.

        Adjustments dict contains EAN -> NEW_KLANTPRIJS
        Channable will recalculate selling price using its formula
        """
        print(f"\n[XML] Generating repricing XML...")

        # 7 dec 2026 (Peter: "ja bouw en test het maar"): hier werd de
        # B-Living-feed een TWEEDE keer gedownload, zonder retry en zonder
        # terugval. Op 7 dec 11:35 was B-Living vanaf GitHub onbereikbaar: de
        # eerste download viel netjes terug op de bewaarde kopie, maar deze
        # tweede liep vast, dus geen XML (run mislukt). Nu:
        #  - feed van deze run gelukt -> precies die inhoud gebruiken (scheelt
        #    ook een download van enkele MB per run);
        #  - draaien we op de bewaarde kopie -> de vorige repricing_current.xml
        #    van GitHub als basis (alle productvelden), en elke klantprijs
        #    opnieuw zetten: aangepast artikel -> adjustments, anders de
        #    ORIGINELE klantprijs uit de bewaarde kopie (niet de oude aangepaste
        #    waarde uit de vorige XML, anders blijft een verlaging hangen).
        try:
            if self.bliving_feed_bytes:
                root = ET.fromstring(self.bliving_feed_bytes)
            else:
                basis = self._read_previous_xml()
                if basis is None:
                    print("   Error: geen feed van deze run en vorige repricing_current.xml niet te lezen - geen XML")
                    return False
                root = ET.fromstring(basis)
                vul_oude_eans_aan(root)   # vorige XML kan van voor de aanvulling zijn
                hersteld = onbekend = 0
                for product in root.findall('product'):
                    ean = product.findtext('ean', '').strip()
                    # Zonder EAN (B-Living heeft er ~30, niet op bol) of
                    # aangepast: overslaan. De bewaarde kopie is per EAN, dus
                    # alle EAN-loze producten zouden anders dezelfde prijs krijgen.
                    if not ean or ean in adjustments:
                        continue
                    elem = product.find('klantprijs')
                    if elem is None:
                        continue
                    if ean in self.bliving_klantprijzen:
                        elem.text = f"{self.bliving_klantprijzen[ean]:.2f}"
                        hersteld += 1
                    else:
                        onbekend += 1
                print(f"   [XML] B-Living onbereikbaar: opgebouwd uit vorige repricing_current.xml + bewaarde "
                      f"klantprijzen ({hersteld} teruggezet naar origineel, {onbekend} niet in de bewaarde kopie)")

            # Modify klantprijs for adjusted articles
            for product in root.findall('product'):
                ean = product.findtext('ean', '').strip()

                if ean in adjustments:
                    # adjustments[ean] is NEW KLANTPRIJS
                    klantprijs_elem = product.find('klantprijs')
                    if klantprijs_elem is not None:
                        klantprijs_elem.text = f"{adjustments[ean]:.2f}"

            # Write XML
            tree = ET.ElementTree(root)
            tree.write(output_path, encoding='utf-8', xml_declaration=True)

            print(f"   Generated: {output_path}")
            print(f"   Articles adjusted: {len(adjustments)}")
            return True
        except Exception as e:
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _read_previous_xml(self):
        """Huidige repricing_current.xml van GitHub (Contents-API, vers), of None."""
        repo = os.getenv("GITHUB_REPO")
        if not repo:
            return None
        url = f"https://api.github.com/repos/{repo}/contents/repricing_current.xml"
        try:
            headers = dict(self._fresh_headers(url))
            token = os.getenv("GITHUB_TOKEN")
            if token:
                headers["Authorization"] = f"Bearer {token}"
            r = requests.get(url, headers=headers, timeout=60)
            if r.status_code != 200 or not r.content:
                print(f"   [XML] vorige repricing_current.xml niet te lezen (HTTP {r.status_code})")
                return None
            return r.content
        except Exception as e:
            print(f"   [XML] vorige repricing_current.xml niet te lezen ({e})")
            return None

    def upload_to_github(self, file_path: str, github_filename: str = "repricing_current.xml") -> bool:
        """
        Upload file to GitHub repo via Contents API using a Personal Access Token.
        Always overwrites the SAME filename, so the Channable import URL never changes.
        """
        print(f"\n[GITHUB] Uploading {github_filename}...")

        if not os.getenv("GITHUB_TOKEN") or not os.getenv("GITHUB_REPO"):
            print("   Error: GITHUB_TOKEN or GITHUB_REPO not set in .env")
            return False

        try:
            with open(file_path, 'rb') as f:
                inhoud = f.read()
            gelukt, reden = zet_op_github(
                github_filename, inhoud,
                f"Update repricing feed {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        except Exception as e:
            print(f"   Error: {e}")
            return False
        if gelukt:
            print("   Uploaded successfully!" + (f" ({reden})" if reden else ""))
        else:
            print(f"   Error {reden}")
        return gelukt

    def upload_json_to_github(self, data: dict, github_filename: str) -> bool:
        """Upload a small JSON state file to GitHub (used to remember progress between runs)."""
        if not os.getenv("GITHUB_TOKEN") or not os.getenv("GITHUB_REPO"):
            print("   Error: GITHUB_TOKEN or GITHUB_REPO not set in .env")
            return False

        inhoud = json.dumps(data, indent=2).encode('utf-8')
        try:
            gelukt, reden = zet_op_github(
                github_filename, inhoud,
                f"Update {github_filename} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        except Exception as e:
            gelukt, reden = False, str(e)
        if not gelukt:
            print(f"   Error uploading {github_filename}: {reden}")
        return gelukt

    def load_last_published_klantprijzen(self) -> dict:
        """
        Fetch the currently-published repricing_current.xml from GitHub and
        extract the klantprijs that was last used per EAN. This lets a fresh,
        stateless run (e.g. a GitHub Actions run with no memory of previous
        runs) continue reducing prices from where the last run left off.
        """
        return lees_statusbestand("repricing_current.xml", "xml")

    def load_big_gap(self) -> dict:
        """
        Fetch big_gap.json from GitHub: {ean: remaining_big_steps}.

        EANs in here are far more expensive than the current buybox winner
        (>= EUR10 detected during a periodic local check). While present in
        this file, they are exempt from the daily reset - they keep
        continuing from their last published price, day after day, instead
        of snapping back to the fresh normal price every morning (which
        would erase all progress before ever reaching the competitor).
        remaining_big_steps > 0 -> take EUR10 steps; == 0 -> fine EUR0.50
        steps, but still exempt from the daily reset until a local check
        removes the EAN (because it won the buybox, or the gap has closed).
        """
        return lees_statusbestand("big_gap.json", dict)

    def load_no_competitor(self) -> set:
        """
        Fetch no_competitor.json from GitHub: a flat list of EANs (like
        master_tracked.json) for which a live buybox check returns
        "no product url in search results" or, since late November 2026,
        "search status 404" (two mornings in a row, see VERBORGEN_FILE).

        IMPORTANT - what that error actually means: NOT that the article is
        delisted. It means bol.com's search yields no product page because
        there is no ACTIVE seller at all. We are the only seller, and our own
        offer sits at "Niet te koop" precisely because it's too expensive.
        (Confirmed by Peter on 25 July in the seller account: the articles are
        simply there, status "Niet te koop", no buybox.) Do not "clean up"
        these EANs on the assumption they're dead listings - that assumption
        is what kept them stuck.

        Old behaviour these EANs fell into: not in frozen.json (there's never
        a win to confirm) and not in big_gap.json (no competitor price, so no
        gap to measure), so they landed in the NORMAL branch - where every new
        calendar day resets their price back to the fresh full B-Living
        klantprijs. They'd drop EUR0.50 per cloud run, but every morning the
        price sprang back to (nearly) full, re-triggering the exact
        "too expensive / Niet te koop" state. They could never work their way
        out.

        Semantics here: exempt from the daily reset (same principle as
        big_gap.json) but with NORMAL EUR0.50 steps - there is no competitor
        gap to close, only the minimum price as the end point. So they descend
        day after day until they hit the floor, instead of resetting.

        Deliberately a SEPARATE file, not folded into big_gap.json: that file
        also drives the EUR10 step counter and the vliegengordijn exclusion,
        neither of which applies here.
        """
        return set(lees_statusbestand("no_competitor.json", list))

    def load_state(self) -> dict:
        """Fetch state.json from GitHub (tracks the date of the last repricing run)."""
        return lees_statusbestand("state.json", dict)

    def load_master_tracked(self) -> list:
        """
        Fetch master_tracked.json from GitHub: every EAN that has EVER
        appeared in a daily "no buybox" CSV, ever-growing, never shrinking
        on its own.

        Why this exists: Peter's daily CSV export is Bol.com's own
        buybox-status snapshot at ONE moment. Buybox can flip back and
        forth during the day (seen live: a EUR0.95 gap flipping status
        multiple times across consecutive days). Previously, an EAN that
        was actively being reduced yesterday but simply happened to be
        absent from TODAY's fresh CSV (because it looked "won" at that one
        export moment) would silently fall out of `adjustments` entirely -
        no longer frozen (never confirmed as a real win), no longer in
        today's CSV, no longer in big_gap - and revert straight back to the
        full undiscounted price with zero tracking, undoing all progress.
        (Found and confirmed live for EAN 8716522107326 on 19 July - it was
        in the CSV on 18 July, absent on 19 July despite still lacking the
        buybox with only a EUR0.95 gap.)

        Fix: once an EAN is EVER seen in any day's CSV, it stays in this
        master list and keeps being actively reduced regardless of whether
        later daily CSVs include it - UNTIL a local buybox check actually
        CONFIRMS a win (moves it to frozen.json, which is the only proper
        way an EAN should leave active tracking).
        """
        return lees_statusbestand("master_tracked.json", list)

    def audit_tracking_consistency(self, adjustments: dict, frozen: dict, big_gap: dict,
                                    master_tracked: set,
                                    no_competitor: set = frozenset()) -> list:
        """
        Automatic daily/every-run consistency audit (Peter's request, 19 July,
        after having to manually discover a silent-tracking-loss bug himself -
        this exists so that class of bug gets caught by the tool itself from
        now on, not by him noticing a stuck price).

        Takes the values already computed this run (rather than re-fetching
        frozen/big_gap/master_tracked/adjustments fresh from GitHub) - partly
        for efficiency, but mainly because raw.githubusercontent.com has a
        few minutes of CDN lag after an upload, which caused confusing
        false-stale-reads during testing earlier this project. Using the
        in-memory values this run already computed avoids that entirely.

        Checks:
          1. No EAN should be in BOTH frozen.json and big_gap.json at once
             (they're meant to be mutually exclusive states).
          2. No EAN should currently have a REDUCED (non-full) klantprijs
             while being absent from every tracking list
             (master_tracked/frozen/big_gap/no_competitor) - that exact pattern is what a
             silent tracking-loss bug looks like (the bug that hit EAN
             8716522107326 on 19 July).

        Returns a list of human-readable issue strings (empty if all clear).
        Also uploads the report to audit_report.json on GitHub so Peter or a
        future session can see the history of what was found each run.
        """
        issues = []

        overlap = set(frozen.keys()) & set(big_gap.keys())
        if overlap:
            issues.append(f"CONFLICT: {len(overlap)} EAN(s) in BOTH frozen.json and "
                           f"big_gap.json: {sorted(overlap)}")

        all_tracked = (master_tracked | set(frozen.keys()) | set(big_gap.keys())
                       | set(no_competitor))
        untracked_reductions = []
        for ean, kp in adjustments.items():
            if ean not in self.bliving_klantprijzen:
                continue
            fresh_kp = self.bliving_klantprijzen[ean]
            if kp < fresh_kp - 0.01 and ean not in all_tracked:
                untracked_reductions.append(ean)
        if untracked_reductions:
            issues.append(f"UNTRACKED REDUCTION: {len(untracked_reductions)} EAN(s) have a "
                           f"reduced price but aren't in "
                           f"master_tracked/frozen/big_gap/no_competitor - "
                           f"this is the exact silent-tracking-loss pattern found on 19 July: "
                           f"{sorted(untracked_reductions)}")

        # Safety net alongside clamp_frozen_to_floor: nothing in the whole feed
        # may be published under its current floor, no matter which path put it
        # there. One known path stays uncovered by the active fix - the
        # last_published price held after a failed buybox check. That one gets
        # clamped again on the next cloud run, so the window is small, but this
        # check catches it AND any future path that doesn't exist yet, and
        # leaves a trace in audit_report.json.
        below_floor = []
        for ean, kp in adjustments.items():
            if ean not in self.bliving_klantprijzen:
                continue
            floor = self.calculate_minimum_price(self.bliving_klantprijzen[ean])
            price = self.calculate_normal_price(kp)
            # 0.005, not 0.01 - see clamp_frozen_to_floor: a full-cent margin
            # lets exactly-one-cent-under slip past, unreliably at that.
            if price < floor - 0.005:
                below_floor.append(f"{ean} (EUR{price:.2f} < floor EUR{floor:.2f})")
        if below_floor:
            issues.append(f"BELOW MINIMUM PRICE: {len(below_floor)} EAN(s) would be "
                           f"published under their current floor - we never sell below "
                           f"the minimum price: {sorted(below_floor)}")

        from datetime import datetime as _dt
        report = {
            "checked_at": _dt.now().isoformat(),
            "issues_found": len(issues),
            "issues": issues,
        }
        self.upload_json_to_github(report, "audit_report.json")

        if issues:
            print(f"\n[AUDIT] {len(issues)} issue(s) found:")
            for issue in issues:
                print(f"   - {issue}")
        else:
            print(f"\n[AUDIT] No consistency issues found")

        return issues

    def remove_eans_from_csv(self, eans) -> bool:
        """
        Remove newly-frozen (buybox-won) EANs from bolcom_productinformatie.csv
        on GitHub.

        Why: the cloud run's auto-unfreeze treats "frozen EAN present in the
        no-buybox CSV" as proof the buybox was lost again. That signal is only
        valid when the CSV is FRESHER than the freeze - but same-day freezes
        (match_prices/sync_buybox run AFTER the morning CSV export) leave the
        EAN in a CSV that predates the win. Confirmed damage on 20 July: every
        sync's new winners since 15 July were unfrozen again by the next cloud
        run (+26 frozen -> 26 wiped, +40 -> 40 wiped, etc.). Removing the EAN
        from the CSV at freeze time keeps the overlap signal truthful.
        """
        if not eans:
            return True
        eans = set(eans)

        github_token = os.getenv("GITHUB_TOKEN")
        github_repo = os.getenv("GITHUB_REPO")
        if not github_token or not github_repo:
            print("   Error: GITHUB_TOKEN or GITHUB_REPO not set in .env")
            return False

        api_url = f"https://api.github.com/repos/{github_repo}/contents/bolcom_productinformatie.csv"
        headers = {
            "Authorization": f"Bearer {github_token}",
            "Accept": "application/vnd.github+json"
        }

        try:
            # Via _get_with_retries: die zet de verse-lees-headers als csv_path
            # een Contents-API-URL is (zie _fresh_headers - raw kan verouderd zijn)
            raw = self._get_with_retries(self.csv_path).text
            lines = raw.rstrip("\n").split("\n")

            header_cols = next(csv.reader([lines[0]], delimiter=';'))
            try:
                ean_idx = [c.strip().strip('"').upper() for c in header_cols].index("EAN")
            except ValueError:
                print("   [WARN] No EAN column found in CSV header - not removing anything")
                return False

            kept = [lines[0]]
            removed = 0
            for line in lines[1:]:
                try:
                    row = next(csv.reader([line], delimiter=';'))
                except StopIteration:
                    kept.append(line)
                    continue
                if len(row) > ean_idx and row[ean_idx].strip() in eans:
                    removed += 1
                else:
                    kept.append(line)

            if not removed:
                return True

            content_b64 = base64.b64encode("\n".join(kept).encode("utf-8")).decode("utf-8")
            sha = None
            get_r = requests.get(api_url, headers=headers, timeout=15)
            if get_r.status_code == 200:
                sha = get_r.json().get("sha")
            payload = {
                "message": f"Remove {removed} newly-frozen EAN(s) from CSV (buybox won - prevents same-day auto-unfreeze)",
                "content": content_b64
            }
            if sha:
                payload["sha"] = sha
            r = requests.put(api_url, headers=headers, json=payload, timeout=30)
            ok = r.status_code in (200, 201)
            print(f"   Removed {removed} frozen EAN(s) from CSV on GitHub: {'ok' if ok else r.status_code}")
            return ok
        except Exception as e:
            print(f"   Error removing EANs from CSV: {e}")
            return False

    def load_frozen_eans(self) -> dict:
        """
        Fetch frozen.json from GitHub: {ean: klantprijs} for EANs that have
        been confirmed (via a manual/local buybox check, since the automated
        cloud job can't check live buybox status - bol.com blocks datacenter
        IPs) to have already won the buybox. These are held at their current
        klantprijs indefinitely - never reduced further, never bumped back up
        (bumping up could immediately lose the buybox again).
        """
        return lees_statusbestand("frozen.json", dict)

    _MAANDEN = {m: i for i, m in enumerate(
        "januari februari maart april mei juni juli augustus september "
        "oktober november december".split(), 1)}

    @classmethod
    def _levertijd_dagen(cls, tekst):
        """
        "Uiterlijk 9 september in huis" / "Morgen in huis" -> aantal dagen
        vanaf vandaag. Geeft None als er niets te lezen valt.

        Waarom levertijd meetellen: uit de meting van 2 september blijkt dit
        de sterkste voorspeller of een prijsverhoging het koopblok overleeft.
        Tegen een TRAGERE concurrent hielden we het 3 van 3; tegen een even
        snelle of snellere 12-20%. Ons prijsverschil compenseert daar het
        levertijdnadeel (wij 3-5 werkdagen tegen concurrenten die morgen
        leveren), dus dat verschil weghalen kost het koopblok.
        """
        if not tekst:
            return None
        from datetime import datetime as _dt
        if "morgen" in tekst.lower():
            return 1
        m = re.match(r"(\d{1,2})\s+(\w+)", tekst)
        if not m or m.group(2).lower() not in cls._MAANDEN:
            return None
        try:
            nu = _dt.now()
            doel = _dt(nu.year, cls._MAANDEN[m.group(2).lower()], int(m.group(1)))
            if (doel - nu).days < -180:      # jaarwisseling
                doel = doel.replace(year=nu.year + 1)
            return (doel - nu).days + 1
        except ValueError:
            return None

    def check_all_offers(self, ean: str, session: requests.Session) -> dict:
        """
        Read EVERY seller and price for one EAN from bol.com's price-overview
        page - also when WE hold the buybox.

        For weeks both projects assumed this was impossible: the product page
        only shows the buybox holder, so margin recovery had to be guesswork
        (raise the price, wait 90 minutes, see if the buybox survived). That
        assumption was wrong. Behind the "Bij N partners verkrijgbaar" link
        sits /nl/nl/prijsoverzicht/<slug>/<id>/, plain server-rendered HTML
        that lists all offers. Found by BE on 1 September after Peter asked
        why we couldn't just click through in his browser.

        Parsing note: read price and seller with SEPARATE patterns. On a
        discounted offer there is text between them ("De adviesprijs is ...
        Je bespaart 3%."), which breaks a single combined pattern. The
        screen-reader sentence is used because it is far more stable than the
        visual price markup.

        Returns {'found': bool, 'offers': [(price, seller), ...] sorted by
        price, 'others': same without our own listing}.
        """
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        try:
            search = session.get(f"https://www.bol.com/nl/nl/s/?searchtext={ean}",
                                 headers=headers, timeout=15)
            urls = re.findall(r'"(/nl/nl/p/[^"]+)"', search.text)
            if not urls:
                return {"found": False, "error": "no product url in search results"}
            m = re.search(r"/p/([^/]+)/(\d+)", urls[0])
            if not m:
                return {"found": False, "error": "no slug/id in product url"}
            page = session.get(
                f"https://www.bol.com/nl/nl/prijsoverzicht/{m.group(1)}/{m.group(2)}/"
                f"?sort=price&sortOrder=asc", headers=headers, timeout=15)
            if page.status_code != 200:
                return {"found": False, "error": f"overview status {page.status_code}"}

            offers = []
            for seg in page.text.split('data-testid="offer-compare-item"')[1:]:
                pm = re.search(r"De prijs van dit product is (\d+) euro(?: en (\d+) cent)?", seg)
                if not pm:
                    continue
                vm = re.search(r"Verkocht door ([^.<|]{2,60})", seg)
                lv = (re.search(r"[Uu]iterlijk\s+(\d{1,2}\s+\w+)\s+in huis", seg)
                      or re.search(r"([Mm]orgen)\s+in huis", seg))
                offers.append((int(pm.group(1)) + int(pm.group(2) or 0) / 100,
                               (vm.group(1).strip() if vm else "?"),
                               self._levertijd_dagen(lv.group(1) if lv else None)))
            if not offers:
                return {"found": False, "error": "no offers parsed"}
            offers.sort()
            others = [o for o in offers if not o[1].lower().startswith("tiptopshop")]
            ours = [o for o in offers if o[1].lower().startswith("tiptopshop")]
            return {"found": True, "offers": offers, "others": others,
                    "our_delivery": (ours[0][2] if ours else None)}
        except Exception as exc:
            return {"found": False, "error": f"{type(exc).__name__}: {exc}"}

    def check_buybox(self, ean: str, session: requests.Session, seller_name: str = "Tiptopshop") -> dict:
        """
        Check the LIVE buybox status for one EAN by reading Bol.com's own
        public product page (no API key needed - just the structured
        schema.org JSON-LD data that's on every product page for SEO).

        1. Search bol.com for the EAN to find the product page URL.
        2. Fetch that product page and parse its JSON-LD blocks.
        3. Find the variant matching this EAN (gtin13) and read its
           offers.seller.name - that's whoever currently "wins" the buybox.

        Returns: {'found': bool, 'has_buybox': bool, 'price': float, 'seller': str}
        or {'found': False, 'error': '...'} if anything didn't resolve.
        """
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

        try:
            search_r = session.get(f"https://www.bol.com/nl/nl/s/?searchtext={ean}", headers=headers, timeout=15)
            if search_r.status_code != 200:
                return {"found": False, "error": f"search status {search_r.status_code}"}

            urls = re.findall(r'"(/nl/nl/p/[^"]+)"', search_r.text)
            if not urls:
                return {"found": False, "error": "no product url in search results"}
            product_url = "https://www.bol.com" + urls[0]

            product_r = session.get(product_url, headers=headers, timeout=15)
            if product_r.status_code != 200:
                return {"found": False, "error": f"product page status {product_r.status_code}"}

            blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', product_r.text, re.DOTALL)
            for block in blocks:
                try:
                    data = json.loads(block)
                except Exception:
                    continue
                candidates = data.get("hasVariant", [data]) if isinstance(data, dict) else []
                for c in candidates:
                    if c.get("gtin13") == ean:
                        offers = c.get("offers", {})
                        seller = offers.get("seller", {}).get("name", "")
                        # Geen (bruikbare) prijs in de JSON-LD = geen bruikbare
                        # check. Op 5 okt stond er bij één artikel een aanbod
                        # zonder prijs; alle aanroepers doen float(price), dus
                        # de hele ochtend-snelstart crashte op dat ene artikel
                        # (TypeError) vóór de XML. Als mislukte check
                        # teruggeven: dan slaan snelstart en sync alleen dit
                        # artikel over, zoals bij elke andere mislukte check.
                        try:
                            float(offers.get("price"))
                        except (TypeError, ValueError):
                            return {"found": False, "error": "no price in JSON-LD"}
                        return {
                            "found": True,
                            "price": offers.get("price"),
                            "seller": seller,
                            "has_buybox": seller.lower() == seller_name.lower(),
                        }
            return {"found": False, "error": "ean not found in JSON-LD"}
        except Exception as e:
            return {"found": False, "error": str(e)}

    def run_single_iteration_stateless(self, check_buybox_live: bool = True) -> tuple:
        """
        Stateless version of run_iteration, meant to be triggered by an external
        scheduler (e.g. GitHub Actions cron) where no Python process stays running
        and no in-memory state survives between runs.

        Instead of tracking 'current_price' in memory, it reads the klantprijs
        values from the LAST PUBLISHED repricing_current.xml as the starting
        point for one more €0.50 reduction step. If it's a new calendar day
        (tracked via state.json), it resets to the fresh B-Living klantprijs
        instead of continuing yesterday's reduced prices.

        If check_buybox_live is True, each EAN's actual buybox status is checked
        against Bol.com's public product page before deciding what to do:
          - Has buybox already -> HOLD the current price (don't reduce further,
            and don't bump back up either - jumping back to the normal price
            could immediately lose the buybox again to whoever is still low).
          - Does not have buybox -> reduce by another €0.50 as before.

        Returns: (adjustments dict EAN->new_klantprijs, new_state dict, buybox_won list)
        """
        from datetime import date
        today_str = date.today().isoformat()

        state = self.load_state()
        is_new_day = state.get('date') != today_str

        # Always load last_published (not just when continuing within the
        # same day) - big-gap EANs need their last position regardless of
        # day, since they're exempt from the daily reset (see big_gap below).
        last_published = self.load_last_published_klantprijzen()
        frozen = self.load_frozen_eans()
        big_gap = self.load_big_gap()
        no_competitor = self.load_no_competitor()
        master_tracked = set(self.load_master_tracked())

        # Auto-unfreeze: if a frozen EAN reappears in today's "no buybox" CSV,
        # that's bol.com's OWN data telling us we lost the buybox again - no
        # live scraping needed to know this. Resume reducing it from its
        # frozen (held) price rather than jumping back to the full price.
        lost_via_csv = set(frozen.keys()) & set(self.products.keys())
        for ean in lost_via_csv:
            last_published[ean] = frozen.pop(ean)
        if lost_via_csv:
            print(f"[STATELESS] Auto-unfroze {len(lost_via_csv)} EAN(s) that reappeared "
                  f"in today's CSV (lost buybox again): {sorted(lost_via_csv)}")
            self.upload_json_to_github(frozen, "frozen.json")

        # Frozen prices are held indefinitely, so they're the one path that
        # never re-checks its own bounds - see clamp_frozen_to_floor (purchase
        # price rose) and clamp_frozen_to_normal_price (purchase price fell).
        frozen_changed = self.clamp_frozen_to_floor(frozen)
        frozen_changed += self.clamp_frozen_to_normal_price(frozen)
        if frozen_changed:
            self.upload_json_to_github(frozen, "frozen.json")

        # Grow master_tracked with today's CSV + anything just auto-unfrozen.
        # This list only ever grows (until an EAN is CONFIRMED won via
        # frozen.json) - an EAN dropping out of a single day's CSV is not
        # reliable proof of a win (bol.com's own buybox status can flip
        # within a day), so we never let that alone erase active tracking.
        new_master_tracked = master_tracked | set(self.products.keys()) | lost_via_csv
        if new_master_tracked != master_tracked:
            self.upload_json_to_github(sorted(new_master_tracked), "master_tracked.json")
        master_tracked = new_master_tracked

        print(f"\n[STATELESS] New day reset: {is_new_day} (last state date: {state.get('date')})")
        print(f"[STATELESS] Frozen (buybox already won) EANs: {len(frozen)}")
        print(f"[STATELESS] Big-gap (>=EUR10 behind, exempt from daily reset) EANs: {len(big_gap)}")
        print(f"[STATELESS] No-competitor (no active seller, exempt from daily reset) EANs: {len(no_competitor)}")
        print(f"[STATELESS] Master-tracked (ever seen in a CSV) EANs: {len(master_tracked)}")

        session = requests.Session()

        adjustments = {}
        at_minimum = 0
        buybox_won = []
        buybox_checks_failed = 0

        # Frozen, big-gap, AND master-tracked EANs must all be processed even
        # if they've dropped out of today's CSV (expected - once an EAN wins
        # the buybox, or is deep into a big-gap recovery, or bol.com's own
        # snapshot just happened to miss it that one day, Peter's daily
        # "no buybox" export doesn't necessarily still include it). Without
        # this union, those EANs would silently disappear from `adjustments`,
        # and the next XML generation would revert them to the fresh,
        # undiscounted B-Living price - undoing all progress. (This bug
        # actually happened twice: to EAN 8716522110005 on 1 July - fixed by
        # adding frozen to the union - and to EAN 8716522107326 on 19 July,
        # which was never frozen at all, just a plain active EAN that
        # vanished from one day's CSV - fixed by adding master_tracked.)
        all_eans = (master_tracked | set(self.products.keys()) | set(frozen.keys())
                    | set(big_gap.keys()) | no_competitor)

        big_gap_steps_taken = 0

        for i, ean in enumerate(all_eans):
            if ean not in self.bliving_klantprijzen:
                continue

            # Frozen: confirmed buybox winner (via manual/local check) - hold steady, skip everything else
            if ean in frozen:
                adjustments[ean] = frozen[ean]
                buybox_won.append(ean)
                continue

            original_klantprijs = self.bliving_klantprijzen[ean]
            minimum_price = self.calculate_minimum_price(original_klantprijs)

            in_big_gap = ean in big_gap
            if in_big_gap:
                # Exempt from the daily reset - always continue from wherever
                # it was last, big-step or fine-step, day after day, until a
                # local check wins it (-> frozen) or removes it (gap closed).
                baseline_klantprijs = last_published.get(ean, original_klantprijs)
                step = 10.0 if big_gap[ean] > 0 else 0.50
                if big_gap[ean] > 0:
                    big_gap[ean] -= 1
                    big_gap_steps_taken += 1
            elif ean in no_competitor:
                # No active seller at all (our own offer is "Niet te koop"
                # because it's too expensive). Exempt from the daily reset -
                # deliberately NOT `original_klantprijs if is_new_day`, since
                # that morning snap-back to the full price is exactly what
                # kept these stuck. Normal EUR0.50 steps: there's no
                # competitor gap to close, just the minimum price as the end
                # point.
                baseline_klantprijs = last_published.get(ean, original_klantprijs)
                step = 0.50
            else:
                # Normal EAN: continue within the day, or reset fresh on a new day
                baseline_klantprijs = original_klantprijs if is_new_day else last_published.get(ean, original_klantprijs)
                step = 0.50

            has_buybox = False
            if check_buybox_live:
                result = self.check_buybox(ean, session)
                if result.get("found"):
                    has_buybox = result.get("has_buybox", False)
                    if has_buybox:
                        buybox_won.append(ean)
                else:
                    buybox_checks_failed += 1
                    if buybox_checks_failed <= 3:
                        print(f"   [DEBUG] Buybox check failed for {ean}: {result.get('error')}")
                time.sleep(0.3)  # be polite to bol.com, avoid hammering their servers

            if has_buybox:
                # Already winning - hold the price steady, don't reduce further
                # (and don't jump back up, that could lose the buybox again)
                adjustments[ean] = baseline_klantprijs
                continue

            current_selling_price = self.calculate_normal_price(baseline_klantprijs)
            new_selling_price = current_selling_price - step
            if new_selling_price < minimum_price:
                new_selling_price = minimum_price
                at_minimum += 1

            adjustments[ean] = self.calculate_klantprijs_for_target_price(new_selling_price)

        if big_gap_steps_taken:
            print(f"Big-gap EUR10 steps taken this run: {big_gap_steps_taken}")
        self.upload_json_to_github(big_gap, "big_gap.json")

        print(f"Adjustments: {len(adjustments)} articles")
        print(f"At minimum price: {at_minimum} articles")
        if check_buybox_live:
            print(f"Buybox already won (held steady): {len(buybox_won)} articles")
            print(f"Buybox check failed (treated as not-won): {buybox_checks_failed} articles")

        self.audit_tracking_consistency(adjustments, frozen, big_gap, master_tracked,
                                        no_competitor)

        new_state = {"date": today_str}
        return adjustments, new_state, buybox_won

    def match_competitor_prices(self, undercut: float = 0.02) -> dict:
        """
        Morning fast-start (Peter's proposal, 19 July): instead of grinding
        down from the full price by EUR0.50/EUR10 steps over many hours,
        immediately match (just barely undercut) whoever currently holds the
        buybox for every active EAN, the moment a fresh CSV is uploaded.
        Peter's estimate: this alone should win the buybox on ~80% of
        articles immediately, since price was often the only disadvantage.

        Must run from a residential connection (same limitation as all
        buybox-checking) - not usable from the GitHub Actions cloud job.
        Meant to be run once each morning, right after Peter uploads a fresh
        CSV, before/instead of the regular hourly cloud iteration for that
        first cycle. The regular hourly automation then continues normally
        from wherever this leaves things (EUR0.50 fine-tuning for anything
        that still doesn't win even at the matched price, capped by the
        same minimum-price floor as always - never goes below it).

        Also covers EANs already in big_gap.json - matching directly can
        resolve a large gap in one shot instead of needing several EUR10
        steps, so those are checked here too and removed from big_gap.json
        if resolved.

        Returns a dict with counts: {'matched': int, 'already_won': int,
        'at_minimum': int, 'failed': int}.
        """
        frozen = self.load_frozen_eans()
        big_gap = self.load_big_gap()
        no_competitor = self.load_no_competitor()
        master_tracked = set(self.load_master_tracked())
        last_published = self.load_last_published_klantprijzen()

        # This run republishes every frozen price into the XML as well, so it
        # must not carry a stale one - neither under its floor nor above its
        # own current normal price.
        frozen_lifted = self.clamp_frozen_to_floor(frozen)
        frozen_lifted += self.clamp_frozen_to_normal_price(frozen)

        # no_competitor hoort er zelf ook bij: anders valt een EAN dat alleen
        # daar staat uit de XML en springt het terug naar de volle prijs.
        candidates = (set(self.products.keys()) | big_gap.keys() | master_tracked
                      | no_competitor) - set(frozen.keys())
        candidates = {ean for ean in candidates if ean in self.bliving_klantprijzen}

        session = requests.Session()
        adjustments = {}
        newly_won = {}
        at_minimum = 0
        failed = 0
        verborgen = set()       # verbergt bol vanochtend (zie VERBORGEN_FILE)
        weer_te_zien = set()    # stond op no_competitor, heeft weer een productpagina

        print(f"\n[MATCH] Checking {len(candidates)} active EAN(s) for immediate price-matching...")

        for i, ean in enumerate(candidates):
            result = self.check_buybox(ean, session)
            if not result.get("found"):
                failed += 1
                # No search result at all means there is no active seller - our
                # own offer is "Niet te koop" because it's too expensive.
                # Remember it; after two mornings in a row it goes on
                # no_competitor, so the cloud run exempts it from the daily
                # reset and keeps stepping it down (see load_no_competitor).
                # ONLY these errors: a timeout or rate-limit must never land
                # here, or a temporary glitch would permanently exempt an
                # article from the daily reset.
                if result.get("error") in VERBORGEN_FOUTEN:
                    verborgen.add(ean)
                # Hold the last published (reduced) klantprijs instead of
                # dropping the EAN from `adjustments` - a dropped EAN gets
                # regenerated at the fresh FULL klantprijs, silently
                # reverting all progress. (Hit BE on 22 July: 60 rate-limited
                # checks -> 60 articles briefly published at full price.)
                if ean in last_published:
                    adjustments[ean] = last_published[ean]
                time.sleep(0.3)
                continue

            # A product page resolved, so there IS an active seller again -
            # this EAN no longer belongs on the no-competitor list.
            if ean in no_competitor:
                no_competitor.discard(ean)
                weer_te_zien.add(ean)

            if result.get("has_buybox"):
                # Already winning right now - freeze it instead of matching.
                # Use the canonical inverse, NOT a hand-rolled (price-8)/2.4:
                # that ignores the <4 branch, so any winning price whose
                # klantprijs lands under 4 was stored 2 too high, and Channable
                # then republished the article at (kp+2)*2.4+8 - exactly EUR4.80
                # above the price we had just won at. It promptly lost the
                # buybox, ground back down, won, froze too high again... Found
                # on 30 July: 4 frozen articles sat EUR4.80 over their winning
                # price, and three of them were the worst flippers in the whole
                # set (21, 17 and 13 buybox changes in four weeks).
                price = float(result.get("price"))
                newly_won[ean] = self.calculate_klantprijs_for_target_price(price)
                big_gap.pop(ean, None)
                time.sleep(0.3)
                continue

            competitor_price = float(result.get("price"))
            fresh_kp = self.bliving_klantprijzen[ean]
            minimum_price = self.calculate_minimum_price(fresh_kp)

            target_price = competitor_price - undercut
            if target_price < minimum_price:
                target_price = minimum_price
                at_minimum += 1

            adjustments[ean] = self.calculate_klantprijs_for_target_price(target_price)
            big_gap.pop(ean, None)  # resolved directly, no need for step-based tracking anymore
            time.sleep(0.3)

            if (i + 1) % 50 == 0:
                print(f"   {i+1}/{len(candidates)} checked...")

        # Twee ochtenden achter elkaar verborgen: naar de bodem laten zakken.
        # Mislukt het lezen, dan vandaag niets toevoegen; de snelstart gaat door.
        from datetime import date
        try:
            bestand = lees_statusbestand(VERBORGEN_FILE, dict, api_eerst=True)
        except SystemExit:
            bestand = None
        nieuw, verborgen_nu, melding = nieuw_verborgen(date.today(), verborgen, bestand, no_competitor)
        no_competitor |= nieuw
        for ean in nieuw:
            big_gap.pop(ean, None)   # anders stappen van EUR10 i.p.v. EUR0,50
        print(f"[MATCH] Verborgen door bol: {len(verborgen)}; {melding}")

        # Newly-won EANs must be merged into frozen BEFORE the XML is
        # generated: the match loop deliberately skips winners (they go to
        # newly_won, not adjustments), so without this merge the XML would
        # contain the fresh FULL klantprijs for exactly the articles that
        # just won - reverting their winning price at Channable's next
        # import. (Found live on 21 July: 92 BE winners were briefly
        # published at full price this way.)
        frozen.update(newly_won)

        # Frozen EANs still need to be included so the XML holds their price too
        for ean, kp in frozen.items():
            adjustments[ean] = kp

        output_dir = Path(__file__).resolve().parent.parent / "output"
        output_dir.mkdir(exist_ok=True)
        xml_path = str(output_dir / "repricing_current.xml")
        # Alleen uploaden als de XML echt gemaakt is: anders zou het OUDE
        # bestand in output/ (van een eerdere run) online gezet worden en
        # prijzen terugdraaien (gevonden 7 dec 2026).
        if self.generate_reprice_xml(xml_path, adjustments):
            self.upload_to_github(xml_path, "repricing_current.xml")
        else:
            print("   [XML] niet gemaakt - NIET geupload; Channable houdt de vorige prijzen")

        # Split deliberately: a floor lift with no new winners must still be
        # saved, but only actual winners get removed from the CSV.
        if newly_won or frozen_lifted:
            self.upload_json_to_github(frozen, "frozen.json")
        if newly_won:
            self.remove_eans_from_csv(set(newly_won))

        self.upload_json_to_github(big_gap, "big_gap.json")

        # Winners are handled by frozen.json - they must never also sit on the
        # no-competitor list (that would keep stepping a won price down).
        no_competitor -= set(newly_won)
        self.upload_json_to_github(sorted(no_competitor), "no_competitor.json")
        self.upload_json_to_github(verborgen_nu, VERBORGEN_FILE)
        # Van de lijst af maar niet gewonnen: moet gevolgd blijven, anders
        # zet de volgende cloudrun hem op de volle prijs.
        kwijt = weer_te_zien - set(newly_won) - master_tracked
        if kwijt:
            self.upload_json_to_github(sorted(master_tracked | kwijt), "master_tracked.json")

        self.upload_json_to_github({"date": date.today().isoformat()}, "state.json")

        print(f"\n[MATCH] Matched (undercut competitor): {len(adjustments) - len(frozen)}")
        print(f"[MATCH] Already winning (frozen now): {len(newly_won)}")
        print(f"[MATCH] Hit minimum price floor: {at_minimum}")
        print(f"[MATCH] Check failed: {failed}")
        print(f"[MATCH] No competitor (no active seller, exempt from daily reset): {len(no_competitor)}")

        return {
            "matched": len(adjustments) - len(frozen),
            "already_won": len(newly_won),
            "at_minimum": at_minimum,
            "failed": failed,
        }

    def run_iteration(self, iteration: int) -> dict:
        """
        Run one iteration of repricing.

        For each article without buybox: reduce SELLING PRICE by €0.50
        Never go below minimum (× 1.9 + 8.5)

        Returns: dict of EAN -> NEW_KLANTPRIJS (for XML, Channable will recalculate)
        """
        print(f"\n{'='*70}")
        print(f"ITERATION {iteration} - {datetime.now().strftime('%H:%M:%S')}")
        print(f"{'='*70}")

        adjustments = {}
        articles_to_adjust = 0
        at_minimum = 0

        for ean, product in self.products.items():
            if ean not in self.bliving_klantprijzen:
                continue

            klantprijs = self.bliving_klantprijzen[ean]
            normal_price = self.calculate_normal_price(klantprijs)
            minimum_price = self.calculate_minimum_price(klantprijs)

            # All articles in this list don't have buybox
            has_buybox = False

            if not has_buybox:
                # Calculate new SELLING PRICE: current - €0.50
                current_price = product.get('current_price') or normal_price
                new_selling_price = current_price - 0.50

                # Check minimum
                if new_selling_price < minimum_price:
                    new_selling_price = minimum_price
                    action = "AT_MINIMUM"
                    at_minimum += 1
                else:
                    action = "REDUCED"

                # INVERSE: calculate new klantprijs that produces this selling price
                new_klantprijs = self.calculate_klantprijs_for_target_price(new_selling_price)

                # Store NEW KLANTPRIJS for XML (Channable will recalculate price)
                adjustments[ean] = new_klantprijs

                product['current_price'] = new_selling_price
                articles_to_adjust += 1

                if articles_to_adjust <= 5:  # Show first 5
                    print(f"  {ean}: €{current_price:.2f} → €{new_selling_price:.2f} (klantprijs: {klantprijs:.2f} → {new_klantprijs:.2f})")

        print(f"\nAdjustments: {articles_to_adjust} articles")
        print(f"At minimum price: {at_minimum} articles")

        return adjustments

    def run_repricing_loop(self, max_iterations: int = 999):
        """
        Main loop: run repricing iterations until buybox or manual stop.

        Between iterations: wait 5 minutes (Bol.com processing time)
        """
        print("\n" + "="*70)
        print("FASE 2: REPRICING LOOP (Kat-en-Muis Spel)")
        print("="*70)
        print("\nInstructions:")
        print("  1. Each iteration generates an XML file")
        print("  2. Upload XML to GitHub")
        print("  3. Import in Channable (via GitHub raw URL)")
        print("  4. Wait 5 minutes for Bol.com to process")
        print("  5. Next iteration runs automatically")
        print("  6. Press Ctrl+C to stop")
        print("="*70)

        iteration = 0

        try:
            while iteration < max_iterations:
                iteration += 1

                # Generate adjustments
                adjustments = self.run_iteration(iteration)

                # Generate XML (always same local filename - no local clutter either)
                xml_path = "C:\\Users\\Avantius\\Documents\\bol-repricing\\output\\repricing_current.xml"

                # Create output dir if needed
                Path("C:\\Users\\Avantius\\Documents\\bol-repricing\\output").mkdir(exist_ok=True)

                # Auto-upload to GitHub (always same filename, Channable URL never changes)
                # Alleen als de XML echt gemaakt is (zie match_competitor_prices).
                if self.generate_reprice_xml(xml_path, adjustments):
                    self.upload_to_github(xml_path, "repricing_current.xml")

                print(f"\n✓ XML ready: repricing_current.xml (iteration {iteration})")
                print(f"✓ Uploaded to GitHub as repricing_current.xml")
                print(f"✓ Next iteration in 80 minutes (1h 20m)...")
                print(f"\nWaiting... (press Ctrl+C to stop)")

                # Wait 80 minutes (1 hour 20 minutes = 4800 seconds)
                time.sleep(4800)  # 80 minutes

        except KeyboardInterrupt:
            print(f"\n\n[STOP] Repricing loop stopped by user")
            print(f"Total iterations: {iteration}")
            return True

        return True

if __name__ == "__main__":
    # GitHub raw URL for daily CSV (always the same filename - Peter overwrites this file each morning)
    csv_url = "https://api.github.com/repos/peterhoman/bol-repricing/contents/bolcom_productinformatie.csv"

    engine = RepricingEngine(csv_url)

    if not engine.products:
        print("\n[ERROR] No products loaded from CSV")
        sys.exit(1)

    if not engine.bliving_klantprijzen:
        print("\n[ERROR] No klantprijzen loaded from B-Living feed")
        sys.exit(1)

    # Count matching products
    matching = sum(1 for ean in engine.products if ean in engine.bliving_klantprijzen)

    print(f"\n[INFO] Loaded {len(engine.products)} products from CSV")
    print(f"[INFO] Loaded {len(engine.bliving_klantprijzen)} klantprijzen from B-Living")
    print(f"[INFO] Matching products: {matching}")

    # START REAL LOOP!
    print(f"\n[GO!] Starting repricing loop...")
    print(f"Iterations every 2 minutes until buybox or manual stop (Ctrl+C)")
    engine.run_repricing_loop()

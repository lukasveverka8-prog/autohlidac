# Stáhne nové inzeráty z RSS Bazoše a přidá je do cars.json (jen standardní knihovna)
import json, re, html, time, urllib.error, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = 'https://www.bazos.cz/rss.php?rub=au'
MAX = 1000
ZNACKY = ['Škoda','Volkswagen','Audi','BMW','Mercedes-Benz','Ford','Opel','Renault','Peugeot','Citroën','Toyota',
          'Hyundai','Kia','Mazda','Honda','Nissan','Volvo','Seat','Fiat','Dacia','Suzuki','Mitsubishi','Porsche','Tesla']
ALIASY = {'skoda':'Škoda','vw':'Volkswagen','mercedes':'Mercedes-Benz','citroen':'Citroën'}

def cislo(vzor, text):
    m = re.search(vzor, text, re.I)
    return int(re.sub(r'\D', '', m.group(1))) if m else None

def cena_z_nazvu(nazev):
    # feed uvádí cenu na konci názvu: "Škoda Fabia 1.0 TSI: 209 000" nebo ": Dohodou"
    m = re.search(r':\s*([\d\s.]+|[^:\d]{3,20})\s*(?:Kč)?\s*$', nazev)
    if not m: return nazev.strip(), None
    cislice = re.sub(r'\D', '', m.group(1))
    return nazev[:m.start()].strip(), int(cislice) if cislice else None

DILY = r'\b(díly|díl|dílů|kola|kolo|kol|koly|disky|disk|disků|pneu\w*|alu|elektrony|elektróny|ráfk\w*|poklice|motor|převodovk\w*|nárazník\w*|světl[oa]\w*|blatník\w*|dveře|kapot\w*|výfuk\w*|chladič\w*|nosič\w*|sada|sadu|5x1\d\d|r1[3-9])\b'
NAFTA = r'\b(nafta|diesel|\w*tdi|tdci|cdi|hdi|bluehdi|crdi|dci|jtdm?|multijet|d-?4d|[1-3][.,]\d ?d)\b'
BENZIN = r'\b(benz[ií]n\w*|tsi|tfsi|fsi|mpi|htp|gdi|t-gdi|vti|vvt-?i|tce|puretech|ecoboost)\b'
ELEKTRO = r'\b(elektromobil\w*|elektromotor\w*|bev|\d{2,3} ?kwh|palivo:? ?elektro\w*|čistě elektrick\w*)\b'

def je_dil(nazev, cena, km):
    if re.search(r'na (náhradní )?díly', nazev, re.I): return True
    if not re.search(DILY, nazev, re.I) or (cena or 0) >= 30000: return False
    auto = km and km > 20000 and re.search(NAFTA + '|' + BENZIN, nazev, re.I)
    return not auto

DALSI_DILY = r'\b(autor[aá]di\w*|r[aá]di[oa]|koberc\w*|kobereč\w*|zrc[aá]tk\w*|tažné zařízení|autosedačk\w*|sedačk[ay]|st[rř]ešní (box|nosič)\w*|kryt\w*|kl[ií]č\w*|tlumič\w*|brzdov\w*|spojk[au]|alternátor\w*|startér\w*|mask[au]|maska)\b'
NEAUTO = r'\b(koup[ií]m|vykoup[ií]m|výkup|sháním|poptávám|pronájem|pronajmu|půjčovna|přívěs\w*|vozík|čtyřkolk\w*|motorka|skútr)\b'

def druh(a):
    nazev, cena, km = a['name'], a.get('price'), a.get('km')
    if re.search(NEAUTO, nazev, re.I): return 'ostatni'
    # sady kol bývají dražší než 30 000 Kč
    if (re.search(r'\b(alu|kola|kol|disky|pneu\w*|elektrony)\b', nazev, re.I) and (cena or 0) < 150000
            and not re.search(NAFTA + '|' + BENZIN, nazev, re.I) and not (km and km > 20000)): return 'dily'
    if je_dil(nazev, cena, km) or (re.search(DALSI_DILY, nazev, re.I) and (cena or 0) < 30000): return 'dily'
    motor = re.search(NAFTA + '|' + BENZIN + r'|\b\d{2,3} ?kw\b', nazev, re.I)
    dukazy = sum(bool(x) for x in (a.get('year'), km, a.get('kw'), motor))
    if dukazy < 2 or (cena is not None and cena < 10000): return 'ostatni'   # nejisté se nezobrazí
    return 'auto'

def urci_palivo(nazev, text=''):
    for t in (nazev, text):   # název má přednost před popisem
        if re.search(r'\blpg\b', t, re.I): return 'LPG'
        if re.search(r'\b(plug-?in|hybrid\w*|phev|mhev)\b', t, re.I): return 'Hybrid'
        if re.search(NAFTA, t, re.I): return 'Nafta'
        if re.search(BENZIN, t, re.I): return 'Benzín'
        if re.search(ELEKTRO, t, re.I): return 'Elektro'
    return 'Neuvedeno'
# hranice krajů podle PSČ jsou jen přibližné
PSC = [(10,19,'Praha'),(25,29,'Středočeský'),(30,34,'Plzeňský'),(35,36,'Karlovarský'),(37,39,'Jihočeský'),(40,44,'Ústecký'),
       (46,47,'Liberecký'),(50,52,'Královéhradecký'),(53,53,'Pardubický'),(54,55,'Královéhradecký'),(56,57,'Pardubický'),
       (58,59,'Vysočina'),(60,69,'Jihomoravský'),(70,74,'Moravskoslezský'),(75,76,'Zlínský'),(77,79,'Olomoucký')]

def misto(stranka):
    m = re.search(r'Lokalita:(.*?)</tr>', stranka, re.S)
    if not m: return {}
    text = ' '.join(html.unescape(re.sub('<[^>]+>', ' ', m.group(1))).split())
    psc = re.search(r'\b(\d{3}) ?\d{2}\b', text)
    if not psc: return {}
    mesto = (text[:psc.start()] + text[psc.end():]).strip(' ,')
    p = int(psc.group(1)[:2])
    kraj = next((k for a, b, k in PSC if a <= p <= b), None)
    gps = re.search(r'maps/(?:place|search)/(-?\d+\.\d+,-?\d+\.\d+)', m.group(1))
    if not mesto or not kraj: return {}
    return {'city': mesto, 'region': kraj, 'psc': psc.group(0), 'gps': gps.group(1) if gps else None}

def zpracuj(nazev, odkaz, popis, datum):
    idm = re.search(r'auto\.bazos\.cz/inzerat/(\d+)/', odkaz)
    if not idm: return None
    nazev, cena = cena_z_nazvu(html.unescape(nazev))
    obr = re.search(r'<img[^>]+src=["\']([^"\']+)', html.unescape(popis))
    text = html.unescape(re.sub('<[^>]+>', ' ', nazev + ' ' + popis))
    jmena = {z.lower(): z for z in ZNACKY} | ALIASY
    znacka = next((jmena[s] for s in re.findall(r'[\w-]+', nazev.lower()) if s in jmena), None)
    rok = cislo(r'(?:r\.?\s?v\.?|rok výroby|rok)\s*:?\s*(?:\d{1,2}\s*/\s*)?((?:19|20)\d\d)\b', text) \
          or cislo(r'\b((?:199|20[0-2])\d)\b', nazev) \
          or cislo(r'(?:vyroben\w*|v provozu od|registrace|r\.)\D{0,12}?((?:199|20[0-2])\d)\b', text) \
          or cislo(r'\b(?:0?[1-9]|1[0-2])\s*/\s*((?:199|20[0-2])\d)\b', text)
    km = cislo(r'(\d{1,3}(?:[ .]?\d{3})+)\s*km\b', text)
    if km is None:
        tis = cislo(r'(\d{2,3})\s*tis\.?\s*km', text)
        km = tis * 1000 if tis else None
    dil = je_dil(nazev, cena, km)
    if not dil and (not znacka or (rok is None and km is None)): return None
    if dil: znacka = znacka or 'Ostatní'
    i = int(idm.group(1))
    palivo = urci_palivo(nazev, text)
    return dict(kat='dily' if dil else 'auto', id=i, brand=znacka, name=nazev.strip(), body='Neuvedeno', year=rok, km=km,
                kw=cislo(r'\b(\d{2,3})\s*kw\b', text), fuel=palivo,
                price=cena,
                country='ČR', region='Neuvedeno', source='Bazoš', color='#8fa3bd', extra='', url=odkaz,
                date=datum, photo=obr.group(1) if obr else f'https://www.bazos.cz/img/1t/{i % 1000:03d}/{i}.jpg')

KONTROL = 80   # kolik inzerátů se zkontroluje při jednom spuštění

def stahni(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'AutoHlidac/1.0 (osobni projekt)'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')

def doplnit(a, novy):
    # přepíše jen to, co se opravdu našlo
    for k, v in novy.items():
        if v not in (None, '', 'Neuvedeno') or k not in a: a[k] = v

def zkontroluj(auta):
    smazano = precteno = nejasne = 0
    for a in sorted(auta.values(), key=lambda a: a.get('checked', 0))[:KONTROL]:
        time.sleep(1)
        try:
            stranka = stahni(a['url'])
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): del auta[a['id']]; smazano += 1
            continue
        except OSError:
            continue
        a['checked'] = int(time.time())
        doplnit(a, misto(stranka))
        m = re.search(r'class=["\']?popisdetail["\']?[^>]*>(.*?)</div>', stranka, re.S)
        if m:
            precteno += 1
            novy = zpracuj(a['name'], a['url'], m.group(1), a.get('date'))
            if novy:
                for k in ('name', 'photo', 'price', 'checked', 'kat'): novy.pop(k, None)
                doplnit(a, novy)
        elif re.search(r'inzer[aá]t (?:byl )?(?:vymaz[aá]n|smaz[aá]n|neexistuje)', stranka, re.I):
            del auta[a['id']]; smazano += 1
        else:
            nejasne += 1
    print(f'Přečteno inzerátů: {precteno}, smazáno: {smazano}, nerozpoznaných stránek: {nejasne}, s městem: {sum(1 for a in auta.values() if a.get("city"))}')

def main():
    req = urllib.request.Request(FEED, headers={'User-Agent': 'AutoHlidac/1.0 (osobni projekt)'})
    koren = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    try: auta = {a['id']: a for a in json.load(open('cars.json', encoding='utf-8'))}
    except FileNotFoundError: auta = {}
    pred = len(auta)
    for it in koren.iter('item'):
        d = it.findtext('pubDate')
        a = zpracuj(it.findtext('title', ''), it.findtext('link', ''), it.findtext('description', ''),
                    parsedate_to_datetime(d).isoformat() if d else None)
        if a: doplnit(auta.setdefault(a['id'], {}), a)
    for a in auta.values():   # oprava dříve uložených aut s cenou v názvu
        jmeno, cena = cena_z_nazvu(a['name'])
        a['name'] = jmeno
        if cena: a['price'] = cena
    for a in auta.values():   # jednorázově smaže chybné "Elektro" u dříve stažených aut
        if a.get('city') and not a.get('psc'): a['checked'] = 0
        if not a.get('opraveno'):
            a['opraveno'] = True
            if a.get('fuel') == 'Elektro': a['fuel'] = urci_palivo(a['name']); a['checked'] = 0
    zkontroluj(auta)
    for a in auta.values():   # přeřadí všechna uložená auta a díly
        a['kat'] = druh(a)
    nej = sorted(auta.values(), key=lambda a: a['id'], reverse=True)[:MAX]
    json.dump(nej, open('cars.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('Skryto jako nejisté:', [a['name'] for a in nej if a['kat'] == 'ostatni'][:30])
    print(f'Položek ve feedu: {len(list(koren.iter("item")))}, nových aut: {len(auta) - pred}, celkem: {len(nej)}')

if __name__ == '__main__': main()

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
    if not znacka or (rok is None and km is None): return None   # díly, pneu, poptávky
    i = int(idm.group(1))
    palivo = next((p for p, v in [('Nafta', r'nafta|diesel|tdi|cdi|hdi'), ('Elektro', r'elektro'), ('Hybrid', r'hybrid'),
                   ('LPG', r'\blpg\b'), ('Benzín', r'benz[ií]n|tsi|tfsi|mpi')] if re.search(v, text, re.I)), 'Neuvedeno')
    return dict(id=i, brand=znacka, name=nazev.strip(), body='Neuvedeno', year=rok, km=km,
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
        m = re.search(r'class=["\']?popisdetail["\']?[^>]*>(.*?)</div>', stranka, re.S)
        if m:
            precteno += 1
            novy = zpracuj(a['name'], a['url'], m.group(1), a.get('date'))
            if novy:
                for k in ('name', 'photo', 'price', 'checked'): novy.pop(k, None)
                doplnit(a, novy)
        elif re.search(r'inzer[aá]t (?:byl )?(?:vymaz[aá]n|smaz[aá]n|neexistuje)', stranka, re.I):
            del auta[a['id']]; smazano += 1
        else:
            nejasne += 1
    print(f'Přečteno inzerátů: {precteno}, smazáno: {smazano}, nerozpoznaných stránek: {nejasne}')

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
    zkontroluj(auta)
    nej = sorted(auta.values(), key=lambda a: a['id'], reverse=True)[:MAX]
    json.dump(nej, open('cars.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'Položek ve feedu: {len(list(koren.iter("item")))}, nových aut: {len(auta) - pred}, celkem: {len(nej)}')

if __name__ == '__main__': main()

#!/usr/bin/env python3
"""
generate_pages.py
Генерує статичні міські сторінки та /skarby/ для bazasecond.com.ua
Запускати з кореневої папки репо: python3 generate_pages.py

Вимоги:
  - index.html  — основний файл сайту (шаблон)
  - secondhands.json  — дані про секонди (або вкажи DATA_URL нижче)

Результат:
  - lviv/index.html, kyiv/index.html, ...
  - skarby/index.html
  - sitemap.xml  — оновлений з міськими URL
"""

import json
import os
import re
from datetime import date, datetime
from pathlib import Path

# ── Налаштування ──────────────────────────────────────────────────────────────

DATA_FILE = 'secondhands.json'  # локальний файл, або завантаж заздалегідь
BASE_URL = 'https://bazasecond.com.ua'

CITIES = {
    'Львів':             {'slug': 'lviv',            'rodovyi': 'Львова',            'mistsevyi': 'Львові'},
    'Київ':              {'slug': 'kyiv',             'rodovyi': 'Києва',             'mistsevyi': 'Києві'},
    'Харків':            {'slug': 'kharkiv',          'rodovyi': 'Харкова',           'mistsevyi': 'Харкові'},
    'Дніпро':            {'slug': 'dnipro',           'rodovyi': 'Дніпра',            'mistsevyi': 'Дніпрі'},
    'Одеса':             {'slug': 'odesa',            'rodovyi': 'Одеси',             'mistsevyi': 'Одесі'},
    'Тернопіль':         {'slug': 'ternopil',         'rodovyi': 'Тернополя',         'mistsevyi': 'Тернополі'},
    'Івано-Франківськ':  {'slug': 'ivano-frankivsk',  'json_key': 'if', 'rodovyi': 'Івано-Франківська', 'mistsevyi': 'Івано-Франківську'},
    'Рівне':             {'slug': 'rivne',            'rodovyi': 'Рівного',           'mistsevyi': 'Рівному'},
    'Чернівці':          {'slug': 'chernivtsi',       'rodovyi': 'Чернівців',         'mistsevyi': 'Чернівцях'},
    'Луцьк':             {'slug': 'lutsk',            'rodovyi': 'Луцька',            'mistsevyi': 'Луцьку'},
    'Житомир':           {'slug': 'zhytomyr',         'rodovyi': 'Житомира',          'mistsevyi': 'Житомирі'},
    'Хмельницький':      {'slug': 'khmelnytskyi',     'rodovyi': 'Хмельницького',     'mistsevyi': 'Хмельницькому'},
    'Ужгород':           {'slug': 'uzhgorod',          'rodovyi': 'Ужгорода',          'mistsevyi': 'Ужгороді'},
    'Вінниця':           {'slug': 'vinnytsia',        'rodovyi': 'Вінниці',           'mistsevyi': 'Вінниці'},
    'Черкаси':           {'slug': 'cherkasy',         'rodovyi': 'Черкас',            'mistsevyi': 'Черкасах'},
    'Полтава':           {'slug': 'poltava',          'rodovyi': 'Полтави',           'mistsevyi': 'Полтаві'},
    'Чернігів':          {'slug': 'chernihiv',        'rodovyi': 'Чернігова',         'mistsevyi': 'Чернігові'},
    'Суми':              {'slug': 'sumy',             'rodovyi': 'Сум',               'mistsevyi': 'Сумах'},
    'Кропивницький':     {'slug': 'kropyvnytskyi',    'rodovyi': 'Кропивницького',    'mistsevyi': 'Кропивницькому'},
    'Миколаїв':          {'slug': 'mykolaiv',         'rodovyi': 'Миколаєва',         'mistsevyi': 'Миколаєві'},
    'Херсон':            {'slug': 'kherson',          'rodovyi': 'Херсона',           'mistsevyi': 'Херсоні'},
}

# ── Оновлення версії кешу в sw.js ─────────────────────────────────────────────

def update_sw_cache_version():
    sw_path = Path('sw.js')
    if not sw_path.exists():
        print('[~] sw.js не знайдено — пропускаємо оновлення кешу')
        return

    version = datetime.now().strftime('%Y%m%d%H%M')
    content = sw_path.read_text(encoding='utf-8')

    new_content = re.sub(
        r"const CACHE_VERSION = '[^']*'",
        f"const CACHE_VERSION = '{version}'",
        content
    )

    if new_content != content:
        sw_path.write_text(new_content, encoding='utf-8')
        print(f'[+] sw.js: CACHE_VERSION → {version}')
    else:
        print('[~] sw.js: CACHE_VERSION не знайдено, пропускаємо')

# ── Завантаження даних ────────────────────────────────────────────────────────

def load_data():
    if not Path(DATA_FILE).exists():
        print(f'[!] {DATA_FILE} не знайдено. Завантажую з GitHub...')
        import urllib.request
        url = 'https://raw.githubusercontent.com/Sviatopol/secondhand-data/main/data/secondhands.json'
        urllib.request.urlretrieve(url, DATA_FILE)
        print(f'[+] Завантажено.')
    with open(DATA_FILE, encoding='utf-8') as f:
        return json.load(f)

# ── JSON-LD для міста ─────────────────────────────────────────────────────────

def build_jsonld(city_name, stores, slug):
    items = []
    for s in stores:
        item = {
            "@type": "LocalBusiness",
            "name": f"{s['network']} ({city_name})" if s.get('network') else f"Секонд-хенд {city_name}",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": s.get('address', ''),
                "addressLocality": city_name,
                "addressCountry": "UA"
            }
        }
        if s.get('lat') and s.get('lng'):
            item["geo"] = {"@type": "GeoCoordinates", "latitude": s['lat'], "longitude": s['lng']}
        if s.get('maps_url') or s.get('mapsUrl'):
            item["hasMap"] = s.get('maps_url') or s.get('mapsUrl')
        items.append(item)

    ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"Секонд-хенди {CITIES[city_name]['rodovyi']}",
        "description": f"Список секонд-хендів у місті {city_name}: адреси, мережі, дні завозу та оновлення.",
        "url": f"{BASE_URL}/{slug}/",
        "numberOfItems": len(items),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "item": s}
            for i, s in enumerate(items)
        ]
    }
    return json.dumps(ld, ensure_ascii=False, indent=2)

# ── Спільна заміна мета-тегів ─────────────────────────────────────────────────

def set_meta(html, title, og_title, description, keywords, url, h1):
    replacements = [
        (r'<title>.*?</title>', f'<title>{title}</title>'),
        (r'<meta name="description"[^>]*>', f'<meta name="description" content="{description}">'),
        (r'<meta name="keywords"[^>]*>', f'<meta name="keywords" content="{keywords}">'),
        (r'<meta property="og:title"[^>]*>', f'<meta property="og:title" content="{og_title}">'),
        (r'<meta property="og:description"[^>]*>', f'<meta property="og:description" content="{description}">'),
        (r'<meta property="og:url"[^>]*>', f'<meta property="og:url" content="{url}">'),
        (r'<link rel="canonical"[^>]*>', f'<link rel="canonical" href="{url}">'),
        (r'<h1 id="appbar-title">[^<]*</h1>', f'<h1 id="appbar-title">{h1}</h1>'),
    ]
    for pattern, value in replacements:
        # count=1: лише перший збіг, щоб не зачепити рядки всередині скриптів
        html = re.sub(pattern, lambda m: value, html, count=1, flags=re.DOTALL)
    return html

# ── Генерація HTML сторінки міста ─────────────────────────────────────────────

def generate_city_html(template_html, city_name, city_info, stores):
    slug = city_info['slug']
    rod = city_info['rodovyi']
    mists = city_info['mistsevyi']
    city_url = f"{BASE_URL}/{slug}/"

    title = f"Секонд-хенди у {mists} — адреси, карта, дні завозу та оновлення | База секондів України"
    description = (
        f"Секонд-хенди {rod} на карті. "
        f"Humana, EconomClass, EUROMARKA, Євро Секонд Хенд та інші мережі. "
        f"Адреси, дні завозу та оновлення. Оновлюється користувачами регулярно."
    )
    keywords = (
        f"секонд-хенд {city_name.lower()}, секонд {city_name.lower()}, "
        f"секонд-хенди {rod.lower()}, {city_name}, секонд-хенд, Humana, EconomClass, EUROMARKA"
    )
    jsonld = build_jsonld(city_name, stores, slug)

    html = set_meta(
        template_html, title, f"Секонд-хенди {rod} | База секондів України",
        description, keywords, city_url, f"Секонд-хенди у {mists}"
    )

    # Вставляємо статичний JSON-LD міста ПЕРЕД закриваючим </head>
    # (динамічний injectJsonLd() залишається — він оновить після завантаження JS)
    static_jsonld_tag = f'\n  <script type="application/ld+json">\n{jsonld}\n  </script>'
    html = html.replace('</head>', static_jsonld_tag + '\n</head>', 1)

    # Додаємо data-атрибут на <body> щоб JS міг прочитати місто при старті
    html = re.sub(r'<body([^>]*)>', f'<body\\1 data-city="{city_name}">', html, count=1)

    return html

# ── Сторінка /skarby/ ─────────────────────────────────────────────────────────

def generate_skarby_html(template_html):
    description = (
        "Скарби з секонд-хендів: фото знахідок, ціни та магазини, де їх придбано. "
        "Діліться своїми знахідками на сайті «База секондів України»."
    )
    html = set_meta(
        template_html,
        "Скарби — знахідки з секонд-хендів | База секондів України",
        "Скарби з секонд-хендів | База секондів України",
        description,
        "знахідки з секонд-хенду, скарби секонд-хенду, що знайти в секонд-хенді, секонд-хенд",
        f"{BASE_URL}/skarby/",
        "Скарби"
    )

    return re.sub(r'<body([^>]*)>', r'<body\1 data-tab="treasures">', html, count=1)

# ── Оновлення sitemap.xml ─────────────────────────────────────────────────────

def update_sitemap(city_slugs):
    today = date.today().isoformat()

    # Статичні сторінки (окрім головної)
    static_pages = [
        {'path': 'about/', 'changefreq': 'monthly', 'priority': '0.5'},
        {'path': 'privacy/', 'changefreq': 'yearly', 'priority': '0.3'},
        {'path': 'skarby/', 'changefreq': 'daily', 'priority': '0.7'},
    ]

    static_urls = '\n'.join([
        f'''  <url>
    <loc>{BASE_URL}/{p['path']}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>{p['changefreq']}</changefreq>
    <priority>{p['priority']}</priority>
  </url>'''
        for p in static_pages
    ])

    city_urls = '\n'.join([
        f'''  <url>
    <loc>{BASE_URL}/{slug}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>'''
        for slug in city_slugs
    ])

    sitemap = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{BASE_URL}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
{static_urls}
{city_urls}
</urlset>
'''
    with open('sitemap.xml', 'w', encoding='utf-8') as f:
        f.write(sitemap)
    print('[+] sitemap.xml оновлено')

# ── Головна функція ───────────────────────────────────────────────────────────

def main():
    # Оновлюємо версію кешу в sw.js
    update_sw_cache_version()

    # Читаємо шаблон
    template_path = Path('index.html')
    if not template_path.exists():
        print('[!] index.html не знайдено. Запускай скрипт з кореневої папки репо.')
        return
    template_html = template_path.read_text(encoding='utf-8')

    # Завантажуємо дані
    data = load_data()

    generated = []
    for city_name, city_info in CITIES.items():
        json_key = city_info.get('json_key', city_info['slug'])
        stores = data.get(json_key, data.get(city_name, []))
        if not stores:
            print(f'[~] {city_name}: немає даних, пропускаємо')
            continue

        slug = city_info['slug']
        city_dir = Path(slug)
        city_dir.mkdir(exist_ok=True)

        html = generate_city_html(template_html, city_name, city_info, stores)
        output_path = city_dir / 'index.html'
        output_path.write_text(html, encoding='utf-8')

        print(f'[+] {slug}/index.html — {len(stores)} секондів')
        generated.append(slug)

    skarby_dir = Path('skarby')
    skarby_dir.mkdir(exist_ok=True)
    (skarby_dir / 'index.html').write_text(generate_skarby_html(template_html), encoding='utf-8')
    print('[+] skarby/index.html')

    update_sitemap(generated)
    print(f'\n✓ Згенеровано {len(generated)} міських сторінок і /skarby/.')
    print('  Тестуй: python3 -m http.server 8000')
    print('  Відкривай: http://localhost:8000/skarby/')

if __name__ == '__main__':
    main()

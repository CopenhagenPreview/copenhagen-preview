import os, re, json, glob, html
# Kør fra repoets rod, uanset hvorfra scriptet startes (lokalt eller i GitHub Actions)
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

# Startbillede for logoet = det logo, der er valgt i Indstillinger (site.js sætter det også ved indlæsning)
_S = json.load(open('content/indstillinger.json'))
LOGO = _S.get('logo', '/billeder/logo.png').lstrip('/')
# Billede, der vises, når en side deles (fx på LinkedIn), hvis siden ikke selv har et
OG_BILLEDE = (_S.get('faktaBillede') or _S.get('logo') or '/billeder/logo.png').lstrip('/')

# Sider bygges to gange: dansk i roden og engelsk i /en/.
# [[noegle]] i skabelonerne erstattes med teksten for det aktuelle sprog; [[B]] er stien til roden.

head = '''<!DOCTYPE html>
<html lang="[[lang]]"[[database]]>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>document.documentElement.classList.add("laster");setTimeout(function(){document.documentElement.classList.remove("laster")},3000);</script>
<title>[[title]]</title>
<meta name="description" content="[[desc]]">
[[og]]
<link rel="alternate" hreflang="da" href="[[url_da]]">
<link rel="alternate" hreflang="en" href="[[url_en]]">
<link rel="icon" type="image/png" href="[[B]]favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="preload" href="[[B]]fonts/libre-caslon-text-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="[[B]]fonts/libre-caslon-text-latin-400-italic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="[[B]]fonts/GeneralSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="[[B]]styles.css">
</head>
<body>
<header class="site-header"><div class="wrap">
  <a class="logo" href="[[hjem]]"><img src="[[B]][[logo]]" alt="Copenhagen Preview"></a>
  <nav class="mainnav mono" id="hovedmenu" aria-label="[[nav_label]]"><ul>
    <li><a href="[[hjem]]"[[c_index]]>[[nav_forside]]</a></li>
    <li><a href="[[R]]program"[[c_program]]>[[nav_program]]</a></li>
    <li><a href="[[R]]nyheder/"[[c_nyheder]]>[[nav_nyheder]]</a></li>
    <li><a href="[[R]]om"[[c_om]]>[[nav_om]]</a></li>
    <li class="nav-cta"><a href="[[R]]billetter"[[c_billetter]]>[[koeb]]</a></li>
    <li class="lang lang--stor">[[sprogskift]]</li>
  </ul></nav>
  <div class="header-tools mono">
    <div class="lang">[[sprogskift]]</div>
    <button type="button" class="menu-knap" aria-expanded="false" aria-controls="hovedmenu" aria-label="[[menu_aabn]]"><span></span><span></span><span></span></button>
  </div>
</div></header>
'''

foot = '''<footer class="footer"><div class="wrap">
  <div><a class="logo" href="[[hjem]]"><img src="[[B]][[logo]]" alt="Copenhagen Preview"></a></div>
  <div><h4>Copenhagen Preview</h4><ul><li><a href="[[R]]program">[[nav_program]]</a></li><li><a href="[[R]]billetter">[[nav_billetter]]</a></li><li><a href="[[R]]nyheder/">[[nav_nyheder]]</a></li><li><a href="[[R]]om">[[nav_om]]</a></li><li><a data-nyhedsbrev href="#">[[f_nyhedsbrev]]</a></li></ul></div>
  <div><h4>[[f_sted]]</h4><ul><li data-konf="sted"></li><li data-konf="stedDetalje"></li><li><a class="email" data-mail href="#"></a></li></ul></div>
  <div><h4>[[f_samarbejde]]</h4><ul><li><a data-soster href="https://www.copenhagen-review-of-communication.com/">copenhagen review of communication</a></li></ul></div>
</div>
<div class="footer-bottom mono"><div class="wrap"><span>© <span id="year">2026</span> Copenhagen Preview</span><span>[[f_tt]]</span></div></div>
</footer>
<script src="[[B]]site.js"></script>
</body>
</html>
'''

index_body = '''<main>
<section class="hero"><div class="wrap">
  <div class="hero-main">
    <h1 data-tema></h1>
    <p class="dek" data-konf="dek"></p>
    <div class="cta-row">
      <a class="btn" href="billetter">[[koeb]]</a>
      <a class="link-arrow" href="program">[[se_program]]</a>
    </div>
  </div>
  <aside class="hero-side">
    <dl class="facts">
      <div><dt class="mono">[[hvornaar]]</dt><dd><span data-konf="datoLang"></span><small data-konf="tid"></small></dd></div>
      <div><dt class="mono">[[hvor]]</dt><dd><span data-konf="sted"></span><small data-konf="stedDetalje"></small></dd></div>
      <div><dt class="mono">[[nav_billetter]]</dt><dd id="pris-fakta"></dd></div>
    </dl>
    <figure class="fakta-billede" id="fakta-billede" hidden></figure>
  </aside>
</div></section>

<section class="section" id="speakers-sessions"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">Line-up</span><h2>Speakers &amp; sessions</h2></div>
    <a class="link-arrow" href="program">[[se_program]] →</a>
  </div>
  <p class="lede" id="sessions-note"></p>
  <div class="boxes" id="teaser"></div>
</div></section>

<section class="section" id="hvorfor"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">[[hvorfor_label]]</span><h2>[[hvorfor_h2]]</h2></div>
    <a class="link-arrow" href="om">[[laes_om]]</a>
  </div>
  <div class="principles" id="om-principper"></div>
</div></section>

<section class="section" id="nyheder"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">[[nav_nyheder]]</span><h2>[[nyheder_h2]]</h2></div>
    <div class="section-links"><a class="link-arrow" href="nyheder/">[[alle_nyheder]]</a><a class="link-arrow" data-nyhedsbrev href="#">[[nyheder_mail]]</a></div>
  </div>
  <div class="news" id="news"></div>
</div></section>

<section class="section" id="sponsorer"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">[[partnere_label]]</span><h2>[[partnere_h2]]</h2></div>
  </div>
  <div class="sponsors">
    <div class="tiers" id="tiers"></div>
    <aside class="sponsor-pitch">
      <div class="sponsor-pitch-head"><p class="mono red">[[pitch_label]]</p>
      <h3>[[pitch_h3]]</h3></div>
      <p id="sponsor-tekst"></p>
      <p><a class="email" data-mail href="#"></a><br><a class="email" data-tel href="#"></a></p>
    </aside>
  </div>
</div></section>

<section class="band" aria-label="[[f_nyhedsbrev]]"><div class="wrap">
  <h2>[[band_h2]]</h2>
  <div>
    <p>[[band_p]]</p>
    <a class="btn btn--signal" data-nyhedsbrev href="#">[[band_btn]]</a>
  </div>
</div></section>
</main>
'''

program_body = '''<main>
<section class="page-head"><div class="wrap">
  <h1>[[nav_program]]</h1>
  <div class="intro">
    <p><strong data-konf="datoLang"></strong>, <span data-konf="tid"></span>, [[paa]] <span data-konf="sted"></span>.</p>
    <p><a class="link-arrow" href="billetter">[[koeb]]</a></p>
  </div>
</div></section>
<div class="wrap">
  <div class="program-tom" id="program-tom" hidden>
    <p class="program-tom-tekst" id="program-note"></p>
    <div class="cta-row">
      <a class="btn" href="./#speakers-sessions">[[se_speakers]]</a>
      <a class="link-arrow" data-nyhedsbrev href="#">[[program_besked]]</a>
    </div>
  </div>
  <div id="program-fuldt" hidden>
    <div class="schedule" id="schedule"></div>
    <p class="note mono">[[forbehold]]</p>
  </div>
</div>
</main>
'''

billet_body = '''<main>
<section class="page-head"><div class="wrap">
  <h1>[[nav_billetter]]</h1>
  <div class="intro">
    <p>[[billet_intro]]</p>
    <p><a class="link-arrow" data-tt-admin href="#">[[billet_admin]]</a></p>
  </div>
</div></section>
<div class="wrap">
  <div class="tickets" id="tickets"></div>
  <div class="tt-note mono"><span>[[spoergsmaal]]</span> <a class="email" data-mail href="#"></a></div>

  <div class="info">
    <div>
      <h2>[[inkluderet_h2]]</h2>
      <div class="faq" id="billet-inkluderet"></div>
    </div>
    <div>
      <h2>[[praktisk_h2]]</h2>
      <div class="faq" id="billet-praktisk"></div>
    </div>
  </div>
</div>
</main>
'''

om_body = '''<main>
<section class="section"><div class="wrap">
  <div class="about">
    <div class="about-label"><span class="mono red" id="om-tema-label"></span><h2 id="om-tema-overskrift"></h2><p class="about-sub" id="om-tema-under"></p></div>
    <div class="about-text" id="om-indledning"></div>
  </div>
</div></section>

<section class="section"><div class="wrap">
  <div class="about">
    <div class="about-label"><span class="mono red">[[hvorfor_label]]</span><h2>[[hvorfor_h2]]</h2></div>
    <div class="about-text about-text--plain" id="om-frem"></div>
  </div>
</div></section>

<section class="section"><div class="wrap">
  <div class="about">
    <div class="about-label"><span class="mono red">[[maal_label]]</span><h2>[[maal_h2]]</h2></div>
    <ul class="audience" id="om-maalgruppe"></ul>
  </div>
</div></section>

<section class="section"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">[[hold_label]]</span><h2>[[hold_h2]]</h2></div>
  </div>
  <div class="speakers team" id="om-hold"></div>
</div></section>

<section class="section"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">[[f_samarbejde]]</span><h2>copenhagen review of communication</h2></div>
    <a class="link-arrow" data-soster href="https://www.copenhagen-review-of-communication.com/">[[besoeg]]</a>
  </div>
  <div class="about">
    <div class="about-label"></div>
    <div class="about-text about-text--plain" id="om-arrangoer"></div>
  </div>
</div></section>

<section class="section"><div class="wrap">
  <div class="section-head">
    <div><span class="mono label">[[kontakt_label]]</span><h2>[[kontakt_h2]]</h2></div>
  </div>
  <div class="contacts" id="om-kontakt"></div>
</div></section>
</main>
'''

DA = {
    'lang': 'da', 'nav_label': 'Hovedmenu', 'menu_aabn': 'Åbn menu',
    'nav_forside': 'Forside', 'nav_program': 'Program', 'nav_billetter': 'Billetter', 'nav_nyheder': 'Nyheder', 'nav_om': 'Om',
    'koeb': 'Køb billet →', 'se_program': 'Se programmet',
    'f_nyhedsbrev': 'Nyhedsbrev', 'f_sted': 'Sted og kontakt', 'f_samarbejde': 'I samarbejde med', 'f_tt': 'Billetsalg via Ticket Tailor',
    'hvornaar': 'Hvornår', 'hvor': 'Hvor',
    'hvorfor_label': 'Hvorfor en preview?', 'hvorfor_h2': 'Vi kigger frem, ikke tilbage', 'laes_om': 'Læs mere om konferencen →',
    'nyheder_h2': 'Seneste fra Copenhagen Preview', 'nyheder_mail': 'Få nyheder på mail →',
    'partnere_label': 'Samarbejdspartnere', 'partnere_h2': 'Støttet af',
    'pitch_label': 'Bliv samarbejdspartner', 'pitch_h3': 'Vil I være med til at gøre Copenhagen Preview mulig?',
    'band_h2': 'Få besked, når <em>programmet</em> er klar',
    'band_p': 'Tilmeld dig nyhedsbrevet, så hører du først om oplægsholdere, program og billetter.',
    'band_btn': 'Tilmeld nyhedsbrevet →',
    'paa': 'på', 'se_speakers': 'Se speakers &amp; sessions', 'program_besked': 'Få besked, når programmet er klar →',
    'forbehold': 'Ret til ændringer forbeholdes.',
    'billet_intro': 'Køb billet og bliv en del af samtalen. Billetterne sælges via Ticket Tailor, hvor du vælger billet og betaler.',
    'billet_admin': 'Har du købt? Administrér din billet →', 'spoergsmaal': 'Spørgsmål?',
    'inkluderet_h2': 'Det er inkluderet', 'praktisk_h2': 'Praktisk',
    'format_h2': 'Sådan er dagen skruet sammen', 'maal_label': 'Målgruppe', 'maal_h2': 'Til dig, der arbejder med den offentlige samtale',
    'hold_label': 'Holdet', 'hold_h2': 'Vi står bag', 'besoeg': 'Besøg mediet →',
    'kontakt_label': 'Kontakt', 'kontakt_h2': 'Skriv til os',
    'titles': {
        'index': ('Copenhagen Preview 2027', 'Copenhagen Preview 2027: Medier og kommunikation i kontekst af tiden. Heldagskonference på Nørrebro Teater, torsdag 11. marts 2027.'),
        'program': ('Program · Copenhagen Preview', 'Programmet for Copenhagen Preview 2027, torsdag 11. marts på Nørrebro Teater.'),
        'billetter': ('Billetter · Copenhagen Preview', 'Køb billet til Copenhagen Preview via Ticket Tailor.'),
        'om': ('Om · Copenhagen Preview', 'Om Copenhagen Preview og holdet bag konferencen.'),
        'nyheder': ('Nyheder · Copenhagen Preview', 'Nyheder om Copenhagen Preview og tekster om årets tema.'),
    },
    'feed_intro': 'Nyt om konferencen og tekster, der folder årets tema ud.',
    'alle_nyheder': 'Alle nyheder →', 'tilbage': '← Alle nyheder', 'af': 'af',
    'kun_dansk': '', 'ingen_nyheder': 'Der er ingen nyheder endnu.',
}

EN = {
    'lang': 'en', 'nav_label': 'Main menu', 'menu_aabn': 'Open menu',
    'nav_forside': 'Home', 'nav_program': 'Programme', 'nav_billetter': 'Tickets', 'nav_nyheder': 'News', 'nav_om': 'About',
    'koeb': 'Buy ticket →', 'se_program': 'See the programme',
    'f_nyhedsbrev': 'Newsletter', 'f_sted': 'Venue and contact', 'f_samarbejde': 'In partnership with', 'f_tt': 'Tickets sold via Ticket Tailor',
    'hvornaar': 'When', 'hvor': 'Where',
    'hvorfor_label': 'Why a preview?', 'hvorfor_h2': 'We look ahead, not back', 'laes_om': 'More about the conference →',
    'nyheder_h2': 'Latest from Copenhagen Preview', 'nyheder_mail': 'Get news by email →',
    'partnere_label': 'Partners', 'partnere_h2': 'Supported by',
    'pitch_label': 'Become a partner', 'pitch_h3': 'Would you like to help make Copenhagen Preview happen?',
    'band_h2': 'Hear first when the <em>programme</em> is ready',
    'band_p': 'Sign up for the newsletter to be the first to hear about speakers, programme and tickets.',
    'band_btn': 'Sign up →',
    'paa': 'at', 'se_speakers': 'See speakers &amp; sessions', 'program_besked': 'Hear when the programme is ready →',
    'forbehold': 'Subject to change.',
    'billet_intro': 'Buy a ticket and join the conversation. Tickets are sold via Ticket Tailor, where you choose your ticket and pay.',
    'billet_admin': 'Already bought one? Manage your ticket →', 'spoergsmaal': 'Questions?',
    'inkluderet_h2': 'What’s included', 'praktisk_h2': 'Practical information',
    'format_h2': 'How the day works', 'maal_label': 'Audience', 'maal_h2': 'For everyone who works with public conversation',
    'hold_label': 'The team', 'hold_h2': 'Who we are', 'besoeg': 'Visit the publication →',
    'kontakt_label': 'Contact', 'kontakt_h2': 'Get in touch',
    'titles': {
        'index': ('Copenhagen Preview 2027', 'Copenhagen Preview 2027: Media and communication in the context of our time. A one-day conference at Nørrebro Teater, Copenhagen, Thursday 11 March 2027.'),
        'program': ('Programme · Copenhagen Preview', 'The programme for Copenhagen Preview 2027, Thursday 11 March at Nørrebro Teater, Copenhagen.'),
        'billetter': ('Tickets · Copenhagen Preview', 'Buy tickets for Copenhagen Preview via Ticket Tailor.'),
        'om': ('About · Copenhagen Preview', 'About Copenhagen Preview and the team behind the conference.'),
        'nyheder': ('News · Copenhagen Preview', 'News about Copenhagen Preview and writing on this year’s theme.'),
    },
    'feed_intro': 'News about the conference and writing that unpacks this year’s theme.',
    'alle_nyheder': 'All news →', 'tilbage': '← All news', 'af': 'by',
    'kun_dansk': 'This post is only available in Danish.', 'ingen_nyheder': 'No news yet.',
}

SITE = 'https://copenhagenpreview.dk/'


def fill(tpl, d):
    out = re.sub(r'\[\[(\w+)\]\]', lambda m: d[m.group(1)], tpl)
    assert '[[' not in out
    return out


def og_tags(title, desc, url, billede=None, artikel=False):
    img = SITE + billede.lstrip('/') if billede else SITE + OG_BILLEDE
    t = lambda x: html.escape(x or '', quote=True)
    return ('<meta property="og:type" content="%s">\n<meta property="og:title" content="%s">\n'
            '<meta property="og:description" content="%s">\n<meta property="og:url" content="%s">\n'
            '<meta property="og:image" content="%s">\n<meta name="twitter:card" content="summary_large_image">'
            % ('article' if artikel else 'website', t(title), t(desc), t(url), t(img)))


def page(key, body, sti=None, titel=None, extra=None):
    """key: hvilken side (bruges til titel og aktiv menu). sti: filens sti inden for sproget,
    fx 'index.html' eller 'nyheder/min-nyhed.html'. body kan være en funktion (sprog -> html)."""
    sti = sti or key + '.html'
    dybde = sti.count('/')
    url_slug = re.sub(r'(^|/)index\.html$', r'\1', sti)
    url_slug = re.sub(r'\.html$', '', url_slug)
    for L, outdir in [(DA, ''), (EN, 'en/')]:
        d = {k: v for k, v in L.items() if isinstance(v, str)}
        base = ('../' if L is EN else '') + '../' * dybde
        if titel:
            title, desc, billede = titel(L)
        else:
            (title, desc), billede = L['titles'][key], None
        d.update(B=base, R='../' * dybde, hjem=('../' * dybde) or './', title=title, desc=desc, logo=LOGO,
                 database=' data-base="%s"' % base if base else '',
                 url_da=SITE + url_slug, url_en=SITE + 'en/' + url_slug)
        d['og'] = og_tags(title, desc, d['url_da'] if L is DA else d['url_en'], billede, artikel=bool(extra))
        for k in ['index', 'program', 'billetter', 'om', 'nyheder']:
            d['c_' + k] = ' aria-current="page"' if k == key else ''
        if L is DA:
            d['sprogskift'] = '<span aria-current="true">DA</span><a href="%sen/%s" hreflang="en" lang="en" aria-label="English">EN</a>' % (base, url_slug)
        else:
            d['sprogskift'] = '<a href="%s%s" hreflang="da" lang="da" aria-label="Dansk">DA</a><span aria-current="true">EN</span>' % (base, url_slug)
        if extra:
            d.update(extra(L, d))
        b = body(L, d) if callable(body) else body
        ud = outdir + sti
        os.makedirs(os.path.dirname(ud) or '.', exist_ok=True)
        open(ud, 'w').write(fill(head, d) + fill(b, d) + fill(foot, d))


page('index', index_body)
page('program', program_body)
page('billetter', billet_body)
page('om', om_body)


# ---------------------------------------------------------------------------
# Nyheder: én fil pr. nyhed i content/nyheder/*.json (redigeres i Pages CMS).
# Bygger /nyheder/ (feed), /nyheder/<navn> (én side pr. nyhed) på begge sprog
# og content/nyheder-oversigt.json, som forsidens feed læser.
# ---------------------------------------------------------------------------
import markdown

MDR = {
    'da': ['januar', 'februar', 'marts', 'april', 'maj', 'juni', 'juli', 'august', 'september', 'oktober', 'november', 'december'],
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
}
KATEGORI_EN = {'Nyhed': 'News', 'Tema': 'Theme'}


def esc(x):
    return html.escape(str(x or ''), quote=True)


def felt(n, k, L):
    """Engelsk felt, hvis det findes og er udfyldt på den engelske side; ellers det danske."""
    if L is EN:
        v = n.get(k + 'En')
        if isinstance(v, str) and v.strip():
            return v
    return n.get(k) or ''


def dato_tekst(n, L):
    t = felt(n, 'datoTekst', L)
    if t:
        return t
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(n.get('dato') or ''))
    if not m:
        return ''
    y, mo, dd = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return ('%d %s %d' if L is EN else '%d. %s %d') % (dd, MDR[L['lang']][mo - 1], y)


def kategori(n, L):
    k = n.get('kategori') or 'Nyhed'
    return KATEGORI_EN.get(k, k) if L is EN else k


def billede_sti(p, base):
    p = str(p or '')
    if re.match(r'^(https?:)?//', p):
        return p
    return base + p.lstrip('/')


def md_til_html(tekst, base):
    h = markdown.markdown(tekst or '', extensions=['extra', 'sane_lists'], output_format='html')
    # Billeder fra CMS'en har stier fra roden (/billeder/...); gør dem relative til siden
    h = re.sub(r'(<img[^>]*\ssrc=")/(?!/)', lambda m: m.group(1) + base, h)
    # Billede efterfulgt af kursiv tekst = billede med billedtekst
    h = re.sub(r'<p>\s*(<img[^>]+>)\s*(?:<br\s*/?>)?\s*<em>(.*?)</em>\s*</p>',
               r'<figure>\1<figcaption>\2</figcaption></figure>', h, flags=re.S)
    h = re.sub(r'<p>\s*(<img[^>]+>)\s*</p>\s*<p>\s*<em>(.*?)</em>\s*</p>',
               r'<figure>\1<figcaption>\2</figcaption></figure>', h, flags=re.S)
    h = re.sub(r'<p>\s*(<img[^>]+>)\s*</p>', r'<figure>\1</figure>', h)
    # Et YouTube-link alene på en linje bliver til en afspiller (evt. med kursiv tekst under)
    yt = r'(?:https?://)(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)([\w-]{11})[^\s<"]*'
    def video(m):
        cap = '<figcaption>%s</figcaption>' % m.group(2) if m.group(2) else ''
        return ('<figure><iframe class="video" src="https://www.youtube-nocookie.com/embed/%s" title="Video" loading="lazy" '
                'allow="encrypted-media; picture-in-picture; fullscreen" '
                'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>%s</figure>') % (m.group(1), cap)
    h = re.sub(r'<p>\s*(?:<a [^>]*>)?' + yt + r'(?:</a>)?\s*</p>(?:\s*<p>\s*<em>([^<]*)</em>\s*</p>)?', video, h)
    return h


nyheder = []
for f in sorted(glob.glob('content/nyheder/*.json')):
    try:
        n = json.load(open(f))
    except Exception as e:
        print('Springer over', f, e)
        continue
    if not isinstance(n, dict) or n.get('skjult') or not n.get('titel'):
        continue
    n['slug'] = os.path.splitext(os.path.basename(f))[0]
    nyheder.append(n)
nyheder.sort(key=lambda n: (str(n.get('dato') or ''), n['slug']), reverse=True)

# Oversigt til forsiden (uden brødtekst)
oversigt = [{k: n.get(k) for k in ['slug', 'kategori', 'dato', 'datoTekst', 'datoTekstEn', 'forfatter',
                                     'titel', 'titelEn', 'uddrag', 'uddragEn', 'billede', 'billedeFokus']}
            for n in nyheder]
json.dump(oversigt, open('content/nyheder-oversigt.json', 'w'), ensure_ascii=False, indent=2)
open('content/nyheder-oversigt.json', 'a').write('\n')


def tag(n, L):
    k = n.get('kategori') or 'Nyhed'
    return '<span class="tag tag--%s">%s</span>' % (esc(k.replace(' ', '-')), esc(kategori(n, L)))


def byline(n, L):
    dele = []
    if n.get('forfatter'):
        dele.append('%s <span class="byline-navn">%s</span>' % (L['af'], esc(n['forfatter'])))
    dt = dato_tekst(n, L)
    if dt:
        dele.append('<time datetime="%s">%s</time>' % (esc(n.get('dato')), esc(dt)))
    return ' · '.join(dele)


def billede_html(n, base, cls):
    if not n.get('billede'):
        return '<div class="%s %s--tom"><span>%s</span></div>' % (cls, cls, esc(n.get('kategori') or 'Nyhed'))
    stil = ' style="object-position:%s"' % esc(n['billedeFokus']) if n.get('billedeFokus') else ''
    return '<div class="%s"><img src="%s" alt="%s"%s loading="lazy"></div>' % (
        cls, esc(billede_sti(n['billede'], base)), esc(n.get('billedeAlt')), stil)


def feed_body(L, d):
    base = d['B']
    if nyheder:
        kort = ''.join(
            '<article class="feed-kort"><a class="feed-link" href="%s">%s<div class="feed-body"><p class="feed-tags">%s</p><h2>%s</h2>'
            '<p class="byline mono">%s</p></div></a></article>' % (
                esc(n['slug']), billede_html(n, base, 'feed-img'), tag(n, L), esc(felt(n, 'titel', L)), byline(n, L))
            for n in nyheder)
    else:
        kort = '<p>%s</p>' % L['ingen_nyheder']
    return '''<main>
<section class="page-head"><div class="wrap">
  <h1>[[nav_nyheder]]</h1>
  <div class="intro"><p>[[feed_intro]]</p><p><a class="link-arrow" data-nyhedsbrev href="#">[[nyheder_mail]]</a></p></div>
</div></section>
<div class="wrap"><div class="feed">''' + kort + '''</div></div>
</main>
'''


page('nyheder', feed_body, sti='nyheder/index.html')


def artikel(n):
    def titel(L):
        return (felt(n, 'titel', L) + ' · Copenhagen Preview', felt(n, 'uddrag', L) or L['titles']['nyheder'][1],
                n.get('billede'))

    def body(L, d):
        base = d['B']
        tekst = felt(n, 'tekst', L)
        note = ''
        if L is EN and not (n.get('tekstEn') or '').strip() and (n.get('tekst') or '').strip():
            note = '<p class="artikel-note mono">%s</p>' % L['kun_dansk']
        top = ''
        if n.get('billede'):
            bt = felt(n, 'billedeTekst', L)
            stil = ' style="object-position:%s"' % esc(n['billedeFokus']) if n.get('billedeFokus') else ''
            top = '<figure class="artikel-billede"><img src="%s" alt="%s"%s>%s</figure>' % (
                esc(billede_sti(n['billede'], base)), esc(n.get('billedeAlt')), stil,
                '<figcaption>%s</figcaption>' % esc(bt) if bt else '')
        uddrag = felt(n, 'uddrag', L)
        return '''<main>
<article class="artikel"><div class="wrap">
  <header class="artikel-head">
    <p class="artikel-tilbage mono"><a href="./">[[tilbage]]</a></p>
    <p class="feed-tags">''' + tag(n, L) + '''</p>
    <h1>''' + esc(felt(n, 'titel', L)) + '''</h1>
    ''' + ('<p class="artikel-dek">%s</p>' % esc(uddrag) if uddrag else '') + '''
    <p class="byline mono">''' + byline(n, L) + '''</p>
  </header>
  ''' + top + note + '''
  <div class="artikel-tekst">''' + md_til_html(tekst, base) + '''</div>
  <footer class="artikel-fod">
    <a class="link-arrow" href="./">[[tilbage]]</a>
    <a class="btn" href="[[R]]billetter">[[koeb]]</a>
  </footer>
</div></article>
</main>
'''
    page('nyheder', body, sti='nyheder/%s.html' % n['slug'], titel=titel, extra=lambda L, d: {})


for n in nyheder:
    artikel(n)

# Fjern sider for nyheder, der er slettet eller skjult
for outdir in ['', 'en/']:
    for f in glob.glob(outdir + 'nyheder/*.html'):
        navn = os.path.splitext(os.path.basename(f))[0]
        if navn != 'index' and navn not in {n['slug'] for n in nyheder}:
            os.remove(f)

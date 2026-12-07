# -*- coding: utf-8 -*-
"""Rebuilds the inner pages of the isorobot site in the new design.

Pulls the text of the live pages on isorobot.io (cached in build/cache), copies the
images they use into assets/, and writes static HTML next to index.html.

Run from the project folder:   python -I build/build.py          (add --refresh to re-download)
"""
import html, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import lxml.html

LIVE = 'https://isorobot.io'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(HERE, 'cache')
REFRESH = '--refresh' in sys.argv
os.makedirs(CACHE, exist_ok=True)

B = '/solutions/business-domain-wise/'
SOLUTIONS = [  # slug, short, name, live path
    ('grc', 'GRC', 'Governance, Risk and Compliance', B + 'governance-risk-compliance'),
    ('erm', 'ERM', 'Enterprise Risk Management', B + 'enterprise-risk-management'),
    ('iam', 'IAM', 'Internal Audit Manager', B + 'internal-audit-manager'),
    ('csm', 'CSM', 'Cyber Security Management', B + 'cyber-security-management'),
    ('qms', 'QMS', 'Quality Management System', B + 'quality-management'),
    ('hs-esg', 'HS & ESG', 'Health, Safety & Environmental, Social and Governance', B + 'quality-health-safety-environment'),
    ('bcm', 'BCM', 'Business Continuity Management', B + 'business-continuity-management-system'),
    ('dms', 'DMS', 'Document Management System', B + 'document-management-system'),
    ('baa', 'BAA', 'Business Assessments & Awards', B + 'business-assessments-awards'),
    ('ems', 'EMS', 'Enterprise Management System', '/solutions/enterprise-management/enterprise-management'),
]
LIVE_TO_LOCAL = {p: 'solutions/%s.html' % s for s, _, _, p in SOLUTIONS}
LIVE_TO_LOCAL.update({'/about-us': 'about.html', '/contact-us': 'contact.html', '/blog': 'blog.html',
                      '/webinars': 'webinars.html', '/': 'index.html', '': 'index.html'})

ICONS = [
    '<path d="M4 19V10M10 19V5M16 19v-7M22 19H2"/>',
    '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4M7 12l3-3 3 2 4-4"/>',
    '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    '<path d="M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
    '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
]

esc = lambda s: html.escape(s or '', quote=True)


# ---------------------------------------------------------------- fetching
def fetch(url, name):
    path = os.path.join(CACHE, name)
    if REFRESH or not os.path.exists(path) or os.path.getsize(path) < 500:
        subprocess.run(['curl', '-sL', '--max-time', '90', '-o', path, url], check=False)
    with open(path, 'rb') as f:
        return lxml.html.fromstring(f.read().decode('utf-8', 'replace'))


def asset(url):
    """Copy an isorobot.io/frontend file into assets/ and return its site-relative path."""
    if not url:
        return ''
    if url.startswith('/'):
        url = LIVE + url
    m = re.match(r'https?://(?:www\.)?isorobot\.io/frontend/([\w\-./%]+)$', url)
    if not m:
        return url
    rel = 'assets/' + m.group(1)
    dest = os.path.join(ROOT, *rel.split('/'))
    if not os.path.exists(dest) or os.path.getsize(dest) == 0:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        subprocess.run(['curl', '-sfL', '--max-time', '120', '-o', dest, url], check=False)
    return rel if os.path.exists(dest) and os.path.getsize(dest) else ''


def C(cls):
    return "contains(concat(' ',normalize-space(@class),' '),' %s ')" % cls


def text(el):
    return re.sub(r'\s+', ' ', el.text_content()).strip() if el is not None else ''


def first(el, xp):
    r = el.xpath(xp)
    return r[0] if r else None


def localize(href, root):
    if not href:
        return '#'
    m = re.match(r'(?:https?://(?:www\.)?isorobot\.io)?(/[^?#]*)?(?:[?#].*)?$', href)
    if m and (href.startswith('/') or 'isorobot.io' in href):
        p = (m.group(1) or '/').rstrip('/')
        if p in LIVE_TO_LOCAL:
            return root + LIVE_TO_LOCAL[p]
        if p.startswith('/blog/'):
            return root + 'blog/' + slugify(p.split('/')[-1]) + '.html'
        return LIVE + p
    return href


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:90]


ALLOWED = {'p', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'strong', 'em', 'b', 'i', 'u', 'a', 'img', 'br',
           'blockquote', 'table', 'thead', 'tbody', 'tr', 'td', 'th', 'sup', 'sub'}
KILL = {'script', 'style', 'audio', 'video', 'iframe', 'form', 'button', 'input', 'svg', 'noscript'}


def clean(el, root):
    """Inner HTML of el reduced to plain, attribute-free content markup."""
    el = lxml.html.fromstring(lxml.html.tostring(el))
    for n in list(el.iter()):
        if not isinstance(n.tag, str):
            n.getparent().remove(n) if n.getparent() is not None else None
    for n in list(el.iter()):
        if n is el or n.getparent() is None:
            continue
        if n.tag in KILL:
            n.drop_tree()
        elif n.tag == 'h1':
            n.tag = 'h2'
        elif n.tag not in ALLOWED:
            n.drop_tag()
    for n in el.iter():
        if n is el:
            continue
        keep = {}
        if n.tag == 'a':
            keep['href'] = localize(n.get('href'), root)
        if n.tag == 'img':
            src = asset(n.get('src') or n.get('data-src') or '')
            keep['src'] = (root + src) if src.startswith('assets/') else src
            keep['alt'] = n.get('alt') or ''
            keep['loading'] = 'lazy'
        n.attrib.clear()
        n.attrib.update(keep)
    out = (el.text or '') and esc(el.text)
    out += ''.join(lxml.html.tostring(c, encoding='unicode') for c in el)
    out = re.sub(r'<(p|li|h\d|strong|em)>(\s|&nbsp;|&#160;|<br>)*</\1>', '', out)
    return out.strip()


# ---------------------------------------------------------------- shared layout
def head(title, desc, r):
    return '''<!DOCTYPE html>
<html lang="en" data-root="%(r)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(t)s</title>
<meta name="description" content="%(d)s">
<script>document.documentElement.className += ' js'</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="%(r)scss/styles.css">
<link rel="stylesheet" href="%(r)scss/pages.css">
</head>
<body>
''' % {'t': esc(title), 'd': esc(desc), 'r': r}


CARET = '<svg viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5l5 5 5-5"/></svg>'


# One small line icon per solution, used in the Solutions drop-down.
SOL_ICONS = {
    'grc': '<circle cx="12" cy="8" r="5"/><circle cx="8" cy="15" r="5"/><circle cx="16" cy="15" r="5"/>',
    'erm': '<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4M12 17v.5"/>',
    'iam': '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1M9 13l2 2 4-4"/>',
    'csm': '<path d="M12 3l8 3v6c0 4.500-3.200 7.800-8 9-4.800-1.200-8-4.500-8-9V6z"/><rect x="9.500" y="11" width="5" height="4" rx="1"/><path d="M10.500 11V9.500a1.500 1.500 0 0 1 3 0V11"/>',
    'qms': '<circle cx="12" cy="10" r="6"/><path d="M9.500 10l1.800 1.800 3.200-3.300M8.500 15l-1.500 6 5-2.500 5 2.500-1.500-6"/>',
    'hs-esg': '<path d="M5 19c0-8 5-13 14-14 0 9-4 14-12 14M5 19c2-4 5-7 9-9"/>',
    'bcm': '<path d="M20 12a8 8 0 0 1-14.300 4.900M4 12a8 8 0 0 1 14.300-4.900"/><path d="M18.500 3v4.500H14M5.500 21v-4.500H10"/>',
    'dms': '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    'baa': '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M8.500 20h7M10 17h4"/>',
    'ems': '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="4" r="1.500"/><circle cx="19" cy="16" r="1.500"/><circle cx="5" cy="16" r="1.500"/><path d="M12 5.500V9M14.600 13.500l3.100 1.800M9.400 13.500l-3.100 1.800"/>',
}


def header(r, active=''):
    sols = ''.join('<a href="%ssolutions/%s.html"><span class="mm-ico"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></span>'
                   '<span class="mm-txt"><b>%s%s</b><small>%s</small></span></a>'
                   % (r, s, SOL_ICONS[s], esc(a), ' <em class="tag ai">✦ AI</em>' if s == 'erm' else '', esc(n)) for s, a, n, _ in SOLUTIONS)
    cur = lambda k: ' class="current"' if k == active else ''
    return '''<header class="site-header" id="top">
  <div class="container header-inner">
    <a class="brand" href="%(r)sindex.html" aria-label="isorobot home">
      <img class="logo logo-light" src="%(r)sassets/images/footer-logo.svg" alt="isorobot" width="150" height="35">
      <img class="logo logo-dark" src="%(r)sassets/images/isororbot-logo.svg" alt="" width="150" height="35" aria-hidden="true">
    </a>
    <button class="nav-toggle" aria-label="Open menu" aria-expanded="false" aria-controls="nav"><span></span><span></span><span></span></button>
    <nav class="nav" id="nav">
      <a href="%(r)sindex.html"%(home)s>Home</a>
      <div class="has-menu">
        <button class="menu-btn%(solb)s" aria-expanded="false">Solutions %(caret)s</button>
        <div class="menu menu-wide">%(sols)s<a class="menu-all" href="%(r)ssolutions.html">View all solutions →</a></div>
      </div>
      <div class="has-menu">
        <button class="menu-btn%(resb)s" aria-expanded="false">Resources %(caret)s</button>
        <div class="menu"><a href="%(r)swebinars.html">Webinars</a><a href="%(r)sblog.html">Blog</a><a href="%(r)stestimonials.html">Testimonials</a></div>
      </div>
      <a href="%(r)sabout.html"%(about)s>About us</a>
      <a class="btn btn-primary btn-sm" href="%(r)scontact.html">Request a demo</a>
    </nav>
  </div>
</header>
''' % {'r': r, 'sols': sols, 'caret': CARET, 'home': cur('home'), 'about': cur('about'),
       'solb': ' current' if active == 'solutions' else '', 'resb': ' current' if active == 'resources' else ''}


def cta(r):
    return '''<section class="cta">
  <div class="container cta-inner">
    <h2>Turn your challenges into opportunities</h2>
    <div class="hero-actions">
      <a class="btn btn-white" href="%(r)scontact.html">Talk to an expert now</a>
      <a class="btn btn-ghost" href="%(r)ssolutions.html">Explore solutions</a>
    </div>
  </div>
</section>
''' % {'r': r}


def footer(r):
    sols = ''.join('<a href="%ssolutions/%s.html">%s</a>' % (r, s, esc(n)) for s, _, n, _ in SOLUTIONS)
    return '''<footer class="site-footer dark">
  <div class="container footer-grid">
    <div>
      <img src="%(r)sassets/images/footer-logo.svg" alt="isorobot" width="150" height="35">
      <p>We are a leading business solutions provider that enables business automation in operations to derive business goals with top compliance, governance, and control over the business.</p>
      <p class="addr">71-75 Shelton St, London WC2H 9JQ, United Kingdom</p>
    </div>
    <div>
      <h4>Company</h4>
      <a href="%(r)sabout.html">About us</a>
      <a href="%(r)scontact.html">Contact us</a>
      <a href="%(r)sblog.html">Blog</a>
      <a href="%(r)swebinars.html">Webinars</a>
      <a href="%(r)stestimonials.html">Testimonials</a>
      <a href="https://www.linkedin.com/groups/9203578/">isorobot Community</a>
      <a href="https://isorobot.io/privacy-policy">Privacy policy</a>
    </div>
    <div>
      <h4>Solutions</h4>
      <div class="footer-solutions">%(sols)s</div>
    </div>
    <div>
      <h4>Follow</h4>
      <a href="https://www.linkedin.com/company/isorobot/">LinkedIn</a>
      <a href="https://www.youtube.com/channel/UCUb8RiSTMo41HQ4qqu-ftHg">YouTube</a>
      <a href="https://twitter.com/isorobot_io">X / Twitter</a>
      <a href="https://www.facebook.com/isorobot.io">Facebook</a>
      <a href="https://www.instagram.com/isorobot.io/">Instagram</a>
    </div>
  </div>
  <div class="container footer-base">isorobot © <span id="year"></span>. All rights reserved.</div>
</footer>
''' % {'r': r, 'sols': sols}


MODAL = '''<div class="modal" id="videoModal" role="dialog" aria-modal="true" aria-labelledby="modalTitle" hidden>
  <div class="modal-backdrop" data-close></div>
  <div class="modal-box">
    <div class="modal-head"><h3 id="modalTitle"></h3><button class="modal-close" data-close aria-label="Close video">×</button></div>
    <div class="modal-frame" id="modalFrame"></div>
  </div>
</div>
'''


HERO_FORMS = {'About us': 'people', 'Our solutions': 'process', 'Webinars': 'technology', 'isorobot blog': 'technology',
              'Blog': 'unite', 'Contact us': 'people'}
SOL_FORMS = {'grc': 'process', 'erm': 'process', 'iam': 'process', 'csm': 'technology', 'qms': 'process', 'hs-esg': 'people',
             'bcm': 'process', 'dms': 'technology', 'baa': 'people', 'ems': 'unite'}


def hero_form(eyebrow):
    """Which particle figure (people / process / technology / the dot) a page header draws."""
    for s, _, n, _ in SOLUTIONS:
        if esc(n) == eyebrow:
            return SOL_FORMS[s]
    return HERO_FORMS.get(eyebrow, 'process')


def page_hero(eyebrow, h1, lead='', extra='', crumbs='', side='', cls=''):
    return '''<section class="page-hero %s">
  <div class="hero-bg" aria-hidden="true"><span class="grid-lines"></span></div>
  <div class="container page-hero-inner%s">
    <div>
      %s<p class="eyebrow"><span class="dot"></span> %s</p>
      <h1>%s</h1>
      %s
      %s
    </div>
    %s
  </div>
</section>
''' % (cls, ' has-side' if side else '', crumbs, eyebrow, h1, ('<p class="lead">%s</p>' % lead) if lead else '', extra, side)


def write(rel, title, desc, body, active=''):
    r = '../' * rel.count('/')
    out = head(title, desc, r) + header(r, active) + '<main>\n' + body + cta(r) + '</main>\n' + footer(r) + MODAL
    if body.lstrip().startswith(('<section class="demo dark"', '<section class="sx-hero dark"', '<section class="tm-hero dark"')):   # dark first section: white logo and menu until you scroll
        out = out.replace('<body>', '<body class="dark-top">', 1)
    out += '<script src="%sjs/main.js"></script>\n</body>\n</html>\n' % r
    out = out.replace('Initiativesnjill', 'Initiatives').replace('initiativesnjill', 'initiatives')   # stray characters typed into the live EMS page
    path = os.path.join(ROOT, *rel.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(out)
    print('wrote', rel)


def derm(r, link=True):
    """The Dynamic Enterprise Risk Management walkthrough (build/derm.html)."""
    with open(os.path.join(HERE, 'derm.html'), encoding='utf-8') as f:
        s = f.read().replace('{r}', r)
    if not link:  # on the ERM page itself there is nothing to "explore"
        s = re.sub(r'<a class="btn btn-primary" href="[^"]*solutions/erm\.html">.*?</a>', '', s)
    return s


ERM_H1 = 'Dynamic Enterprise Risk Management'
ERM_LEAD = ('isorobot turns risk signals from across your organisation into assessed, owned and treated risks. '
            'Let AI generate the assessment, or enter the details manually.')


def erm_parts(r, stats):
    """Hero card / before-walkthrough / after-walkthrough sections of the ERM page (build/erm.html)."""
    with open(os.path.join(HERE, 'erm.html'), encoding='utf-8') as f:
        s = f.read().replace('{r}', r).replace('{stats}', stats)
    return re.sub(r'^<!--.*?-->\s*', '', s, flags=re.S).split('<!--SPLIT-->')


def sol_cards(r, skip=None):
    return ''.join('<a class="solution reveal" href="%ssolutions/%s.html"><abbr>%s</abbr><span>%s</span><i>Explore →</i></a>'
                   % (r, s, esc(a), esc(n)) for s, a, n, _ in SOLUTIONS if s != skip)


# ---------------------------------------------------------------- solutions
def sentence_case(label):
    """The live pages mix Title Case and sentence case in the benefit lines; make them all sentence case (acronyms such as ISO or KPI are kept)."""
    low = lambda w: w.lower() if (w[1:].islower() or w == 'A') and w[:1].isupper() else w
    out = ' '.join('-'.join(low(part) for part in w.split('-')) for w in label.split(' '))
    return out[:1].upper() + out[1:]


def extract_solution(doc):
    d = {}
    ban = first(doc, "//section[%s]" % C('solution-banner'))
    d['h1'] = text(first(ban, './/h1'))
    d['sub'] = text(first(ban, './/p'))
    intro = ban.getnext()
    while intro is not None and intro.tag != 'section':
        intro = intro.getnext()
    d['intro_title'] = text(first(intro, './/h2|.//h3'))
    d['intro'] = [t for t in (text(p) for p in intro.xpath('.//p')) if len(t) > 40]
    d['perks'] = []
    for box in doc.xpath("//section[%s]//div[%s]" % (C('perks-benefits'), C('box'))):
        num = text(first(box, ".//*[%s]" % C('count-digit')))
        cnt = text(first(box, ".//*[%s]" % C('count')))
        unit = cnt.replace(num, '').strip() or '%'
        label = text(first(box, './/h4')) or text(box).replace(cnt, '').strip()
        label = label.lstrip('- ').strip()
        if num:
            d['perks'].append((num, unit[:2], sentence_case(label)))
    d['features'] = [(text(first(f, './/h4')), text(first(f, './p|.//p'))) for f in doc.xpath("//div[%s]" % C('feature-box'))]
    d['modules'] = [text(p) for p in doc.xpath("//div[%s]//p" % C('modules')) if text(p)]
    d['faq'] = []
    for pane in doc.xpath("//div[%s]" % C('tab-pane')):
        items = []
        for it in pane.xpath(".//div[%s]" % C('accordion-item')):
            q = text(first(it, ".//button"))
            body = first(it, ".//div[%s]" % C('accordion-body'))
            if q and body is not None:
                a = clean(body, '../')
                if not a.startswith('<'):
                    a = '<p>%s</p>' % a
                items.append((q, a))
        if items:
            d['faq'].append(((pane.get('id') or 'general').capitalize(), items))
    return d


# ---------------------------------------------------------------- solution hero visuals
# One animated picture per solution, shown beside the page title. Each chip is a feature name taken from that solution's own page.
def _chips(items, numbered=False):
    n = len(items)
    return '<ul class="vis-chips">%s</ul>' % ''.join(
        '<li style="animation-delay:%.2fs">%s%s</li>' % (k * 6.0 / n, ('<b>%d</b>' % (k + 1)) if numbered else '', esc(t)) for k, t in enumerate(items))


def _d(k, n):
    return 'style="animation-delay:%.2fs"' % (k * 6.0 / n)


_PENT = [(200, 50), (295.1, 119.1), (258.8, 230.9), (141.2, 230.9), (104.9, 119.1)]
SOL_VIS = {
    'grc': ('''<circle class="v-ring v-spin" cx="200" cy="158" r="136"/>
<g class="v-breathe"><circle cx="200" cy="112" r="78" fill="#0793C3" fill-opacity=".16" stroke="#0793C3" stroke-width="2"/></g>
<g class="v-breathe" style="animation-delay:-1.3s"><circle cx="150" cy="194" r="78" fill="#011E41" fill-opacity=".1" stroke="#011E41" stroke-width="2"/></g>
<g class="v-breathe" style="animation-delay:-2.6s"><circle cx="250" cy="194" r="78" fill="#2b5fd9" fill-opacity=".14" stroke="#2b5fd9" stroke-width="2"/></g>
<text class="v-t" x="200" y="82" text-anchor="middle">Governance</text><text class="v-t" x="118" y="226" text-anchor="middle">Risk</text><text class="v-t" x="284" y="226" text-anchor="middle">Compliance</text>
<circle cx="200" cy="168" r="21" fill="#fff" stroke="#0793C3" stroke-width="2"/><circle class="v-beat" cx="200" cy="168" r="9" fill="#0793C3"/>''',
            _chips(['Risk Register', 'Compliance Calculator', 'Internal Audit', 'Process Management'])),
    'iam': ('''<circle class="v-ring" cx="200" cy="150" r="100"/>
<circle r="7" fill="#0793C3"><animateMotion dur="6s" repeatCount="indefinite" path="M200,50 A100,100 0 1,1 199.9,50"/></circle>
''' + ''.join('<g class="v-node v-pulse" %s><circle cx="%s" cy="%s" r="22"/><text x="%s" y="%s" text-anchor="middle">%d</text></g>' % (_d(k, 5), x, y, x, y + 5, k + 1)
              for k, (x, y) in enumerate(_PENT)) + '''
<rect x="170" y="112" width="60" height="76" rx="9" fill="#e6f5fb" stroke="#011E41" stroke-width="2"/><rect x="186" y="104" width="28" height="14" rx="5" fill="#011E41"/>
<path class="v-draw" pathLength="1" d="M184 152l11 11 21-24" fill="none" stroke="#0793C3" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>''',
            _chips(['Audit Universe', 'Audit Planning', 'Audit Team', 'Root Cause Analysis', 'Reporting'], True)),
    'csm': ('''<defs><clipPath id="vshield"><path d="M200 34l92 36v78c0 56-41 96-92 118-51-22-92-62-92-118V70z"/></clipPath>
<linearGradient id="vsweep" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8fe0f8" stop-opacity=".9"/><stop offset="1" stop-color="#8fe0f8" stop-opacity="0"/></linearGradient></defs>
<circle class="v-ring v-spin" cx="200" cy="150" r="138"/>
<path d="M200 34l92 36v78c0 56-41 96-92 118-51-22-92-62-92-118V70z" fill="#011E41"/>
<g clip-path="url(#vshield)"><path class="v-spin-abs" style="transform-origin:200px 150px" d="M200 150V-20A170 170 0 0 1 347 65z" fill="url(#vsweep)"/>
<circle cx="200" cy="150" r="46" fill="none" stroke="#8fe0f8" stroke-opacity=".35"/><circle cx="200" cy="150" r="84" fill="none" stroke="#8fe0f8" stroke-opacity=".25"/></g>
<rect x="176" y="140" width="48" height="40" rx="8" fill="#fff"/><path d="M186 140v-12a14 14 0 0 1 28 0v12" fill="none" stroke="#fff" stroke-width="6"/><circle class="v-beat" cx="200" cy="160" r="6" fill="#0793C3"/>
<circle class="v-blip" cx="62" cy="88" r="6"/><circle class="v-blip" style="animation-delay:-1s" cx="344" cy="120" r="6"/><circle class="v-blip" style="animation-delay:-2s" cx="78" cy="226" r="6"/><circle class="v-blip" style="animation-delay:-2.6s" cx="330" cy="236" r="6"/>''',
            _chips(['Enhance Security', 'Cyber Risk Management', 'Cyber Risk Heat Map', 'Assessments'])),
    'qms': (''.join('<circle class="v-seg v-pulse" %s cx="200" cy="150" r="86" stroke="%s" transform="rotate(%d 200 150)"/>' % (_d(k, 4), c, -90 + 90 * k + 2)
                    for k, c in enumerate(['#0793C3', '#011E41', '#2b5fd9', '#55bbdf'])) +
            ''.join('<text class="v-n" x="%s" y="%s" text-anchor="middle">%d</text>' % (x, y, k + 1)
                    for k, (x, y) in enumerate([(261, 96), (261, 216), (139, 216), (139, 96)])) + '''
<circle class="v-ring v-spin" cx="200" cy="150" r="48"/><circle cx="200" cy="150" r="36" fill="#fff" stroke="#dfe8ef" stroke-width="2"/>
<path class="v-draw" pathLength="1" d="M185 151l10 10 20-23" fill="none" stroke="#0793C3" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
<circle class="v-ring v-spin" style="animation-direction:reverse" cx="200" cy="150" r="134"/>''',
            _chips(['Process Management', 'Workforce Management', 'Training', 'Compliance, Risk and Audit'], True)),
    'hs-esg': ('''<rect x="128" y="22" width="144" height="38" rx="19" fill="#011E41"/><path d="M150 33v16M142 41h16" stroke="#8fe0f8" stroke-width="4" stroke-linecap="round"/>
<text x="166" y="46" fill="#fff" class="v-t">Health &amp; Safety</text>
<path class="v-flow" d="M200 60v26M200 86H95v26M200 86h105v26M200 86v26" fill="none" stroke="#0793C3" stroke-width="2"/>
''' + ''.join('''<circle cx="%d" cy="168" r="44" fill="none" stroke="#e6f5fb" stroke-width="11"/>
<circle class="v-gauge" style="--v:%d;animation-delay:%.1fs" cx="%d" cy="168" r="44" pathLength="100" stroke="%s" transform="rotate(-90 %d 168)"/>
<text class="v-big" x="%d" y="180" text-anchor="middle">%s</text><text class="v-t" x="%d" y="246" text-anchor="middle">%s</text>'''
                      % (x, v, k * .25, x, c, x, x, l[0], x, l) for k, (x, v, c, l) in enumerate(
                          [(95, 78, '#0793C3', 'Environmental'), (200, 64, '#011E41', 'Social'), (305, 86, '#2b5fd9', 'Governance')])),
               _chips(['HIRA', 'EIA', 'Incident and Emergency Management', 'Waste Management'])),
    'bcm': ('''<path d="M50 40v200h320" fill="none" stroke="#dfe8ef" stroke-width="2"/>
<path d="M50 110h320" stroke="#011E41" stroke-opacity=".25" stroke-width="2" stroke-dasharray="5 7"/>
<path d="M150 110C165 110 165 215 185 215S230 150 270 125 330 110 360 110z" fill="#0793C3" fill-opacity=".12"/>
<path d="M150 40v200" stroke="#011E41" stroke-width="2" stroke-dasharray="4 6"/>
<path id="vbcm" class="v-draw slow" pathLength="1" d="M50 110H150C165 110 165 215 185 215S230 150 270 125 330 110 360 110" fill="none" stroke="#0793C3" stroke-width="4" stroke-linecap="round"/>
<circle r="8" fill="#fff" stroke="#011E41" stroke-width="3"><animateMotion dur="6s" repeatCount="indefinite"><mpath href="#vbcm"/></animateMotion></circle>
<text class="v-t" x="158" y="58">Disruption</text><text class="v-t" x="262" y="172">Recovery</text><text class="v-ts" x="56" y="100">Operations</text><text class="v-ts" x="330" y="262">Time</text>
<circle class="v-blip" cx="150" cy="110" r="7"/>''',
            _chips(['Business Impact Analysis', 'Planning', 'Continuity of Operations', 'Crises Control'])),
    'dms': ('''<g class="v-bob" style="animation-delay:-2s"><rect x="92" y="62" width="140" height="176" rx="14" fill="#e6f5fb" stroke="#dfe8ef" stroke-width="2" transform="rotate(-9 162 150)"/></g>
<g class="v-bob" style="animation-delay:-1s"><rect x="176" y="62" width="140" height="176" rx="14" fill="#fff" stroke="#dfe8ef" stroke-width="2" transform="rotate(8 246 150)"/></g>
<g class="v-bob"><rect x="130" y="48" width="140" height="190" rx="14" fill="#fff" stroke="#011E41" stroke-width="2"/>
<path d="M238 48v32h32z" fill="#e6f5fb" stroke="#011E41" stroke-width="2" stroke-linejoin="round"/>
<rect x="148" y="74" width="62" height="10" rx="5" fill="#011E41"/>
''' + ''.join('<rect class="v-pulse" %s x="148" y="%d" width="%d" height="8" rx="4" fill="#0793C3"/>' % (_d(k, 5), 104 + 22 * k, w)
              for k, w in enumerate([104, 86, 104, 70, 96])) + '''</g>
<g class="v-scan"><circle cx="236" cy="150" r="26" fill="#8fe0f8" fill-opacity=".3" stroke="#011E41" stroke-width="4"/><path d="M255 169l22 22" stroke="#011E41" stroke-width="6" stroke-linecap="round"/></g>
<circle cx="130" cy="230" r="18" fill="#0793C3"/><path d="M122 230l6 6 11-12" fill="none" stroke="#fff" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/>''',
            _chips(['Search and Index', 'Workflow Automation', 'Automated Backups', 'Activity log'])),
    'baa': ('''<polygon class="v-web" points="200,55 295.1,124.1 258.8,235.9 141.2,235.9 104.9,124.1"/><polygon class="v-web" points="200,89 262.8,134.6 238.8,208.4 161.2,208.4 137.2,134.6"/>
<polygon class="v-web" points="200,122 231.4,144.8 219.4,181.7 180.6,181.7 168.6,144.8"/>
<path class="v-web" d="M200 155V55M200 155l95.100-30.900M200 155l58.800 80.900M200 155l-58.800 80.900M200 155l-95.100-30.900"/>
<g class="v-grow" style="transform-origin:200px 155px"><polygon points="200,70 276,130 241,212 152,221 124,130" fill="#0793C3" fill-opacity=".25" stroke="#0793C3" stroke-width="3" stroke-linejoin="round"/>
''' + ''.join('<circle cx="%d" cy="%d" r="6" fill="#fff" stroke="#011E41" stroke-width="3"/>' % p for p in [(200, 70), (276, 130), (241, 212), (152, 221), (124, 130)]) + '''</g>
<g class="v-breathe"><circle cx="330" cy="56" r="30" fill="#011E41"/><path d="M330 38l5.300 11 12 1.700-8.700 8.400 2.100 12-10.700-5.700-10.700 5.700 2.100-12-8.700-8.400 12-1.700z" fill="#8fe0f8"/></g>
<circle class="v-ring v-spin" cx="200" cy="155" r="132"/>''',
            _chips(['Frameworks', 'Assessments', 'Reporting'])),
    'ems': (''.join('<path class="v-flow" d="M220 150L%s %s" fill="none" stroke="#0793C3" stroke-width="2"/>' % p
                    for p in [(220, 42), (313.5, 96), (313.5, 204), (220, 258), (126.5, 204), (126.5, 96)]) +
            ''.join('<circle class="v-hub v-pulse" %s cx="%s" cy="%s" r="15"/><text class="v-t" x="%s" y="%s" text-anchor="%s">%s</text>'
                    % (_d(k, 6), x, y, tx, ty, an, t) for k, (x, y, tx, ty, an, t) in enumerate([
                        (220, 42, 244, 34, 'start', 'People'), (313.5, 96, 336, 101, 'start', 'Compliance'), (313.5, 204, 336, 209, 'start', 'Strategy &amp; Risk'),
                        (220, 258, 244, 276, 'start', 'Security'), (126.5, 204, 104, 209, 'end', 'Internal Audit'), (126.5, 96, 104, 101, 'end', 'Knowledge Hub')])) + '''
<circle class="v-ring v-spin" cx="220" cy="150" r="62"/><circle cx="220" cy="150" r="36" fill="#fff" stroke="#011E41" stroke-width="2"/><circle class="v-beat" cx="220" cy="150" r="13" fill="#0793C3"/>''',
            ''),
}


def sol_visual(slug):
    if slug not in SOL_VIS:
        return ''
    svg, chips = SOL_VIS[slug]
    return ('<div class="vis vis-%s reveal" aria-hidden="true"><svg viewBox="0 0 %d 300">%s</svg>%s</div>'
            % (slug, 440 if slug == 'ems' else 400, svg, chips))


def build_solution(slug, abbr, name, d):
    r = '../'
    stats = ''.join('<div class="stat"><b data-count="%s" data-unit="%s">0</b><span>%s</span></div>' % (esc(n), esc(u), esc(l))
                    for n, u, l in d['perks'][:4])
    side = '<div class="stats reveal"><p class="stats-title">Perks &amp; benefits</p>%s</div>' % stats if stats else ''
    crumbs = '<p class="crumbs"><a href="../index.html">Home</a> / <a href="../solutions.html">Solutions</a> / <span>%s</span></p>' % esc(abbr)
    actions = '''<div class="hero-actions">
        <a class="btn btn-primary" href="../contact.html?solution=%s">Get a quote</a>
        <button class="btn btn-ghost" data-video="mp4" data-src="../assets/videos/home.mp4" data-title="Meet isorobot">Watch the video</button>
      </div>''' % esc(slug)
    title, desc = '%s (%s) — isorobot' % (name, abbr), d['sub'] or d['h1']
    if slug == 'erm':
        card, top, rest = erm_parts(r, stats)
        body = page_hero(esc(name), ERM_H1, ERM_LEAD, actions, crumbs, card, 'sol-hero') + top + derm(r, False) + rest
        title, desc = '%s (ERM) — isorobot' % ERM_H1, ERM_LEAD
    else:
        vis = sol_visual(slug)
        body = page_hero(esc(name), esc(sentence_case(d['h1'])), esc(sentence_case(d['sub'])), actions, crumbs, vis or side, 'sol-hero')
        if vis and stats:   # the picture takes the hero's right-hand side, so the figures move to a band just below
            body += '<section class="erm-perks">\n  <div class="container">\n    %s\n  </div>\n</section>\n' % side

    # Overview: the first sentence leads on a dark card; the rest of the same text follows as numbered points
    sents = [x.strip() for para in d['intro'] for x in re.split(r'(?<=[.!?])\s+(?=[A-Z]|isorobot)', para) if x.strip()]
    rest = []
    for x in sents[1:]:   # a very short sentence ("Don't wait!") stays with its neighbour rather than standing alone
        if rest and (len(rest[-1]) < 45 or (len(x) < 45 and x is sents[-1])):
            rest[-1] += ' ' + x
        else:
            rest.append(x)
    points = ''.join('<li class="reveal" style="--d:%dms"><span>%02d</span><p>%s</p></li>' % (60 * i, i + 1, esc(x)) for i, x in enumerate(rest))
    body += '''<section class="sol-intro">
  <div class="container ov-grid">
    <div class="ov-card%s reveal" data-abbr="%s">
      <p class="eyebrow">Overview</p><h2>%s</h2>
      <p class="ov-lead">%s</p>
      <a class="btn btn-primary" href="../contact.html?solution=%s">Talk to an expert</a>
    </div>
    <ol class="ov-list">%s</ol>
  </div>
</section>
''' % (' long' if len(abbr) > 4 else '', esc(abbr), 'isorobot %s at a glance' % esc(abbr), esc(sents[0]) if sents else '', esc(slug), points)

    if d['features']:
        cards = ''.join('<article class="feature reveal"><div class="f-ico"><svg viewBox="0 0 24 24">%s</svg></div><h3>%s</h3><p>%s</p></article>'
                        % (ICONS[i % len(ICONS)], esc(t), esc(p)) for i, (t, p) in enumerate(d['features']))
        body += '''<section class="tint">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Salient features</p><h2>What you get with isorobot %s</h2></div>
    <div class="feature-grid three">%s</div>
  </div>
</section>
''' % (esc(abbr), cards)

    body += frameworks(slug)

    if d['modules']:
        chips = ''.join('<li class="reveal"><span>%02d</span>%s</li>' % (i + 1, esc(m)) for i, m in enumerate(d['modules']))
        body += '''<section class="modules dark">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Key modules</p><h2>Connected modules that work as one</h2></div>
    <ul class="module-grid">%s</ul>
  </div>
</section>
''' % chips

    if d['faq']:
        tabs = ''.join('<button class="tab%s" role="tab" aria-selected="%s" data-tab="faq-%d">%s</button>'
                       % (' active' if i == 0 else '', 'true' if i == 0 else 'false', i, esc(t)) for i, (t, _) in enumerate(d['faq']))
        panes = ''
        for i, (_, items) in enumerate(d['faq']):
            qa = ''.join('<details%s><summary>%s</summary><div class="prose">%s</div></details>' % (' open' if j == 0 else '', esc(q), a)
                         for j, (q, a) in enumerate(items))
            panes += '<div class="tab-pane" id="faq-%d"%s>%s</div>' % (i, '' if i == 0 else ' hidden', qa)
        body += '''<section class="faq">
  <div class="container narrow">
    <div class="section-head"><p class="eyebrow">FAQ</p><h2>Your %s questions, answered</h2></div>
    <div class="tabs" role="tablist">%s</div>
    %s
  </div>
</section>
''' % (esc(abbr), tabs, panes)

    body += '''<section class="tint">
  <div class="container">
    <div class="section-head"><p class="eyebrow">More solutions</p><h2>Explore the rest of the platform</h2></div>
    <div class="solution-grid">%s</div>
  </div>
</section>
''' % sol_cards(r, slug)
    write('solutions/%s.html' % slug, title, desc, body, 'solutions')


# Wording below (frameworks, sectors, circle of excellence, "siloed systems") comes from excelledia.com/isorobot.
XL_FW = {
    'iso': ('ISO Standards Suite', 'Complete support with automatic updates as frameworks evolve.', ['9001', '27001', '22301', '31000', '42001', '45001']),
    'erm': ('Enterprise Risk Management', 'COSO ERM with real-time assessment, monitoring and mitigation.', ['COSO ERM', 'Risk registers']),
    'audit': ('Internal Audit Excellence', 'IIA Standards with automated trails and continuous improvement.', ['IIA-IPPF', 'Audit trails']),
    'perf': ('Strategic Performance', 'Balanced Scorecard with integrated KPI tracking and alignment.', ['BSC', 'KPIs']),
    'esg': ('ESG Compliance', 'Sustainability tracking, impact measurement and stakeholder reporting.', ['Environmental', 'Social', 'Governance']),
    'sector': ('Sector Regulations', 'Industry-specific compliance and monitoring built in.', ['TDRA', 'FANR', 'DOE']),
    'intl': ('International Standards', 'Multi-jurisdictional support with automated updates.', ['GDPR', 'IFRS']),
    'live': ('Always Current', "Frameworks update automatically, you're never caught off guard.", ['Auto-updates']),
}
SOL_FW = {  # which framework cards each solution page shows
    'grc': ['iso', 'sector', 'intl', 'live'], 'erm': ['erm', 'iso', 'live'], 'iam': ['audit', 'iso', 'live'],
    'csm': ['iso', 'intl', 'sector', 'live'], 'qms': ['iso', 'live'], 'hs-esg': ['esg', 'iso', 'live'],
    'bcm': ['iso', 'sector', 'live'], 'ems': ['iso', 'erm', 'audit', 'perf', 'esg', 'sector', 'intl', 'live'],
}


def fw_cards(keys):
    return ''.join('<article class="fw reveal%s"><h3>%s</h3><p>%s</p><ul>%s</ul></article>'
                   % (' fw-live' if k == 'live' else '', esc(XL_FW[k][0]), esc(XL_FW[k][1]), ''.join('<li>%s</li>' % esc(c) for c in XL_FW[k][2]))
                   for k in keys)


def frameworks(slug):
    keys = SOL_FW.get(slug)
    if not keys:
        return ''
    return '''<section class="frameworks">
  <div class="container">
    <div class="section-head"><p class="eyebrow"><span class="dot"></span> One platform. Every framework.</p><h2>Global standards. Local confidence.</h2>
      <p class="sub">isorobot unifies every compliance dimension, local regulations, international standards and industry rules, without the complexity.</p></div>
    <div class="fw-grid%s">%s</div>
  </div>
</section>
''' % ('' if len(keys) % 4 == 0 else ' few', fw_cards(keys))


XL_SECTORS = [
    ('Ministries & Government', 'Manage national strategy, ensure public-sector accountability and govern comprehensive financial risk.', '<path d="M3 21h18M5 21V10M9 21V10M15 21V10M19 21V10M2 10h20L12 3z"/>'),
    ('Telecom Regulators', 'Advanced cybersecurity, real-time compliance monitoring and robust consumer-protection frameworks.', '<path d="M12 12v9M8 21h8M7.500 7.500a6.400 6.400 0 0 0 0 9M16.500 7.500a6.400 6.400 0 0 1 0 9M4.500 4.500a10.600 10.600 0 0 0 0 15M19.500 4.500a10.600 10.600 0 0 1 0 15"/><circle cx="12" cy="12" r="1.500"/>'),
    ('Global Corporations', 'Align strategy execution, integrate performance management and surface real-time executive insight.', '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.200 3 14.800 0 18M12 3c-3 3.200-3 14.800 0 18"/>'),
    ('Industrial & Energy', 'Smart asset management, comprehensive regulatory adherence and audit readiness across critical sectors.', '<path d="M13 2L5 13h6l-1 9 8-11h-6z"/>'),
    ('Agile SMEs', 'Streamline the whole business, clarify the regulatory landscape and simplify audits for competitive edge.', '<path d="M5 15c-1 2-1.500 4-1 5 1 .5 3 0 5-1M9 19l-4-4c2-6 6-10 14-11-1 8-5 12-11 14z"/><circle cx="14.500" cy="9.500" r="1.500"/>'),
    ('Banking & Finance', 'Embed resilient GRC and business continuity so institutions stay compliant, auditable and ahead of regulation.', '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>'),
]
# Circle of Excellence: outer capabilities, clockwise from the top, each pointing at the solution that covers it
XL_CIRCLE = [('Information & Cyber Security', 'csm'), ('Internal Audit', 'iam'), ('Compliance', 'grc'), ('Business Continuity', 'bcm'),
             ('Strategy', 'ems'), ('Governance', 'grc'), ('Risk', 'erm')]
XL_UNIFIED = [
    ('Unlock strategic performance', 'Seamlessly connect high-level objectives to day-to-day operations, so every action contributes to your overarching goals.'),
    ('Ensure absolute compliance', 'Automate regulatory adherence and risk management, safeguarding your organisation against an evolving compliance landscape.'),
    ('Lead with data-driven confidence', 'Real-time insight and predictive analytics that empower decisive, impactful leadership, and future-proof the enterprise.'),
]


def _erm_vis():
    col = ['#d6f0fa', '#a5dcf2', '#5cc3e6', '#0793C3', '#046a92', '#011E41']
    cells = ''
    for i in range(5):
        for j in range(5):
            lvl = min(5, (i + (4 - j)) * 5 // 8 + (1 if i + (4 - j) > 6 else 0))
            cells += '<rect x="%d" y="%d" width="46" height="40" rx="8" fill="%s"/>' % (88 + i * 52, 28 + j * 46, col[lvl])
    svg = cells + ('<circle class="v-beat" cx="267" cy="94" r="9" fill="#fff"/><circle class="v-beat" cx="163" cy="186" r="7" fill="#fff" style="animation-delay:-.9s"/>'
                   '<text class="v-ts" x="215" y="282" text-anchor="middle">Likelihood</text>'
                   '<text class="v-ts" x="66" y="143" text-anchor="middle" transform="rotate(-90 66 143)">Impact</text>')
    return ('<div class="vis vis-erm" aria-hidden="true"><svg viewBox="0 0 400 300">%s</svg>%s</div>'
            % (svg, _chips(['Isorobot Assessment', 'Confidence Score', 'AI Reasoning', 'Emerging Signals'])))


def build_solutions_index(data):
    import math
    tabs = panes = ''
    for k, (slug, abbr, name, _) in enumerate(SOLUTIONS):
        d = data[slug]
        blurb = ERM_LEAD if slug == 'erm' else (d['intro'][0] if d['intro'] else d['sub'])
        blurb = blurb if len(blurb) < 260 else blurb[:250].rsplit(' ', 1)[0] + '…'
        vis = _erm_vis() if slug == 'erm' else sol_visual(slug).replace(' reveal"', '"')
        perks = ''.join('<div><b>%s<i>%s</i></b><span>%s</span></div>' % (esc(n), esc(u), esc(l)) for n, u, l in d['perks'][:3])
        tabs += ('<button class="sx-tab%s" role="tab" aria-selected="%s" aria-controls="sx-%s"><span class="mm-ico"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></span>'
                 '<span class="sx-tt"><b>%s</b><small>%s</small></span></button>'
                 % (' active' if k == 0 else '', 'true' if k == 0 else 'false', slug, SOL_ICONS[slug], esc(abbr), esc(name)))
        panes += '''<div class="sx-pane" id="sx-%s" role="tabpanel"%s>
          <div class="sx-vis">%s</div>
          <div class="sx-info">
            <p class="sx-abbr">%s%s</p>
            <h3>%s</h3>
            <p>%s</p>
            %s
            <p class="sx-actions"><a class="btn btn-primary" href="solutions/%s.html">Explore %s</a><a class="btn btn-outline" href="contact.html?solution=%s">Get a quote</a></p>
          </div>
        </div>''' % (slug, '' if k == 0 else ' hidden', vis, esc(abbr), ' <span>✦ AI</span>' if slug == 'erm' else '', esc(name), esc(blurb),
                    ('<div class="sx-perks">%s</div>' % perks) if perks else '', slug, esc(abbr), slug)

    ring = spokes = ''
    abbr_of = dict((sl, ab) for sl, ab, _, _ in SOLUTIONS)
    for k, (label, slug) in enumerate(XL_CIRCLE):
        a = math.radians(k * 360.0 / len(XL_CIRCLE) - 90)
        ca, sa = math.cos(a), math.sin(a)
        ring += ('<a class="coe-cap" href="solutions/%s.html" style="left:%.2f%%;top:%.2f%%;--k:%d"><i><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg><em>%s</em></i>%s</a>'
                 % (slug, 50 + 38.5 * ca, 50 + 38.5 * sa, k, SOL_ICONS[slug], esc(abbr_of[slug]), esc(label)))
        spokes += ('<line class="coe-spoke" style="--k:%d" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>'
                   % (k, 50 + 38.5 * ca, 50 + 38.5 * sa, 50 + 24.5 * ca, 50 + 24.5 * sa))
    lines = ('<svg class="coe-lines" viewBox="0 0 100 100" aria-hidden="true"><circle class="coe-orbit" cx="50" cy="50" r="38.5"/>'
             '<circle class="coe-halo" cx="50" cy="50" r="27.5"/>%s</svg>' % spokes)
    body = '''<section class="sx-hero dark">
  <div class="container sx-hero-grid">
    <div class="sx-hero-copy">
      <p class="eyebrow"><span class="dot"></span> Our solutions</p>
      <h1>One platform. <em>Every management system.</em></h1>
      <p class="lead">From governance, risk and compliance to audit, quality, cyber security and business continuity — choose a single solution or run them all together as one enterprise management system.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="#explorer">Explore the solutions</a>
        <a class="btn btn-ghost" href="contact.html">Request a demo</a>
      </div>
      <p class="coe-note"><b>Circle of Excellence</b> People, Process &amp; Assets at the core, surrounded by every capability your enterprise needs. Tap any area to explore.</p>
    </div>
    <div class="coe" aria-label="The isorobot Circle of Excellence">
      %s
      <div class="coe-core"><span>People</span><span>Process</span><span>Assets</span><span>Projects</span><b><img src="assets/images/isororbot-logo.svg" alt="isorobot" width="150" height="35"></b></div>
      %s
    </div>
  </div>
</section>
<section class="sx-sec" id="explorer">
  <div class="container">
    <div class="section-head center">
      <p class="eyebrow"><span class="dot"></span> One system, end to end</p>
      <h2>25+ smart modules. Zero Silos.</h2>
    </div>
    <div class="sx reveal" id="sx">
      <div class="sx-tabs" role="tablist" aria-label="Solutions">%s</div>
      <div class="sx-stage">%s</div>
    </div>
  </div>
</section>
<section class="unified dark">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow"><span class="dot"></span> Your enterprise, unified</p>
      <h2>The era of siloed systems is over.</h2>
      <p class="sub">Unlike rigid traditional software, isorobot adapts to your structure and strategy, the central nervous system that keeps every decision aligned.</p>
    </div>
    <div class="uni-grid">%s</div>
  </div>
</section>
''' % (lines, ring, tabs, panes,
       ''.join('<article class="uni reveal"><span>%02d</span><h3>%s</h3><p>%s</p></article>' % (n + 1, esc(t), esc(p)) for n, (t, p) in enumerate(XL_UNIFIED)))
    body += frameworks('ems').replace('<section class="frameworks">', '<section class="frameworks" id="frameworks">')
    body += '''<section class="sectors tint">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow"><span class="dot"></span> Proven across sectors</p>
      <h2>Governed for nations. Optimised for enterprise.</h2>
      <p class="sub">The strategic clarity, control and confidence to lead, at any size, in any sector, however complex.</p>
    </div>
    <div class="sector-grid">%s</div>
  </div>
</section>
''' % ''.join('<article class="sector reveal"><span class="s-ico"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></span><div><h3>%s</h3><p>%s</p></div></article>'
               % (ic, esc(t), esc(p)) for t, p, ic in XL_SECTORS)
    write('solutions.html', 'Solutions — isorobot', 'All isorobot solutions: GRC, ERM, internal audit, cyber security, QMS, HS & ESG, BCM, DMS, business assessments and the full enterprise management system.', body, 'solutions')


# ---------------------------------------------------------------- about
ABOUT_STATS = [('50', 'Countries with completed assignments'), ('100', 'Ministries & government engaged'),
               ('200', 'Man-years of consulting experience'), ('500', 'Digital transformation projects'),
               ('90', 'AI projects'), ('80', 'International partners'), ('500', 'Consulting customers'),
               ('6000', 'Certified professionals'), ('15000', 'Trained professionals')]
SERVICES = ['Digital Transformation', 'Innovation Frameworks & Technology', 'Business Process Improvement',
            'Governance, Risk & Compliance', 'Strategy & Performance Management', 'ISO Management Systems',
            'Information Security & Business Continuity', 'Quality, Health, Safety & Environment',
            'Artificial Intelligence Business Analytics', 'Virtual, Augmented & Mixed Reality Solutions',
            'Education & Workforce Development', 'Internal Audit']
MILESTONES = [
    ('2010–17', ['isorobot v1 launched', 'Signed our projects in UAE & the UK', 'Partnered with 20+ leading organisations in APAC & GCC',
                 '25 successful implementations of isorobot across the globe']),
    ('2018–20', ['isorobot v2 launched', 'Best Business Optimization Solution Award 2020']),
    ('2021', ['Intelligent Automation Solution Provider 2021', 'Best Tech-focused Management Consulting Firm 2021', 'Corporate Excellence Award 2021']),
    ('2022', ['Promising recognition at the 20th Regional Audit Conference', 'isorobot becomes a G-Cloud 13 approved supplier',
              'Corporate Excellence Award 2022', 'Featured in the Leeds City Region Tech Climbers List 2022']),
    # Added on request (not on the live site). Wording is a draft.
    ('2023–26', ['Dynamic Enterprise Risk Management introduced',
                 'AI intelligence brought into isorobot: AI-generated risk assessments, AI Recommended Plans and an AI Companion']),
]

# Team data supplied by Abel Aby from each person's LinkedIn profile.
# TEAM_ROLES: the one-line position on the card.  TEAM_FULL: the longer title shown in the profile popup (defaults to the card one).
# TEAM_BIO: the popup text; a string is a paragraph, a list is a bulleted list. People without an entry get no popup.
TEAM_ROLES = {
    'Muhamed Farooque': 'Founder & CEO',
    'Harish Nair': 'Partner',
    'Mohammed Shabeer': 'Partner',
    'Varughese Thomas': 'Partnership & Alliance Director',
    'Zachariya Parakkal': 'Business Manager',
    'Shabnam Farooque': 'Partner, Support Service',
    'Shafeeq Mohamed': 'Finance Controller',
}
TEAM_FULL = {
    'Muhamed Farooque': 'Founder & CEO, Excelledia & isorobot',
    'Shafeeq Mohamed': 'Finance Controller, Excelledia Ventures Ltd',
    'Abel Aby': 'Head of Design and Program Management',
}
TEAM_BIO = {
    'Muhamed Farooque': [['AI Governance & Enterprise GRC', 'ISO 42001 · EU AI Act · NIST AI RMF · ISO 27001 · ISO 22301',
                          '26 yrs in ISO, Risk & Compliance']],
    'Harish Nair': [
        'Currently leading organizations practice and owning P/L responsibility for Consulting & Advisory assignments in areas like Risk Advisory, Information Security, Business Continuity and Resilience, Process Improvement, Digital Transformation, Health & Safety, Sustainability, and Quality.',
        'Guiding firms’ regional strategy and direction; has built high-performing teams, works hands-on with clients that are of repute on consulting & auditing assignments.'],
    'Mohammed Shabeer': [
        'Launching and developing the services of Excelledia in the region, while being focused on acquiring and managing medium to large accounts. Overseeing the People, Process and Technology domains of the business, building creative concepts and implementing innovative solutions that makes life easier for internal and external clients.',
        'A generalist with hands on experience in Strategy, Profitability, Business Expansion, Project Management, Employee Engagement, Digitization, Content Creation, Blended Learning, Learning Journeys, Learning Management System, Internal Audit, Quality, ISO Standards (ISO 29993, 29994, 21001, 90001, 44001, 56002, 10667), Animated Content, Writing, Psychometric Assessments, Individual values, Talent Mapping, Coaching, Training, Concept Creation and Storification.'],
    'Varughese Thomas': [
        'Competent and diligent professional with an experience of overall 8 years involved in Certification, Event Production, Learning and Development, Training, Business Development, Strategy Planning, Customer Relationship Management & Revenue Generation, Work Force Administration; currently spearheading as Conference Producer and Business Development Manager in Excelledia Management Consultancy.',
        'Highly successful and hardworking 5 Years of experience in GCC Market as a Relationship officer for multiple product in banking sector and as an Event Producer and Business Development Manager in Education / Training Sector.',
        'Possess knowledge of deciding on content, scheduling trainers, securing training locations, hotels, materials, agendas, invitations, diplomas, and evaluations, Business Development, Commercial Matters, Sales, Customer Relationship Management and Liaison & Coordination and Oversaw over 100+ full and half-day events (conferences, seminars, workshops).',
        'Possess experience in optimizing business operations, business development, expansion of marketing network while managing and understanding competition and consequently achieving high productivity standards.',
        'Outstanding Relationship Management skills, articulate, combine strong business acumen with the ability to conceive profitable and efficient solutions utilizing technology.',
        'Now, Acting as partnership and Alliance Director for Excelledia Ventures Across the Globe to have our 7 ventures like, ISOROBOT, DESIGN SPACE, XIRO, Ai-CeO, Chief Officers Club, CEO Analytics, LEE.',
        'Self-confidence and 100% committed in whatever I’m doing. Hardworking and happy to take the job what others are not willing to take ready to face challenges and risk for future benefits.'],
    'Zachariya Parakkal': [
        'With over 14 years of industry experience, I’ve spent the last 12 years helping enterprises transform through strategic consulting and innovative technology solutions. I work closely with customers and partners across the globe—especially in the Middle East—to deliver value-driven outcomes in Governance, Risk, and Compliance (GRC), strategy, and operational excellence.',
        'Additionally, I lead R&D and innovations at isorobot, an award-winning GRC automation platform. I contribute significantly to annual business revenue by streamlining processes and optimizing delivery across consulting and technology projects.',
        'What I Bring to the Table',
        ['GRC Project Implementation across diverse sectors', 'Enterprise, Operational & Fraud Risk Management', 'Business Continuity Management',
         'Strategy Management (Balanced Scorecard & beyond)', 'Quality, Health & Safety Consulting & Automation',
         'Strong leadership in cross-functional and multicultural teams'],
        'Standards, Frameworks and Regulations:',
        ['ISO 9001:2015, ISO 14001:2015, ISO 45001:2018, ISO 31000:2018 & ISO 22301:2019 standards.', 'Lean Six Sigma Green Belt and Lean Construction.',
         'Balanced Score Card', 'ISO 27001:2022, NIST CSF, NIA, NCA, FIFA CSF, ISR']],
    'Abel Aby': [
        'As the Head of Design and Program Management at Excelledia, my leadership is built on 10+ years of comprehensive experience spanning both UI/UX Design and rigorous Program Management. This deep tenure has equipped me with the unique capability to consistently bridge the gap between creative vision and executable strategy, ensuring our products are not just human-centered and delightful, but delivered efficiently and on budget.',
        'I specialize in integrating Design Thinking into PMO frameworks, using design artifacts for early risk mitigation, reducing costly scope creep, and driving team alignment. I establish scalable DesignOps processes that tie program success directly to critical product KPIs, emphasizing accountability across all initiatives. My focus is on scaling high-performing teams and fostering a culture where design excellence and disciplined execution are equally prioritized.'],
}
# People to add who are not on the live site: dicts with name, role, and optional img / linkedin / email.
TEAM_EXTRA = [{'name': 'Abel Aby', 'role': 'Head of Design & Program Management', 'img': 'assets/images/abel.jpg', 'linkedin': 'https://www.linkedin.com/in/abelabi/', 'email': 'abel@excelledia.com'}]

BIO_MODAL = '''<div class="modal bio-modal" id="bioModal" role="dialog" aria-modal="true" aria-labelledby="bioName" hidden>
  <div class="modal-backdrop" data-bio-close></div>
  <div class="modal-box bio-box">
    <button class="modal-close" data-bio-close aria-label="Close profile">×</button>
    <div class="bio-head"><div class="m-face bio-face"></div><div><h3 id="bioName"></h3><p class="bio-role"></p><p class="m-links bio-links"></p></div></div>
    <div class="bio-text prose"></div>
  </div>
</div>
'''


def member(name, img='', linkedin='', email='', lead=False):
    """One team card. `lead` is the wide first card, which also shows the popup's bullet list as chips."""
    role = TEAM_ROLES.get(name, '')
    full = TEAM_FULL.get(name, role)
    links = ''
    if linkedin:
        links += '<a href="%s" target="_blank" rel="noopener" aria-label="%s on LinkedIn">in</a>' % (esc(linkedin), esc(name))
    if email:
        links += '<a href="mailto:%s" aria-label="Email %s">@</a>' % (esc(email), esc(name))
    if img:
        face = '<img src="%s" alt="%s" loading="lazy">' % (esc(img), esc(name))
    else:
        face = '<span class="m-mono" aria-hidden="true">%s</span>' % esc(''.join(w[0] for w in name.split()[:2]).upper())
    bio = tags = ''
    items = TEAM_BIO.get(name)
    if items:
        bio = '<template>%s</template>' % ''.join(
            ('<ul>%s</ul>' % ''.join('<li>%s</li>' % esc(i) for i in x)) if isinstance(x, list) else '<p>%s</p>' % esc(x) for x in items)
        links += '<button type="button" class="m-more" data-bio aria-label="About %s">Profile</button>' % esc(name)
        if lead and isinstance(items[0], list):
            tags = '<ul class="m-tags">%s</ul>' % ''.join('<li>%s</li>' % esc(i) for i in items[0])
    shown = full if lead else role
    return ('<article class="member reveal%s%s" data-role="%s"><div class="m-face">%s</div><div class="m-body"><h3>%s</h3>%s%s'
            '<p class="m-links">%s</p></div>%s</article>'
            % (' lead' if lead else '', ' has-bio' if bio else '', esc(full), face, esc(name),
               ('<p class="m-role" title="%s">%s</p>' % (esc(shown), esc(shown))) if shown else '', tags, links, bio))


def build_about():
    doc = fetch(LIVE + '/about-us', 'about.html')
    team = ''
    for t in doc.xpath("//div[%s]" % C('team')):
        name = text(first(t, './/h5'))
        im = first(t, './/img')
        img = asset(im.get('src', '') if im is not None else '')
        li = em = ''
        for a in t.xpath('.//a'):
            h = a.get('href') or ''
            if 'linkedin' in h:
                li = h
            elif h.startswith('mailto:'):
                em = h[7:]
        if name:
            team += member(name, img, li, em, lead=not team)
    for x in TEAM_EXTRA:
        TEAM_ROLES[x['name']] = x.get('role', '')
        team += member(x['name'], x.get('img', ''), x.get('linkedin', ''), x.get('email', ''))

    faces = ''.join('<img src="%s" alt="" loading="lazy">' % esc(asset(first(t, './/img').get('src', '')))
                    for t in doc.xpath("//div[%s]" % C('team'))[:5] if first(t, './/img') is not None)
    jump = ('<nav class="jump" aria-label="On this page"><a href="#who">Who we are</a><a href="#numbers">In numbers</a>'
            '<a href="#team">Team</a><a href="#services">Services</a><a href="#journey">Milestones</a></nav>')
    side = ('<a class="about-card reveal" href="#team"><div class="faces">%s</div><b>Meet our team</b>'
            '<div class="ac-nums"><div><b data-count="80" data-unit="+">0</b><span>International partners</span></div>'
            '<div><b data-count="50" data-unit="+">0</b><span>Countries with completed assignments</span></div></div></a>' % faces)
    body = page_hero('About us', 'An essential ingredient for any business to be successful',
                     'Excelledia is a leading technology-enabled business performance improvement company. With our expertise in multiple sectors, we empower businesses to scale up. We focus on business optimization, people, process, technology and operational risks — with function-specific solutions that are easy to plug in to any business.',
                     jump, '', side, 'about-hero')
    body += '''<section class="who" id="who">
  <div class="container who-grid">
    <div class="who-head reveal">
      <p class="eyebrow">Who we are</p>
      <h2>Born from<br> Excelledia’s expertise</h2>
      <svg class="who-art" viewBox="0 0 370 322" aria-hidden="true">
        <defs><clipPath id="xWin"><rect x="30" y="166" width="310" height="148" rx="14"/></clipPath></defs>
        <path class="x-flow" d="M70 74C70 124 185 112 185 164"/><path class="x-flow f2" d="M185 70V164"/><path class="x-flow f3" d="M300 74C300 124 185 112 185 164"/>
        <g class="x-src">
          <rect class="x-card" x="46" y="12" width="48" height="60" rx="9"/>
          <rect class="x-ink" x="56" y="24" width="20" height="6" rx="3"/><rect class="x-soft" x="56" y="37" width="28" height="5" rx="2.500"/><rect class="x-soft" x="56" y="47" width="22" height="5" rx="2.500"/><rect class="x-soft" x="56" y="57" width="26" height="5" rx="2.500"/>
        </g>
        <g class="x-src s2">
          <circle class="x-card" cx="185" cy="40" r="29"/>
          <circle class="x-ink" cx="185" cy="32" r="8"/><path class="x-ink" d="M169 57a16 14 0 0 1 32 0z"/>
        </g>
        <g class="x-src s3">
          <circle class="x-card" cx="300" cy="42" r="29"/>
          <path class="x-tick" d="M300 19v5M300 60v5M277 42h5M318 42h5"/>
          <path class="x-hand h" d="M300 42V30"/><path class="x-hand" d="M300 42V25"/><circle class="x-ink" cx="300" cy="42" r="3.500"/>
        </g>
        <g class="x-win">
          <rect class="x-frame" x="30" y="166" width="310" height="148" rx="14"/>
          <g clip-path="url(#xWin)">
            <rect class="x-top" x="30" y="166" width="310" height="26"/>
            <rect class="x-side" x="30" y="192" width="64" height="122"/>
          </g>
          <circle class="x-dot" cx="46" cy="179" r="3.500"/><circle class="x-dot" cx="58" cy="179" r="3.500"/><circle class="x-dot" cx="70" cy="179" r="3.500"/>
          <rect class="x-nav on" x="40" y="206" width="44" height="8" rx="4"/><rect class="x-nav" x="40" y="224" width="36" height="8" rx="4"/><rect class="x-nav" x="40" y="242" width="42" height="8" rx="4"/><rect class="x-nav" x="40" y="260" width="30" height="8" rx="4"/><rect class="x-nav" x="40" y="278" width="38" height="8" rx="4"/>
          <g class="x-tile" style="--i:0"><rect x="106" y="202" width="68" height="30" rx="8"/><rect class="x-tl" x="115" y="210" width="30" height="5" rx="2.500"/><rect class="x-tl b" x="115" y="220" width="46" height="5" rx="2.500"/></g><g class="x-tile" style="--i:1"><rect x="182" y="202" width="68" height="30" rx="8"/><rect class="x-tl" x="191" y="210" width="38" height="5" rx="2.500"/><rect class="x-tl b" x="191" y="220" width="28" height="5" rx="2.500"/></g><g class="x-tile" style="--i:2"><rect x="258" y="202" width="68" height="30" rx="8"/><rect class="x-tl" x="267" y="210" width="26" height="5" rx="2.500"/><rect class="x-tl b" x="267" y="220" width="42" height="5" rx="2.500"/></g>
          <path class="x-base" d="M106 303H262"/>
          <rect class="x-bar" style="--i:0" x="110" y="280" width="16" height="22" rx="4" opacity=".35"/><rect class="x-bar" style="--i:1" x="136" y="268" width="16" height="34" rx="4" opacity=".5"/><rect class="x-bar" style="--i:2" x="162" y="274" width="16" height="28" rx="4" opacity=".4"/><rect class="x-bar" style="--i:3" x="188" y="256" width="16" height="46" rx="4" opacity=".65"/><rect class="x-bar" style="--i:4" x="214" y="262" width="16" height="40" rx="4" opacity=".55"/><rect class="x-bar" style="--i:5" x="240" y="244" width="16" height="58" rx="4" opacity="1"/>
          <circle class="x-ring" cx="300" cy="274" r="21"/><circle class="x-prog" cx="300" cy="274" r="21" transform="rotate(-90 300 274)"/>
          <path class="x-ok" d="M291 274l6.500 6.500l12 -13"/>
        </g>
      </svg>
    </div>
    <ol class="who-tree">
      <li class="who-card reveal">
        <span class="who-tag">The company</span>
        <h3>Excelledia</h3>
        <p>Our presence is wide-spread across the world with 80+ international partners, working with the aim of providing continuous process improvement and business performance management with our flagship tool — isorobot.</p>
      </li>
      <li class="who-card flagship reveal">
        <span class="who-tag">The flagship tool</span>
        <h3><img src="assets/images/isororbot-logo.svg" alt="isorobot" width="150" height="35"></h3>
        <p>isorobot is the futuristic enterprise management system that incorporates best practices from across the globe, enabling businesses to automate their operations to derive business objectives while remaining compliant and ready for all business contingencies.</p>
      </li>
    </ol>
  </div>
</section>
<section class="dark belief">
  <div class="container narrow">
    <figure class="reveal">
      <blockquote>For a business to be successful, we need to work for a vision, mission, and goals. To succeed, the <em>people, process and technology</em> must bind together to understand business best practice frameworks — be it ISO management systems, legal and regulatory frameworks, governance, risk, compliance, business excellence and process improvement models, internal audit, benchmarking, assessments, and award programmes across industry and regions.</blockquote>
    </figure>
  </div>
</section>
<section class="tint" id="numbers">
  <div class="container">
    <div class="section-head"><p class="eyebrow">In numbers</p><h2>A faster return on investment for companies of every size</h2></div>
    <div class="num-grid">%s</div>
  </div>
</section>
<section class="clients">
  <div class="container"><div class="section-head"><p class="eyebrow">Our clients</p><h2>Trusted by top organisations in more than <span class="hl">30 countries</span></h2></div></div>
  <div class="marquee" aria-hidden="true"><div class="marquee-track" id="marquee1"></div></div>
  <div class="marquee reverse" aria-hidden="true"><div class="marquee-track" id="marquee2"></div></div>
</section>
<section class="tint" id="team">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Leadership</p><h2>The people behind isorobot</h2></div>
    <div class="team-grid">%s</div>
  </div>
</section>
<section id="services">
  <div class="container">
    <div class="section-head"><p class="eyebrow">What we do</p><h2>A service portfolio for every stage of your transformation</h2></div>
    <ul class="module-grid light">%s</ul>
  </div>
</section>
<section class="dark milestones" id="journey">
  <div class="container">
    <div class="section-head center"><p class="eyebrow">Milestones</p><h2>Our journey so far</h2></div>
    <ol class="road">%s</ol>
  </div>
</section>
''' % (''.join('<div class="num reveal"><b data-count="%s" data-unit="+">0</b><span>%s</span></div>' % (n, esc(l)) for n, l in ABOUT_STATS),
       team,
       ''.join('<li class="reveal"><span>%02d</span>%s</li>' % (i + 1, esc(s)) for i, s in enumerate(SERVICES)),
       ''.join('<li class="jr reveal%s"><div class="jr-year">%s</div><div class="jr-card">%s<ul>%s</ul></div></li>'
               % (' now' if i == len(MILESTONES) - 1 else '', y, '<span class="tag ai">✦ Latest</span>' if i == len(MILESTONES) - 1 else '',
                  ''.join('<li>%s</li>' % esc(x) for x in items)) for i, (y, items) in enumerate(MILESTONES)))
    body += BIO_MODAL
    write('about.html', 'About us — isorobot', 'Excelledia is a leading technology-enabled business performance improvement company and the team behind isorobot.', body, 'about')


# ---------------------------------------------------------------- webinars
WEBINARS = [
    ('O3Qvh4DI1bc', '17 Aug 2022', 'Gearing up to overcome the challenges of implementing an effective Integrated Management System',
     'Your company already has an ISO management system, but is confused when a key employee is transferred to another division? Follow the isorobot webinar that will provide the best solution for your problems.'),
    ('tn2_RWt17c8', '7 Jul 2022', 'Introducing a Robust Enterprise Management System to the Work-a-day Australian Market',
     'This webinar discusses the advantages of establishing an enterprise solution as well as some of the typical challenges that occur when a business does not have a single system to handle multiple processes and frameworks.'),
    ('4m2T8UMalf4', '30 Jun 2022', 'Enterprise Management System Solution to Improve Company Added Value & Profitability',
     'Focusing on change is the key to successful digital transformation programmes. Learn how process management, compliance and improvement strategies combine at the corporate level, and how the world’s top businesses implemented their enterprise management systems.'),
]


def build_webinars():
    cards = ''.join('''<article class="web-card reveal">
      <button class="thumb" data-video="yt" data-src="%s" data-title="%s" aria-label="Play webinar: %s"><img src="https://i.ytimg.com/vi/%s/hqdefault.jpg" alt="" loading="lazy"><span class="play-big"></span></button>
      <div class="web-body"><p class="tag">On demand · %s</p><h3>%s</h3><p>%s</p>
        <button class="link-btn" data-video="yt" data-src="%s" data-title="%s">Watch now →</button></div>
    </article>''' % (v, esc(t), esc(t), v, d, esc(t), esc(p), v, esc(t)) for v, d, t, p in WEBINARS)
    body = page_hero('Webinars', 'Learn from the experts',
                     'Discover the latest industry insights from leading experts in our webinars — the tricks and tips that will help you succeed.',
                     '<div class="hero-actions"><a class="btn btn-primary" href="contact.html">Register your interest</a><a class="btn btn-ghost" href="https://www.youtube.com/channel/UCUb8RiSTMo41HQ4qqu-ftHg" target="_blank" rel="noopener">YouTube channel</a></div>',
                     side='<div class="soon glass reveal"><span class="pulse"></span><p class="tag">Upcoming</p><h3>New webinar coming soon</h3><p>Uncertain of where to begin or how to adhere to ISO 22301 and 27001? Stay tuned!</p></div>')
    body += '''<section>
  <div class="container">
    <div class="section-head"><p class="eyebrow">On demand</p><h2>Catch up on our past webinars</h2><p class="sub">Write to us if you would like to see a demo or access the webinar files.</p></div>
    <div class="web-list">%s</div>
  </div>
</section>
''' % cards
    write('webinars.html', 'Webinars — isorobot', 'On-demand isorobot webinars on integrated and enterprise management systems.', body, 'resources')


# ---------------------------------------------------------------- blog
def build_blog():
    doc = fetch(LIVE + '/blog', 'blog.html')
    posts, seen = [], set()
    for b in doc.xpath("//div[%s]" % C('blogs')):
        a = first(b, ".//a[contains(@href,'/blog/')]")
        if a is None:
            continue
        url = a.get('href')
        slug = slugify(url.rstrip('/').split('/')[-1])
        if slug in seen:
            continue
        seen.add(slug)
        cover = first(b, ".//img[%s]" % C('b-img'))
        spans = [text(s) for s in b.xpath(".//div[%s]//span" % C('type-time'))]
        posts.append({'url': url, 'slug': slug, 'title': text(first(b, './/h2')), 'excerpt': text(first(b, './p')),
                      'author': text(first(b, ".//div[%s]//span" % C('b-user'))), 'date': spans[0] if spans else '',
                      'cover_src': cover.get('src') if cover is not None else ''})
    print('blog posts:', len(posts))

    with ThreadPoolExecutor(8) as ex:
        docs = list(ex.map(lambda p: fetch(p['url'], 'blog-' + p['slug'] + '.html'), posts))
        covers = list(ex.map(lambda p: asset(p['cover_src']), posts))
    for p, c in zip(posts, covers):
        p['cover'] = c
    # list view: a drawn cover per post, in the site's colours (build/covers.py)
    import importlib.util
    spec = importlib.util.spec_from_file_location('covers', os.path.join(HERE, 'covers.py'))
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)
    os.makedirs(os.path.join(ROOT, 'assets', 'blog-covers'), exist_ok=True)
    for p, (motif, theme) in zip(posts, cv.assign(posts)):
        p['list_cover'] = 'assets/blog-covers/%s.svg' % p['slug']
        with open(os.path.join(ROOT, p['list_cover']), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(cv.svg(p['slug'], motif, theme))

    def card(p, r):
        img = '<img src="%s%s" alt="" width="640" height="360" loading="lazy">' % (r, esc(p['list_cover']))
        return '''<a class="post reveal" href="%sblog/%s.html" data-search="%s">
      <span class="post-img">%s</span>
      <span class="post-body"><span class="tag">%s</span><span class="post-title">%s</span><span class="post-ex">%s</span>
      <span class="post-meta">%s<i>Read more →</i></span></span>
    </a>''' % (r, p['slug'], esc((p['title'] + ' ' + p['excerpt']).lower()), img, esc(p['date']), esc(p['title']), esc(p['excerpt']), esc(p['author']))

    body = page_hero('isorobot blog', 'Get ahead with business process automation &amp; management insights',
                     'Top business process improvement tips, expert advice, innovation, information, event briefings, and more.',
                     '<label class="search"><span class="sr">Search articles</span><input type="search" id="postSearch" placeholder="Search %d articles…"></label>' % len(posts))
    body += '<section><div class="container"><div class="post-grid" id="postGrid">%s</div><p class="center empty" id="postEmpty" hidden>No articles match your search.</p></div></section>\n' % ''.join(card(p, '') for p in posts)
    write('blog.html', 'Blog — isorobot', 'Business process improvement tips, expert advice and insights from the isorobot team.', body, 'resources')

    ok = 0
    for i, (p, d) in enumerate(zip(posts, docs)):
        col = first(d, "//section[%s]//div[%s]" % (C('blog-details'), C('col-lg-8')))
        if col is None:
            print('  ! no article body for', p['slug'])
            continue
        for junk in col.xpath("./h1|./img[%s]|./div[%s]" % (C('blog-img'), C('date-time'))):
            junk.drop_tree()
        content = clean(col, '../')
        more = [q for q in posts if q is not p][:3] if i >= 3 else [q for q in posts[:4] if q is not p][:3]
        crumbs = '<p class="crumbs"><a href="../index.html">Home</a> / <a href="../blog.html">Blog</a></p>'
        meta = '<p class="post-by">%s · %s</p>' % (esc(p['author']), esc(p['date']))
        body = page_hero('Blog', esc(p['title']), '', meta, crumbs, cls='article-hero')
        cover = '<img class="article-cover" src="../%s" alt="">' % esc(p['cover']) if p['cover'].startswith('assets/') else ''
        body += '''<section class="article">
  <div class="container narrow">
    %s
    <div class="prose">%s</div>
    <p class="back"><a href="../blog.html">← All articles</a></p>
  </div>
</section>
<section class="tint">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Keep reading</p><h2>More from the blog</h2></div>
    <div class="post-grid">%s</div>
  </div>
</section>
''' % (cover, content, ''.join(card(q, '../') for q in more))
        write('blog/%s.html' % p['slug'], p['title'] + ' — isorobot blog', p['excerpt'], body, 'resources')
        ok += 1
    print('articles written:', ok)


# ---------------------------------------------------------------- contact
def build_contact():
    chips = ''.join('<label><input type="radio" name="solution" value="%s" required><span title="%s">%s</span></label>' % (s, esc(n), esc(a))
                    for s, a, n, _ in SOLUTIONS)
    f = lambda label, name, typ='text', req=True, auto='': '<label class="field"><input type="%s" name="%s" placeholder=" "%s%s><span>%s%s</span></label>' % (
        typ, name, ' required' if req else '', (' autocomplete="%s"' % auto) if auto else '', label, ' *' if req else '')
    form = '''<form class="form reveal" id="contactForm" novalidate>
      <h2 class="form-title">Request a demo</h2>
      <div class="form-row">%s%s</div>
      <div class="form-row">%s%s</div>
      <div class="form-row">%s%s</div>
      %s
      <fieldset class="chips"><legend>Solution *</legend>%s</fieldset>
      <label class="field"><textarea name="message" rows="3" placeholder=" "></textarea><span>Describe your inquiry</span></label>
      <label class="check"><input type="checkbox" name="newsletter"> Subscribe to our newsletter</label>
      <button class="btn btn-primary" type="submit">Submit</button>
      <p class="form-note" id="formNote" role="status" hidden></p>
    </form>''' % (f('First name', 'first_name', auto='given-name'), f('Last name', 'last_name', req=False, auto='family-name'),
                 f('Organization', 'organization', auto='organization'), f('Job role', 'job_role', auto='organization-title'),
                 f('Country', 'country', auto='country-name'), f('Business email', 'email', 'email', auto='email'),
                 f('Phone number', 'phone', 'tel', auto='tel'), chips)
    perks = [('75', 'Increase in control efficiency and proactive control monitoring'),
             ('90', 'Reduction in time taken to manage compliance and governance initiatives'),
             ('60', 'Enhancement in employee participation and engagement'), ('55', 'Less time spent on manual tasks')]
    body = '''<section class="demo dark">
  <div class="container demo-grid">
    <div class="demo-copy">
      <p class="eyebrow"><span class="dot"></span> Contact us</p>
      <h1>Let’s talk</h1>
      <p class="lead">Feel free to contact us. You can count on us to help you — it only takes a few clicks to get in touch.</p>
      <div class="demo-stats">%s</div>
      <p class="addr-card"><b>London</b>71-75 Shelton St, London WC2H 9JQ, United Kingdom</p>
    </div>
    %s
  </div>
</section>
<section class="clients">
  <div class="container center"><div class="section-head center"><h2>Trusted by top organisations in more than <span class="hl">30 countries</span></h2></div></div>
  <div class="marquee" aria-hidden="true"><div class="marquee-track" id="marquee1"></div></div>
  <div class="marquee reverse" aria-hidden="true"><div class="marquee-track" id="marquee2"></div></div>
</section>
<section class="tint">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Our solutions</p><h2>Find the solution that fits your business</h2></div>
    <div class="mini-sols">%s</div>
  </div>
</section>
''' % (''.join('<div><b data-count="%s" data-unit="%%">0</b><span>%s</span></div>' % p for p in perks), form,
       ''.join('<a class="reveal" href="solutions/%s.html"><abbr>%s</abbr>%s</a>' % (s, esc(a), esc(n)) for s, a, n, _ in SOLUTIONS))
    write('contact.html', 'Contact us — isorobot', 'Request a demo of isorobot or talk to an expert.', body)


# ---------------------------------------------------------------- home (shared header/footer only)
# ---------------------------------------------------------------- testimonials
# Every name, role and quote below is taken from isorobot.io/testimonials.
# Photos are in assets/testimonial/, videos in assets/videos/ (copied from the live site).
TM_VIDEOS = [
    ('Rita Afolabi', 'Managing Partner, Prosync Limited', 'photo-rita.png', 'testimonial-rita-afolabi.mp4',
     'Our partnership started way back in the year 20 and we have been working as a team to expand our client base. Excelledia has a bouquet of products and the team is extremely accessible. We explore opportunities together and close deals too. This partnership is way to go!'),
    ('Mike Kamau', 'Risk Specialist, Sentinel Africa Consulting', 'photo-mike.png', 'testimonial-mike-kamau.mp4',
     'One of the remarkable highlights of our partnership is that, we are able to deliver beyond expectations and meet our clients requirements through Excelledia. Excelledia has a team of innovators who curate customized solutions for any problem statement which turns out to be really fruitful.'),
]
TM_TEXT = [
    ('Ms. Jeanette Madigan', 'Head of Quality, Mai Dubai', 'head-maidubai.webp', True,
     'After reviewing alternative options, Mai Dubai selected isorobot to provide customized software for our Quality/Food Safety Management System. The isorobot has provided a user-friendly framework to demonstrate on-going compliance and continual improvement in line with ISO 9001:2015/ISO 22000:2018. We have found the system particularly useful for document control and paperless approvals across all departments. Live dash boards support fact-based management decisions and the PDCA of our processes to ensure customer satisfaction.'),
    ('Bader Al Mansoori', 'Head: Succession Planning & Talent Mobility, ADNOC (Abu Dhabi National Oil Company), Abu Dhabi-UAE', 'photo-bader.webp', True,
     'All in all isorobot is an amazing product with lots of benefit to any organisation. Designed through easily manageable steps and combines all iso standards in one simple process'),
    (u'Hans op ’t Landt MBA', 'CEO of MarkLandt-BCM, the Netherlands', 'photo-hans.webp', False,
     'As independent ERM and Business Analytics specialist, I was thrilled to discover the broad functionality and easy of use from isorobot. The very intuitive and AI powered software supports organisations in keeping a clear sight on their strategy, assets, strengths, areas of improvement and the level of compliancy. For me it is the next level in business compliance.'),
    ('Imran Zia', 'Chairman, ACCA MAC Qatar', 'photo-imran.webp', False,
     u'I would say, it’s an amazing programme. An all in one solution for all departments in an organisation. It can make a business run smooth, efficient and effective. There are a lot of things that I like about this software. It manages your resources with keeping the entire company in mind. BEST software for any business. AI-powered innovation & growth enabler programme that helps organisations to grow and transform by unlocking new possibilities.'),
    ('Marion Kiely', 'Health & Safety Consultant and Trainer, Upstream Ireland', 'photo-marion.webp', False,
     "In my line of work as a Health & Safety Consultant I often come across organisations who get frustrated when trying to find solutions linked with technical progress. Many of the systems they come across are hard to navigate and have many limitations. When I was introduced to isorobot I was really impressed with the functionality & ease of navigation it had, and its ability to adapt to individual client requirements. It clearly displayed at a glance where the organisation was doing well & also where it needed to focus to stay aligned with its overall objectives. The new ISO 45001 requires organisations to look for potential risks to the organisation (both internally & externally) and also for opportunities to exploit, isorobot nicely incorporates these elements, and in so doing is very much aligned with 'new view' thinking of safety. Complimented with genuine felt leadership & a culture that fosters growth and trust, organisations using isorobot will be leading the way when it comes to developing their resilient potential. I will be recommending isorobot to my clients as I know it will lead to huge efficiencies, will deliver a good return on investment, will lead to healthier & safer workplaces."),
    ('Bedour Al Qahtani', 'Strategy & Projects Management Office (SPMO) | Qatar Olympic Committee (QOC)', 'photo-bedour.webp', False,
     'isorobot helped our employees to become professional agents of change within their domains. excelledia supported our efforts to optimize the benefits of compliance so that we may become first class, effective organisation, leading progress to a sustainable global market place'),
    ('Charlie Boyle', 'CEO and MD, Customer Service Excellence International, Republic of Ireland', 'photo-charlie.webp', True,
     'Excelledia have created this exciting software and I got a great preview of it today. Named isorobot, it seeks to advance business compliance to another level as well as increasing business functions overall'),
    ('Manager Compliance Audit', 'Dubai-UAE', 'photo-audit.webp', False,
     'ISO getting married with Business As Usual (BAU), the toughest task made simple by isorobot, wonderful integration of the standard requirements to the business needs, loving the knowledge hub feature and infusion of AI, looking forward for more'),
    ('QHSE Director', 'Abu Dhabi-UAE', 'photo-qhse.webp', False,
     'I have really enjoyed working with you! Thank you for all of your help that you provided to us with the installation of the isorobot software'),
]


def build_testimonials():
    vids = ''
    for name, role, photo, video, quote in TM_VIDEOS:
        photo = 'assets/testimonial/' + photo
        vids += '''<article class="tv reveal">
        <button class="tv-thumb" data-video="mp4" data-src="%s" data-title="%s" aria-label="Play video testimonial: %s">
          <img class="tv-bg" src="%s" alt="" loading="lazy"><span class="tv-face"><img src="%s" alt="" loading="lazy"></span><span class="tv-tag">Video</span><span class="play-big"></span>
        </button>
        <div class="tv-body">
          <blockquote>%s</blockquote>
          <p class="tv-who"><img src="%s" alt="" loading="lazy" width="52" height="52"><span><b>%s</b>%s</span></p>
        </div>
      </article>''' % ('assets/videos/' + video, esc(name + ' - ' + role), esc(name), photo, photo, esc(quote), photo, esc(name), esc(role))
    cards = ''
    for k, (name, role, photo, local, quote) in enumerate(TM_TEXT):
        src = 'assets/testimonial/' + photo
        cards += '''<figure class="quote tq reveal%s">
        <blockquote>%s</blockquote>
        <figcaption><img src="%s" alt="" loading="lazy" width="50" height="50"><span><b>%s</b>%s</span></figcaption>
      </figure>''' % (' q-dark' if k in (1, 5) else '', esc(quote), src, esc(name), esc(role))
    faces = ''.join('<img src="%s" alt="" width="44" height="44" style="--k:%d">' % ('assets/testimonial/' + ph, k)
                    for k, (_, _, ph, l, _) in enumerate(TM_TEXT[:6]))
    body = '''<section class="tm-hero dark">
  <div class="container">
    <div class="tm-head">
      <p class="eyebrow"><span class="dot"></span> Testimonials</p>
      <h1>What our clients are <em>saying about us</em></h1>
      <p class="lead">Here is what some of the highly accomplished individuals and businesses with whom we have collaborated have to say about us.</p>
      <div class="tm-faces" aria-hidden="true">%s</div>
      <div class="hero-actions"><a class="btn btn-primary" href="#video-testimonials">Video Testimonials</a><a class="btn btn-ghost" href="#text-testimonials">Text Testimonials</a></div>
    </div>
    <div class="tv-grid" id="video-testimonials">%s</div>
  </div>
</section>
<section class="tm-text tint" id="text-testimonials">
  <div class="container">
    <div class="section-head center"><p class="eyebrow"><span class="dot"></span> Text Testimonials</p><h2>In their own words</h2></div>
    <div class="tq-wall">%s</div>
  </div>
</section>
''' % (faces, vids, cards)
    write('testimonials.html', 'Testimonials — isorobot', 'What clients and partners say about isorobot: video and written testimonials.', body, 'resources')


def patch_home():
    path = os.path.join(ROOT, 'index.html')
    with open(path, encoding='utf-8') as f:
        s = f.read()
    s = re.sub(r'<header class="site-header".*?</header>\n?', lambda m: header('', 'home'), s, flags=re.S)
    s = re.sub(r'<footer class="site-footer.*?</footer>\n?', lambda m: footer(''), s, flags=re.S)
    s = re.sub(r'(<div class="solution-grid" id="solutionGrid">).*?(</div>)', lambda m: m.group(1) + sol_cards('') + m.group(2), s, flags=re.S)
    s = re.sub(r'<!--DERM-->.*?<!--/DERM-->', lambda m: '<!--DERM-->' + derm('') + '<!--/DERM-->', s, flags=re.S)
    s = s.replace('https://isorobot.io/contact-us', 'contact.html')
    if 'data-root' not in s:
        s = s.replace('<html lang="en">', '<html lang="en" data-root="">')
    if 'css/pages.css' not in s:
        s = s.replace('<link rel="stylesheet" href="css/styles.css">', '<link rel="stylesheet" href="css/styles.css">\n<link rel="stylesheet" href="css/pages.css">')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    print('patched index.html')


if __name__ == '__main__':
    with ThreadPoolExecutor(6) as ex:
        sdocs = list(ex.map(lambda s: fetch(LIVE + s[3], 'solution-' + s[0] + '.html'), SOLUTIONS))
    data = {}
    for (slug, abbr, name, _), doc in zip(SOLUTIONS, sdocs):
        d = data[slug] = extract_solution(doc)
        print('%-7s intro=%d perks=%d features=%d modules=%d faq=%s' % (
            slug, len(d['intro']), len(d['perks']), len(d['features']), len(d['modules']), [len(i) for _, i in d['faq']]))
        build_solution(slug, abbr, name, d)
    build_solutions_index(data)
    build_about()
    build_webinars()
    build_testimonials()
    build_blog()
    build_contact()
    patch_home()

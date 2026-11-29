import json, re, os, sys, html as H
sys.path.insert(0, os.path.dirname(__file__))
import content as C

ROOT = sys.argv[1]
BASE = 'https://puppypalacedogwash.com'
TODAY = '2026-11-29'
tpl = open(os.path.join(ROOT, 'dog-grooming/index.html')).read()

BIZ_REF = {"@id": BASE + "/#business"}
ADDR = {"@type": "PostalAddress", "streetAddress": "1724 Woodlawn Dr, Suite 14", "addressLocality": "Baltimore", "addressRegion": "MD", "postalCode": "21207", "addressCountry": "US"}

FOOT_OLD = '      <a href="/dog-nail-trim/">Nail trims</a>\n'
FOOT_NEW = ('      <a href="/dog-nail-trim/">Nail trims</a>\n      <a href="/faq/">Dog wash FAQ</a>\n'
            '      <a href="/guides/">Dog care guides</a>\n      <a href="/areas-we-serve/">Areas we serve</a>\n')

def faq_html(faqs):
    return ''.join(f'<details><summary>{H.escape(q)}</summary><p>{H.escape(a)}</p></details>\n' for q, a in faqs)

def faq_ld(faqs):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}

def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(items)]}

def page(slug, title, desc, h1, lead, crumbs, photo, alt, body, graph, faqs=None, related=None):
    url = f'{BASE}/{slug}/'
    s = tpl
    s = re.sub(r'<title>.*?</title>', f'<title>{H.escape(title)}</title>', s)
    s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + H.escape(desc), s)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + H.escape(title), s)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + H.escape(desc), s)
    s = s.replace(f'{BASE}/dog-grooming/', url)
    s = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda m: m.group(1) + f'{BASE}/img/{photo}', s)
    s = re.sub(r'<script type="application/ld\+json">\n.*?\n</script>',
               lambda m: '<script type="application/ld+json">\n' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False) + '\n</script>', s, flags=re.S)
    trail = ' / '.join(f'<a href="{u}">{H.escape(n)}</a>' for n, u in crumbs[:-1]) + ' / ' + H.escape(crumbs[-1][0])
    s = re.sub(r'<p class="crumbs">.*?</p>', f'<p class="crumbs">{trail}</p>', s)
    s = re.sub(r'<h1>.*?</h1>', f'<h1>{H.escape(h1)}</h1>', s)
    s = re.sub(r'<p class="lead">.*?</p>', lambda m: f'<p class="lead">{H.escape(lead)}</p>', s, flags=re.S)
    s = s.replace('<a class="btn btn-carpet" href="tel:+14433483964">Call (443) 348-3964</a>\n      <a class="btn btn-line" href="/#visit">Hours &amp; location</a>',
                  f'<a class="btn btn-carpet" href="{C.BOOK}" target="_blank" rel="noopener">Book now</a>\n      <a class="btn btn-line" href="tel:+14433483964">Call (443) 348-3964</a>', 1)
    rel = related or [('Self-service dog wash', '/self-service-dog-wash/'), ('Dog grooming', '/dog-grooming/'), ('Walk-in nail trims', '/dog-nail-trim/'), ('Dog wash FAQ', '/faq/')]
    art = re.search(r'(<article class="prose">)(.*?)(</article>)', s, re.S)
    vax = re.search(r'<p class="vax-note">.*?</p>', s, re.S).group(0)
    inner = '\n      ' + vax + '\n'
    if photo:
        inner += f'      <figure class="page-photo"><img src="/img/{photo}" alt="{H.escape(alt)}" width="1200" height="675" loading="lazy"></figure>\n'
    inner += body
    if faqs:
        inner += '\n      <h2>Quick answers</h2>\n      <div class="faq" style="background:none"><div class="faq-list">\n' + faq_html(faqs) + '      </div></div>\n'
    inner += '      <p class="updated">Updated ' + 'November 2026' + ' by the Puppy Palace team, 1724 Woodlawn Dr, Baltimore.</p>\n'
    inner += '      <h2>More from Puppy Palace</h2>\n      <div class="related">' + ''.join(f'<a href="{u}">{H.escape(t)}</a>' for t, u in rel) + '</div>\n    '
    s = s[:art.start(2)] + inner + s[art.end(2):]
    if '/guides/">Dog care' not in s: s = s.replace(FOOT_OLD, FOOT_NEW, 1)
    os.makedirs(os.path.join(ROOT, slug), exist_ok=True)
    open(os.path.join(ROOT, slug, 'index.html'), 'w').write(s)
    return url

urls = []
article_meta = lambda t, d, u, img: {"@type": "Article", "headline": t, "description": d, "url": u, "image": f'{BASE}/img/{img}',
    "datePublished": TODAY, "dateModified": TODAY, "author": {"@type": "Organization", "name": "Puppy Palace Dog Wash", "url": BASE + '/'},
    "publisher": BIZ_REF, "about": BIZ_REF, "inLanguage": "en-US"}

# FAQ hub
faq_url = f'{BASE}/faq/'
urls.append(page('faq', 'Dog Wash & Grooming FAQ: Prices, Hours, What to Bring | Puppy Palace Woodlawn',
    'Answers to the most common questions about Puppy Palace Dog Wash in Woodlawn, Baltimore: self-service wash prices, grooming, nail trims, hours and vaccines.',
    'Dog wash and grooming questions, answered', 'Everything people ask us at the counter, in one place. Still curious? Call (443) 348-3964.',
    [('Home', '/'), ('FAQ', '/faq/')], None, '',
    '      <div class="faq" style="background:none"><div class="faq-list">\n' + faq_html(C.FAQ_ALL) + '      </div></div>\n',
    [crumbs_ld([('Home', '/'), ('FAQ', '/faq/')]), faq_ld(C.FAQ_ALL)]))

# Guides
for g in C.GUIDES:
    u = f'{BASE}/{g["slug"]}/'
    graph = [crumbs_ld([('Home', '/'), ('Guides', '/guides/'), (g['crumb'], '/' + g['slug'] + '/')]),
             article_meta(g['h1'], g['desc'], u, g['photo']), faq_ld(g['faqs'])]
    urls.append(page(g['slug'], g['title'], g['desc'], g['h1'], g['lead'],
        [('Home', '/'), ('Guides', '/guides/'), (g['crumb'], '/' + g['slug'] + '/')], g['photo'], g['alt'], g['body'], graph, g['faqs']))

# Guides index
cards = ''.join(f'      <h2><a href="/{g["slug"]}/">{H.escape(g["h1"])}</a></h2>\n      <p>{H.escape(g["lead"])}</p>\n' for g in C.GUIDES)
urls.append(page('guides', 'Dog Care Guides from a Baltimore Dog Wash | Puppy Palace', 'Practical dog bathing, grooming and paw care guides from the team at Puppy Palace Dog Wash in Woodlawn, Baltimore.',
    'Dog care guides', 'Straight answers from people who wash dogs all day.', [('Home', '/'), ('Guides', '/guides/')], None, '', cards,
    [crumbs_ld([('Home', '/'), ('Guides', '/guides/')]), {"@type": "CollectionPage", "name": "Dog care guides", "url": BASE + '/guides/', "about": BIZ_REF,
     "hasPart": [{"@type": "Article", "headline": g['h1'], "url": f'{BASE}/{g["slug"]}/'} for g in C.GUIDES]}]))

# Areas we serve
abody = '      <p>Puppy Palace is at 1724 Woodlawn Dr, Suite 14, in Woodlawn on Baltimore\'s west side, just inside the Beltway. Walk in for a $20 self-service wash, or book a full-service bath or groom.</p>\n'
for n, t in C.AREAS:
    abody += f'      <h2>Dog wash near {H.escape(n)}</h2>\n      <p>{H.escape(t)}</p>\n'
abody += '      <p>Getting here: search "Puppy Palace Dog Wash" in your maps app, or use the Get directions button on this page.</p>\n'
area_faqs = [('Is there a self-service dog wash near me in west Baltimore County?', 'Yes. Puppy Palace in Woodlawn serves Woodlawn, Windsor Mill, Gwynn Oak, Catonsville, Randallstown, Pikesville and West Baltimore.'),
             ('Do I need an appointment?', 'Not for the self-service wash or nail trims. Full-service baths and grooming are by appointment.')]
urls.append(page('areas-we-serve', 'Dog Wash Near Catonsville, Windsor Mill, Randallstown & Pikesville | Puppy Palace',
    'Self-service dog wash and grooming in Woodlawn, a short drive from Catonsville, Windsor Mill, Gwynn Oak, Randallstown, Pikesville and West Baltimore.',
    'A dog wash close to home in west Baltimore County', 'Woodlawn\'s first self-service dog wash, a short drive from your neighborhood.',
    [('Home', '/'), ('Areas we serve', '/areas-we-serve/')], 'ig/DHqzg8qOrA_.webp', 'A freshly groomed doodle', abody,
    [crumbs_ld([('Home', '/'), ('Areas we serve', '/areas-we-serve/')]), faq_ld(area_faqs)], area_faqs))

print('\n'.join(urls))

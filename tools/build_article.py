"""Збирає сторінку статті з чернетки Документація/statti/NN-*.md за шаблоном statti/veterynarnyi-pasport-tvaryny.

Використання: python3 tools/build_article.py ../Документація/statti/03-....md "За порадами PDSA" 2026-12-03
Робить statti/<slug>/index.html, картку першою в statti/index.html і рядок у sitemap.xml (якщо їх ще немає).
"""
import html, json, os, re, sys
from urllib.parse import urlparse

MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, 'statti/veterynarnyi-pasport-tvaryny/index.html')
PLAY = 'https://play.google.com/store/apps/details?id=com.chepeti.app'


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<!\*)\*(?!\*)(.+?)\*', r'<em>\1</em>', t)
    return re.sub(r'\[(.+?)\]\((https?://[^)]+)\)', r'<a href="\2" rel="noopener">\1</a>', t)


def blocks(lines):
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1
        elif l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                if not re.match(r'^\|[-| ]+\|$', lines[i]):
                    rows.append([c.strip() for c in lines[i].strip('|').split('|')])
                i += 1
            head = ''.join(f'<th>{inline(c)}</th>' for c in rows[0])
            body = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in rows[1:])
            out.append(f'<div class="tbl"><table>\n    <thead><tr>{head}</tr></thead>\n    <tbody>{body}</tbody>\n  </table></div>')
        elif re.match(r'^(- |\d+\. )', l):
            tag = 'ol' if l[0].isdigit() else 'ul'
            items = []
            while i < len(lines) and re.match(r'^(- |\d+\. )', lines[i]):
                items.append(re.sub(r'^(- |\d+\. )', '', lines[i]))
                i += 1
            out.append(f'<{tag}>\n' + '\n'.join(f'    <li>{inline(x)}</li>' for x in items) + f'\n  </{tag}>')
        elif l.startswith('## '):
            out.append(f'<h2>{inline(l[3:])}</h2>')
            i += 1
        else:
            out.append(f'<p>{inline(l)}</p>')
            i += 1
    return out


def main(md_path, subtitle, date):
    src = open(md_path, encoding='utf-8').read()
    src = src.split('\n## Для перевірки')[0]
    parts = re.split(r'^---$', src, flags=re.M)
    head, body, tail = parts[0], parts[1], parts[2]
    slug = re.search(r'^Адреса: `chepeti\.com/statti/([^/`]+)/`', head, re.M).group(1)
    title = re.search(r'^Title[^:]*: (.+)$', head, re.M).group(1).strip()
    desc = re.search(r'^Description[^:]*: (.+)$', head, re.M).group(1).strip()
    card_t, card_p = [x.strip() for x in re.search(r'^Картка: (.+)$', head, re.M).group(1).split('|')]
    url = f'https://chepeti.com/statti/{slug}/'
    y, m, d = (int(x) for x in date.split('-'))
    human = f'{d} {MONTHS[m - 1]} {y}'

    lines = body.strip().split('\n')
    h1 = lines[0][2:].strip()
    rest = lines[1:]
    # останній розділ «##» — блок про застосунок
    app_i = max(i for i, l in enumerate(rest) if l.startswith('## '))
    main_b = blocks(rest[:app_i])
    first_p = next(i for i, b in enumerate(main_b) if b.startswith('<p>'))
    main_b[first_p] = main_b[first_p].replace('<p>', '<p class="lead">', 1)
    app_lines = [re.sub(r'\[Chepeti\]\([^)]+\)', 'Chepeti', l) for l in rest[app_i + 1:]]
    app_html = '\n    '.join(blocks(app_lines))

    tail_l = [l for l in tail.strip().split('\n') if l.strip()]
    disc = next(l for l in tail_l if l.startswith('*') and not l.startswith('**'))
    srcs = []
    for l in tail_l:
        if l.startswith('- '):
            mm = re.match(r'- (.+?) (https?://\S+)$', l)
            text, link = mm.group(1), mm.group(2)
            host = urlparse(link).netloc.replace('www.', '')
            label = host + (' (PDF)' if link.lower().endswith('.pdf') else '')
            srcs.append((text, link, label))
    src_html = '\n'.join(f'    <li>{inline(t)} <a href="{u}" rel="noopener">{html.escape(lb)}</a></li>' for t, u, lb in srcs)

    main_html = f'''<main class="art">
  <p class="crumbs"><a href="/">Chepeti</a> / <a href="/statti/">Статті</a></p>
  <h1>{inline(h1)}</h1>
  <p class="meta">{human} · {html.escape(subtitle)}</p>

  {chr(10).join('  ' + b if k else b for k, b in enumerate(main_b))}

  <section class="app">
    <h2>{inline(rest[app_i][3:])}</h2>
    {app_html}
    <a class="btn btn-primary" href="{PLAY}" rel="noopener">Chepeti в Google Play</a>
  </section>

  <p class="disc">{inline(disc)}</p>

  <h2>Джерела</h2>
  <ul class="src">
{src_html}
  </ul>
</main>
'''
    t = open(TEMPLATE, encoding='utf-8').read()
    t = re.sub(r'<main class="art">.*?</main>\n', lambda _: main_html, t, flags=re.S)
    esc = lambda s: html.escape(s, quote=True)
    t = re.sub(r'<title>.*?</title>', lambda _: f'<title>{html.escape(title)}</title>', t)
    for prop in ('name="description"', 'property="og:description"'):
        t = re.sub(rf'<meta {prop} content=".*?">', lambda _: f'<meta {prop} content="{esc(desc)}">', t)
    t = re.sub(r'<meta property="og:title" content=".*?">', lambda _: f'<meta property="og:title" content="{esc(title)}">', t)
    t = t.replace('https://chepeti.com/statti/veterynarnyi-pasport-tvaryny/', url)
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": h1, "description": desc, "inLanguage": "uk",
          "datePublished": date, "dateModified": date, "mainEntityOfPage": url, "image": "https://chepeti.com/assets/og-uk.png",
          "author": {"@type": "Organization", "name": "Chepeti", "url": "https://chepeti.com/"},
          "publisher": {"@type": "Organization", "name": "Chepeti", "logo": {"@type": "ImageObject", "url": "https://chepeti.com/assets/favicon.png"}},
          "citation": [u for _, u, _ in srcs]}
    t = re.sub(r'<script type="application/ld\+json">.*?</script>',
               lambda _: '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>', t, flags=re.S)
    os.makedirs(os.path.join(ROOT, 'statti', slug), exist_ok=True)
    open(os.path.join(ROOT, 'statti', slug, 'index.html'), 'w', encoding='utf-8').write(t)

    idx_p = os.path.join(ROOT, 'statti/index.html')
    idx = open(idx_p, encoding='utf-8').read()
    if f'/statti/{slug}/' not in idx:
        card = f'''    <li><a class="acard" href="/statti/{slug}/">
      <span class="date">{human}</span>
      <h2>{html.escape(card_t)}</h2>
      <p>{html.escape(card_p)}</p>
      <span class="go">Читати</span>
    </a></li>
'''
        idx = idx.replace('  <ul class="cards">\n', '  <ul class="cards">\n' + card)
        open(idx_p, 'w', encoding='utf-8').write(idx)
    sm_p = os.path.join(ROOT, 'sitemap.xml')
    sm = open(sm_p, encoding='utf-8').read()
    if url not in sm:
        sm = sm.replace('</urlset>', f'  <url><loc>{url}</loc><lastmod>{date}</lastmod></url>\n</urlset>')
        open(sm_p, 'w', encoding='utf-8').write(sm)
    print(slug, 'em-dash:', t.count('—'))


if __name__ == '__main__':
    main(*sys.argv[1:4])

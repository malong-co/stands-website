#!/usr/bin/env python3
"""STANDS brand brochure (company profile) — generator.

Writes _brochure/brochure-<lang>.html (A4 landscape, one <section> per page) from the site content:
content/site.yml, content/projects/*.md, content/artists/*.md, img/illust/*.svg.
Laid out like a magazine issue: cover, contents, four chapters (Practice, Method, Works, People), masthead, back cover.
Rhythm on purpose: full-bleed chapter openers, half-page photos that swap sides, very large numerals,
large pull quotes against small captions.
Fields still empty on the site (or dummy numbers like 000-000000) show as lavender dashed placeholders.

The PDF is meant to be opened and edited in Illustrator: fonts are static, named TTFs (build/brochure_fonts.py),
images carry no CSS filters or shadows (those get rasterised), and text stays live text.

    python build/brochure_fonts.py      # once: static fonts into _brochure/fonts/
    python build/brochure.py            # Korean   (--lang en for English)
    node build/brochure_pdf.mjs         # renders every _brochure/*.html to PDF (--png for page previews)
    python build/brochure_pack.py       # zip: whole + per-page PDFs, fonts, README

Not part of the GitHub Pages deploy.
"""
import os, re, sys, html, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B   # reuses the logo, wordmark, content and language helpers (build.py only builds under __main__)

OUT = os.path.join(B.ROOT, '_brochure')
ISSUE = 'ISSUE 01'
E = lambda s: html.escape(str(s or ''), quote=True)
U = lambda ko, en: B.U(ko, en)


def is_tbd(s):
    s = str(s or '').strip()
    return not s or (s.startswith('[') and s.endswith(']')) or bool(re.fullmatch(r'[0\-\s]+', s))

def T(s, tag='span'):
    """Content text; empty, '[입력]' or dummy-number values turn into a placeholder."""
    if is_tbd(s):
        return f'<{tag} class="tbd">{E(U("[입력]", "[To be added]"))}</{tag}>'
    return f'<{tag}>{E(s)}</{tag}>'

def PARA(s, cls=''):
    out = []
    for block in re.split(r'\n\s*\n', str(s or '').strip()):
        block = re.sub(r'\*\*(.+?)\*\*', r'\1', block)
        lines = [E(l.strip()) for l in block.split('\n') if l.strip()]
        if lines:
            out.append(f'<p{f" class=\"{cls}\"" if cls else ""}>' + '<br>'.join(lines) + '</p>')
    return ''.join(out)

def SRC(path):
    return '../' + str(path or '').lstrip('/')

def IMG(src, cls='', cap='', num=None, pos=None):
    """Photo with an optional magazine caption below it (no overlay text, no filters: keeps the PDF clean)."""
    style = f' style="object-position:{pos}"' if pos else ''
    c = f'<figcaption>{f"<b>{num:02d}</b>" if num else ""}{E(cap)}</figcaption>' if (cap or num) else ''
    return f'<figure class="img {cls}"><div class="frame"><img src="{SRC(src)}" alt=""{style}></div>{c}</figure>'


# ---------------------------------------------------------------------------
# content
# ---------------------------------------------------------------------------
def entries(folder, keep_hidden=False):
    out = []
    for name in sorted(os.listdir(os.path.join(B.CONTENT, folder))):
        if name.endswith('.md'):
            d = B.read_md(os.path.join(B.CONTENT, folder, name))
            d['_file'] = f'content/{folder}/{name}'
            if keep_hidden or (not d.get('hidden') and not d.get('sample')):
                out.append(d)
    return sorted(out, key=lambda d: d.get('order', 99))

def work_line(p):
    """'233개의 수평정원, 2023 · 김병호 · 재료 · 크기' from the '작품 정보' / 'Work' line of the body."""
    m = re.search(r'\*\*(?:작품 정보|Work)\*\*\s*\n(.+)', B.BODY(p) or '')
    return [x.strip() for x in m.group(1).split(' · ')] if m else []

def work_title(p):
    w = work_line(p)
    return re.sub(r',\s*\d{4}$', '', w[0]) if w else B.L(p, 'title')

def work_artist(p, artists):
    a = str(p.get('artist') or '')
    if a.startswith('content/'):
        for d in artists:
            if d['_file'] == a:
                return B.L(d, 'name')
    w = work_line(p)
    return w[1] if len(w) > 1 else a

def body_paras(p):
    return re.split(r'\*\*(?:작품 정보|Work)\*\*', B.BODY(p) or '')[0].strip()

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.다])\s+', text.replace('\n', ' ')) if s.strip()]

def pick_quote(text):
    ss = sentences(text)
    return next((s for s in ss if 20 <= len(s) <= 80 and s[0] not in '\'"‘“'), ss[0] if ss else '')

def facts(p, artists):
    rows = [(U('작가', 'Artist'), work_artist(p, artists)), (U('장소', 'Location'), B.L(p, 'location')),
            (U('연도', 'Year'), p.get('year')), (U('크기', 'Size'), B.L(p, 'size')),
            (U('유형', 'Type'), B.L(p, 'place_type')), (U('범위', 'Scope'), B.L(p, 'scope'))]
    return ''.join(f'<div><dt>{E(k)}</dt><dd>{E(v)}</dd></div>' for k, v in rows if not is_tbd(v))


# ---------------------------------------------------------------------------
# pages: (css class, running-head label, inner html, contents entry or None)
# ---------------------------------------------------------------------------
CHAPTERS = [  # number, title, subtitle (ko, en), opener photo, focus
    ('01', 'Practice', ('하는 일', 'What we do'), 'img/projects/nabillera/detail-01.jpg', '50% 50%'),
    ('02', 'Method', ('일하는 방식', 'How we work'), 'img/projects/lagoon-interrace/dohoon-2.jpg', '50% 45%'),
    ('03', 'Works', ('프로젝트', 'Projects'), 'img/projects/our-portrait/detail-01.jpg', '50% 45%'),
    ('04', 'People', ('작가와 파트너', 'Artists & partner'), 'img/artists/kim-byoungho/silent-propagations-236-2022.jpg', '50% 50%'),
]

# Which service fits which client and situation (brochure 7–9 and the comparison page).
# Questions are draft copy (2026-12). Deliverables for dealing and projects are still to be given by STANDS.
SERVICE_FIT = {
    'dealing': {
        'q': ('공간과 컬렉션에 맞는 작품을 찾고 계신가요?', 'Looking for works that suit your space and collection?'),
        'case': ('법인 컬렉션을 관리하거나, 호텔·오피스에 놓을 기존 작품을 찾아 컬렉션을 구성할 때',
                 'When you manage a corporate collection, or need existing works for a hotel or office and want to build a collection'),
        'existing': True,
        'client': ('법인 · 호텔 · 오피스', 'Companies · hotels · offices'),
        'review': ('해당 없음', 'Not required'), 'review_req': False,
        'out_ko': [], 'out_en': [],
    },
    'projects': {
        'q': ('브랜드와 공간을 위한 새 작품이 필요하신가요?', 'Need a new work for your brand or space?'),
        'case': ('브랜드나 공간을 위해 새 작품을 의뢰하거나 전시를 기획할 때',
                 'When you want to commission a new work or plan an exhibition for a brand or a space'),
        'existing': False,
        'client': ('브랜드 · 기업 · 공간 운영사', 'Brands · companies · space operators'),
        'review': ('해당 없음', 'Not required'), 'review_req': False,
        'out_ko': [], 'out_en': [],
    },
    'architectural': {
        'q': ('설치 의무가 있는 건축물의 미술작품을 준비하고 계신가요?', 'Preparing the required artwork for a new building?'),
        'case': ('설치 의무 대상 건축물로, 심의 절차를 포함해 작품을 진행해야 할 때',
                 'When the building is required to install artwork and the project has to go through public review'),
        'existing': False,
        'client': ('시행사 · 건축주', 'Developers · building owners'),
        'review': ('필수 · STANDS가 심의 대행', 'Required · STANDS handles the review'), 'review_req': True,
        # from the four delivery phases on the case-study pages (site.yml case_phases)
        'out_ko': ['작품 제안서', '배치도 · 투시도', '예산계획서', '심의도서', '제작 사양서', '설치계획서', '관리 매뉴얼'],
        'out_en': ['Artwork proposal', 'Site plan · perspectives', 'Budget plan', 'Review documents', 'Fabrication specifications', 'Installation plan', 'Care manual'],
    },
}

PF_POS = {'content/artists/artist-03.md': '22% 50%'}   # keep the subject in the tall profile crop


def opener(ch):
    n, title, sub, img, pos = ch
    return ('opener dark', title, f'''
      <img class="bleed" src="{SRC(img)}" alt="" style="object-position:{pos}">
      <div class="op-text">
        <span class="op-num display">{n}</span>
        <div><h2 class="display op-title">{E(title)}</h2><p class="op-sub">{E(U(*sub))}</p></div>
      </div>''', ('chapter', ch))


def pages():
    S = B.SITE
    home, about, contact, company = S.get('home', {}), S.get('about', {}), S.get('contact', {}), S.get('company', {})
    services = home.get('services', []) or []
    wwd = about.get('what_we_do', []) or []
    paras = B.L(about, 'paragraphs') or []
    projects = entries('projects')
    artists = [a for a in entries('artists')
               if not is_tbd(a.get('summary')) and '자리입니다' not in str(a.get('summary'))]
    all_artists = entries('artists', keep_hidden=True)
    afile = {a['_file']: a for a in artists}
    byfile = {p['_file']: p for p in projects}
    featured = [byfile[f] for f in home.get('featured_projects', []) if f in byfile] or projects[:2]

    def art_cap(path):
        """Caption for an artist's hero image: 'title, year — artist'."""
        a = afile.get(path)
        return (f"{B.L(a, 'hero_caption')} — {B.L(a, 'name')}", a.get('hero_image')) if a else ('', None)

    P = []

    # cover --------------------------------------------------------------------
    P.append(('cover', '', f'''
      <div class="cover-logo">{B.logo_svg('box')}</div>
      <div class="cover-top mono"><span>{U("회사 소개서", "Company Profile")}</span><span>{ISSUE} · 2026</span></div>
      <div class="cover-bottom">
        <p class="cover-line">{E(B.L(home, 'headline'))}</p>
        <p class="mono">Art Dealing · Art Projects · Architectural Art</p>
      </div>''', None))

    P.append(('contents', U('차례', 'Contents'), None, None))

    # intro --------------------------------------------------------------------
    P.append(('dark', U('질문', 'The question'), f'''
      <div class="grid g-question">
        <div class="year display">1917</div>
        <div class="story">{PARA(B.L(home, 'story_1'))}</div>
        {IMG(about.get('intro_image'), 'q-img')}
      </div>''', None))

    P.append(('', U('STANDS의 뜻', 'The name'), f'''
      <div class="meaning-mark">{B.wordmark_svg()}</div>
      <div class="cols-2 story">{PARA(B.L(home, 'story_2'))}</div>''', None))

    # 01 Practice --------------------------------------------------------------
    P.append(opener(CHAPTERS[0]))

    # photos that show each line of work (real works and projects, captioned)
    lg = byfile.get('content/projects/lagoon-interrace.md') or {}
    cap1, img1 = art_cap('content/artists/artist-01.md')   # gallery installation → dealing
    cap4, img4 = art_cap('content/artists/artist-04.md')   # atrium installation → art projects
    lg_r = {os.path.basename(r.get('image') or ''): r for r in (lg.get('results') or [])}
    pick = lg_r.get('byoungjin-2.jpg') or next(iter(lg_r.values()), {})
    sv_imgs = [(img1, cap1), (img4, cap4), (pick.get('image'), B.LI(pick, 'caption'))]

    cells = ''
    card_imgs = [sv_imgs[0][0], sv_imgs[1][0], (lg_r.get('taein-2.jpg') or {}).get('image') or lg.get('cover'), home.get('statement_image')]
    for i, it in enumerate(wwd[:4]):
        lis = ''.join(f'<li>{E(x)}</li>' for x in (B.LI(it, 'items') or []))
        im = IMG(card_imgs[i]) if i < len(card_imgs) and card_imgs[i] else ''
        cells += f'''<div class="wwd">{im}<span class="mono num">{E(str(it.get('label', '')).strip())}</span><h3>{E(B.LI(it, 'title'))}</h3><ul>{lis}</ul></div>'''
    P.append(('', 'Practice', f'''
      <h2 class="display h2">What we do</h2>
      <div class="wwd-row">{cells}</div>
      <p class="closing">{E(B.L(about, 'closing'))}</p>''', ('entry', 'What we do')))

    # which service fits which situation: comparison table, then one page per service with a tag block
    fits = SERVICE_FIT
    def tbd_or(v):
        return f'<span class="tbd">{E(U("[산출물 입력]", "[Deliverables TBC]"))}</span>' if not v else ''.join(f'<li>{E(x)}</li>' for x in v)
    def mark(on):
        return '●' if on else '○'
    heads = ''
    for i, sv in enumerate(services[:3]):
        ill = f'img/illust/service-0{i+1}.svg'
        art = f'<img src="{SRC(ill)}" alt="">' if os.path.exists(os.path.join(B.ROOT, ill)) else ''
        heads += (f'<th><span class="cmp-ill">{art}</span><span class="mono num">{E(str(sv.get("label", "")).strip())}</span>'
                  f'<span class="cmp-t">{E(B.LI(sv, "title").split("·")[0].strip())}</span></th>')
    def row(label, cells, cls=''):
        return f'<tr class="{cls}"><th scope="row" class="mono">{E(label)}</th>' + ''.join(f'<td>{c}</td>' for c in cells) + '</tr>'
    fl = [fits[k] for k in ('dealing', 'projects', 'architectural')]
    table = ''.join([
        row(U('이럴 때', 'When'), [f'<b>{E(U(*f["q"]))}</b><span class="cmp-s">{E(U(*f["case"]))}</span>' for f in fl], 'q'),
        row(U('작품', 'Work'), [f'<span class="dots">{mark(f["existing"])} {E(U("기존 작품", "Existing work"))}<br>{mark(not f["existing"])} {E(U("신규 제작", "New commission"))}</span>' for f in fl]),
        row(U('주로 맡기는 곳', 'Typical client'), [E(U(*f['client'])) for f in fl]),
        row(U('법적 심의', 'Public review'), [f'<b>{E(U(*f["review"]))}</b>' if f['review_req'] else E(U(*f['review'])) for f in fl]),
        row(U('수행 범위', 'Scope'), [' · '.join(E(x) for x in (B.LI(wwd[k], 'items') if k < len(wwd) else []) or []) for k in range(3)]),
    ])
    P.append(('', 'Practice', f'''
      <div class="head-row"><h2 class="display h2">Which service</h2><p class="mono tr-lead">{U("세 가지 서비스, 이렇게 다릅니다", "Three services, and how they differ")}</p></div>
      <table class="compare"><thead><tr><th></th>{heads}</tr></thead><tbody>{table}</tbody></table>''', ('entry', 'Which service')))

    for i, sv in enumerate(services[:3]):
        f = fl[i]
        items = B.LI(wwd[i], 'items') if i < len(wwd) else []
        chips = ''.join(f'<li>{E(x)}</li>' for x in items or [])
        label = str(sv.get('label', '')).strip()
        src, cap = sv_imgs[i]
        out = f['out_ko'] if not B.EN() else f['out_en']
        ill = f'img/illust/service-0{i+1}.svg'
        art = f'<img class="sv-ill" src="{SRC(ill)}" alt="">' if os.path.exists(os.path.join(B.ROOT, ill)) else ''
        P.append(('', 'Practice', f'''
          <div class="grid g-service{' flip' if i == 1 else ''}">
            <div class="sv-text">
              <span class="mono num">{E(label)}</span>
              <h2 class="h-ko">{E(B.LI(sv, 'title'))}</h2>
              <p class="lead">{E(B.LI(sv, 'text'))}</p>
              <h3 class="fit-q">{E(U(*f['q']))}</h3>
              <dl class="fit">
                <div class="fit-case"><dt>{U("이런 경우", "When")}</dt><dd>{E(U(*f['case']))}</dd></div>
                <div><dt>{U("작품", "Work")}</dt><dd class="dots">{mark(f['existing'])} {U("기존 작품", "Existing work")} &nbsp; {mark(not f['existing'])} {U("신규 제작", "New commission")}</dd></div>
                <div><dt>{U("고객", "Client")}</dt><dd>{E(U(*f['client']))}</dd></div>
                <div><dt>{U("심의", "Review")}</dt><dd>{f'<b>{E(U(*f["review"]))}</b>' if f['review_req'] else E(U(*f['review']))}</dd></div>
                <div><dt>{U("수행 범위", "Scope")}</dt><dd><ul class="chips">{chips}</ul></dd></div>
                <div><dt>{U("산출물", "Deliverables")}</dt><dd><ul class="chips out">{tbd_or(out)}</ul></dd></div>
              </dl>
              {art}
            </div>
            {IMG(src, 'sv-img', cap, i + 1)}
          </div>''', ('entry', B.LI(sv, 'title').split('·')[0].strip())))

    # 02 Method ----------------------------------------------------------------
    P.append(opener(CHAPTERS[1]))

    PROCESS = [('01', '공간 분석', 'Site study'), ('02', '작품 제안', 'Proposal'), ('03', '심의', 'Review'),
               ('04', '제작', 'Fabrication'), ('05', '운송 · 설치', 'Transport · installation'), ('06', '완성', 'In place')]
    st = ''.join(f'''<li><span class="step-num display">{n}</span><h4>{E(U(ko, en))}</h4><img src="{SRC(f"img/illust/process-{n}.svg")}" alt=""></li>'''
                 for n, ko, en in PROCESS if os.path.exists(os.path.join(B.ROOT, f'img/illust/process-{n}.svg')))
    P.append(('', 'Method', f'''
      <div class="grid g-method">
        <div class="m-left">
          <h2 class="display h2">How we work</h2>
          <p class="standfirst">{E(paras[1] if len(paras) > 1 else '')}</p>
          <blockquote class="pull">{E(B.L(about, 'closing'))}</blockquote>
        </div>
        <ol class="steps-v">{st}</ol>
      </div>''', ('entry', 'How we work')))

    P.append(('', 'Method', f'''
      <div class="grid g-about">
        <div class="ab-text">
          <span class="mono num">About</span>
          <h2 class="display ab-h">Art is complete<br>where it stands.</h2>
          <blockquote class="pull big">{E(sentences(paras[0])[0] if paras else '')}</blockquote>
          <div class="cols-2 ab-copy">{''.join(PARA(x) for x in paras[:1] + paras[2:])}</div>
        </div>
        {IMG('img/projects/horizontal-gardens/detail-01.jpg', 'ab-img')}
      </div>''', ('entry', 'About')))

    # 03 Works -----------------------------------------------------------------
    P.append(opener(CHAPTERS[2]))

    def F(p, key):
        """A key of the project's `facts` (English falls back to Korean)."""
        f = p.get('facts') or {}
        if B.EN():
            v = ((p.get('en') or {}).get('facts') or {}).get(key)
            if v:
                return v
        return f.get(key) or ''

    def names(p):
        """Linked artists first, then `artist_names` (as on the site)."""
        out = []
        linked = p.get('artists') or ([p['artist']] if str(p.get('artist') or '').startswith('content/') else [])
        for a in linked:
            d = next((x for x in all_artists if x['_file'] == a), None)
            if d:
                out.append(B.L(d, 'name'))
        out += [str(n) for n in (B.L(p, 'artist_names') or []) if n]
        if not out and p.get('artist') and not str(p['artist']).startswith('content/'):
            out.append(str(p['artist']))
        return out

    def short_names(p):
        n = names(p)
        if len(n) < 4:
            return ', '.join(n)
        return U(f'{n[0]} 외 {len(n) - 1}인', f'{n[0]} and {len(n) - 1} others')

    def stats(p):
        cells = ''
        for x in (p.get('stats') or [])[:4]:
            cells += (f'<div class="stat"><span class="display s-v">{E(x.get("value"))}<small>{E(B.LI(x, "unit"))}</small></span>'
                      f'<span class="s-l">{E(B.LI(x, "label"))}</span></div>')
        return f'<div class="stats">{cells}</div>' if cells else ''

    def case_meta(p):
        rows = [(U('건축물', 'Building'), F(p, 'building')), (U('위치', 'Location'), F(p, 'location')),
                (U('규모', 'Scale'), F(p, 'scale')), (U('연도', 'Year'), str(p.get('year') or '')),
                (U('수행 범위', 'Scope'), B.L(p, 'scope'))]
        return ''.join(f'<div><dt>{E(k)}</dt><dd>{E(v)}</dd></div>' for k, v in rows if not is_tbd(v))

    def results(p):
        return [r for r in (p.get('results') or []) if r.get('image')]

    def case_single(p, n):
        """Single-work case: half-page photo + figures, curatorial notes beside day / night, photo sequence."""
        title = B.L(p, 'title')
        work = f"{', '.join(names(p))} 《{B.L(p, 'work')}》"
        out = [('bleed-left', 'Works', f'''
          {IMG(p.get('cover_tall') or p.get('cover'), 'ft-img')}
          <div class="ft-text">
            <span class="mono num">CASE STUDY {n:02d} · {E(B.L(p, 'place_type'))}</span>
            <h2 class="feature-title">{E(title)}</h2>
            <p class="ft-work">{E(work)}</p>
            <p class="standfirst">{E(B.L(p, 'tagline'))}</p>
            {stats(p)}
            <dl class="meta">{case_meta(p)}</dl>
          </div>''', ('entry', title))]
        dn = p.get('day_night') or {}
        dec = ''.join(f'<li><span class="mono num">{k:02d}</span><h4>{E(B.LI(x, "kind"))}</h4><p>{E(B.LI(x, "decision"))}</p></li>'
                      for k, x in enumerate(p.get('decisions') or [], 1))
        pair = ''
        if dn.get('day') and dn.get('night'):
            pair = (f'<div class="dn">{IMG(dn["day"], "", U("주간", "Day"))}{IMG(dn["night"], "", U("야간", "Night"))}'
                    f'<p class="dn-cap">{E(B.LI(dn, "caption"))}</p></div>')
        out.append(('', 'Works', f'''
          <div class="grid g-case2">
            <div class="c2-main">
              <blockquote class="pull big">{E(B.L(p, 'result_title'))}</blockquote>
              <p class="lead c2-intro">{E(B.L(p, 'summary'))}</p>
              <ol class="decisions">{dec}</ol>
            </div>
            {pair}
          </div>''', None))
        used = {p.get('cover_tall'), p.get('cover'), dn.get('day'), dn.get('night')}
        rest = [r for r in results(p) if r['image'] not in used][:3]
        if rest:
            figs = ''.join(IMG(r['image'], f's{k+1}', B.LI(r, 'caption'), k + 1) for k, r in enumerate(rest))
            out.append(('', 'Works', f'<div class="grid g-seq n{len(rest)}">{figs}</div>', None))
        return out

    def case_many(p, n):
        """Many-artist case: half-page photo on the right + figures, one photo per artist, the works table."""
        title = B.L(p, 'title')
        who = names(p)
        out = [('bleed-right', 'Works', f'''
          <div class="fr-text">
            <span class="mono num">CASE STUDY {n:02d} · {E(B.L(p, 'place_type'))}</span>
            <h2 class="feature-title">{E(title)}</h2>
            <p class="ft-work">{E(U(f"작가 {len(who)}인 · {B.L(p, 'work')}", f"{len(who)} artists · {B.L(p, 'work')}"))}</p>
            <p class="standfirst">{E(B.L(p, 'tagline'))}</p>
            {stats(p)}
            <dl class="meta">{case_meta(p)}</dl>
          </div>
          {IMG(p.get('cover'), 'fr-img')}''', ('entry', title))]
        firsts, seen = [], set()
        for r in results(p):
            g = r.get('group')
            if g and g not in seen and ('설치 사진' in str(r.get('caption')) or 'nstall' in str(r.get('caption_en'))):
                seen.add(g)
                firsts.append(r)
        cells = ''.join(IMG(r['image'], 'aw', B.LI(r, 'caption').split(' · ')[0]) for r in firsts)
        out.append(('', 'Works', f'''
          <div class="artist-wall">
            <div class="aw-text"><span class="mono num">{U("작가별 설치 작품", "One work per artist")}</span>
              <h3 class="aw-h">{E(B.L(p, 'result_title'))}</h3><p>{E(B.L(p, 'result_intro'))}</p></div>
            {cells}
          </div>''', None))
        specs = p.get('specs') or []
        if specs:
            rows = ''
            for x in specs:
                size = U('확인 중', 'TBC') if x.get('size_pending') else B.LI(x, 'size')
                rows += (f'<tr><td class="w">{E(B.LI(x, "work"))}</td><td class="mono">{E(size)}</td>'
                         f'<td>{E(B.LI(x, "material"))}</td><td>{E(B.LI(x, "role"))}</td></tr>')
            note = B.L(p, 'specs_note')
            note_html = f'<p class="specs-note">{E(note)}</p>' if note else ''
            out.append(('', 'Works', f'''
              <div class="head-row"><h2 class="display h2">Selected works</h2><p class="mono tr-lead">{E(title)}</p></div>
              <table class="specs"><thead><tr><th>{U("작품", "Work")}</th><th>{U("규격 (mm)", "Size (mm)")}</th><th>{U("재료", "Materials")}</th><th>{U("공간적 역할", "Spatial role")}</th></tr></thead>
              <tbody>{rows}</tbody></table>{note_html}''', None))
        return out

    cases = [p for p in featured if p.get('case_study')] or [p for p in projects if p.get('case_study')]
    for k, p in enumerate(cases, 1):
        P += (case_many(p, k) if len(names(p)) > 1 else case_single(p, k))

    # track record: every project on the site, newest first
    track = sorted(projects, key=lambda p: (str(p.get('year') or '0'), -float(p.get('order', 99))), reverse=True)
    years = sorted({str(p.get('year')) for p in track if p.get('year')})
    span = f'{years[0]}–{years[-1]}' if years else ''
    lead = U(f'{span} · 설치 실적 {len(track)}건', f'{span} · {len(track)} installations')
    shown = [p for p in track if not p.get('case_study') and p.get('cover')][:12]
    grid = ''
    for p in shown:
        place = ' · '.join(x for x in (B.L(p, 'location'), str(p.get('year') or '')) if x)
        grid += (f'<article class="tr-card">{IMG(p.get("cover"))}<h4>{E(F(p, "building") or B.L(p, "title"))}</h4>'
                 f'<p class="mono">{E(place)}</p><p class="tr-work">{E(B.L(p, "work"))} — {E(short_names(p))}</p></article>')
    P.append(('', 'Works', f'''
      <div class="head-row"><h2 class="display h2">Track record</h2><p class="mono tr-lead">{E(lead)}</p></div>
      <div class="tr-grid">{grid}</div>''', ('entry', 'Track record')))
    def index_table(chunk):
        rows = ''
        for p in chunk:
            rows += (f'<tr><td class="mono">{E(str(p.get("year") or "—"))}</td>'
                     f'<td><b>{E(F(p, "building") or B.L(p, "title"))}</b><small>{E(B.L(p, "location"))}</small></td>'
                     f'<td>{E(B.L(p, "work"))}<small>{E(short_names(p))}</small></td><td class="u">{E(B.L(p, "place_type"))}</td></tr>')
        return (f'<table class="index"><thead><tr><th>{U("연도", "Year")}</th><th>{U("건축물 · 지역", "Building · area")}</th>'
                f'<th>{U("작품 · 작가", "Work · artist")}</th><th>{U("용도", "Use")}</th></tr></thead><tbody>{rows}</tbody></table>')
    half = (len(track) + 1) // 2
    P.append(('', 'Works', f'''
      <div class="head-row"><h2 class="display h2">Project index</h2><p class="mono tr-lead">{E(lead)}</p></div>
      <div class="index-cols">{index_table(track[:half])}{index_table(track[half:])}</div>''', ('entry', 'Project index')))

    # 04 People ----------------------------------------------------------------
    P.append(opener(CHAPTERS[3]))

    def profile(a, n):
        q = B.L(a, 'quote')
        quote = f'<blockquote class="pull sm">{E(q)}</blockquote>' if not is_tbd(q) and '자리입니다' not in q else ''
        meta = ' · '.join(x for x in (B.L(a, 'medium'), B.L(a, 'based')) if not is_tbd(x))
        return f'''<article class="profile">
          {IMG(a.get('photo') or a.get('hero_image'), 'pf-img', pos=PF_POS.get(a['_file']))}
          <div class="pf-text"><span class="mono num">ARTIST {n:02d}</span>
            <h3>{E(B.L(a, 'name'))}</h3><p class="mono pf-meta">{E(meta)}</p>
            {quote}<p class="pf-sum">{E(B.L(a, 'summary'))}</p></div>
        </article>'''

    pt = wwd[3] if len(wwd) > 3 else {}
    pitems = ''.join(f'<li>{E(x)}</li>' for x in (B.LI(pt, 'items') or []))
    alist = ''.join(f'<li><span class="a-n display">{k:02d}</span><span class="a-name">{E(B.L(a, "name"))}</span><span class="mono">{E(B.L(a, "medium"))}</span></li>'
                    for k, a in enumerate(artists, 1))
    partner = f'''<div class="partner-box">
          <span class="mono num">PARTNER</span>
          <h2 class="partner-name">{E(B.LI(pt, 'title'))}</h2>
          <ul class="chips">{pitems}</ul>
          <span class="mono num pb-k">ARTISTS</span><ol class="a-index">{alist}</ol>
        </div>'''
    for i in range(0, len(artists), 2):
        pair = artists[i:i + 2]
        inner = ''.join(profile(a, i + k + 1) for k, a in enumerate(pair))
        label = ' · '.join(B.L(a, 'name') for a in pair)
        if len(pair) == 1:      # odd count: the last artist shares the page with the partner and the artist index
            inner += partner
            label += ' · Partner'
        P.append(('', 'People', f'<div class="profiles">{inner}</div>', ('entry', label)))
    if len(artists) % 2 == 0:
        P.append(('', 'People', f'<div class="grid g-partner">{partner}</div>', ('entry', 'Partner')))

    # masthead -----------------------------------------------------------------
    rows = [(U('상호', 'Company'), B.L(company, 'name')), (U('대표', 'CEO'), B.L(company, 'ceo')),
            (U('사업자등록번호', 'Business reg. no.'), company.get('business_no')), (U('미술품 유통업 신고번호', 'Art dealer reg. no.'), company.get('art_service_no')),
            (U('주소', 'Address'), B.L(contact, 'address')), (U('대표 전화', 'Tel'), contact.get('tel'))]
    issue = [(U('발행', 'Published'), f'{ISSUE} · {datetime.date.today():%Y.%m}'), (U('발행처', 'Publisher'), 'STANDS'),
             (U('이메일', 'Email'), contact.get('email')), ('Instagram', contact.get('instagram')),
             ('Web', B.BASE_URL.replace('https://', '').rstrip('/') + ('/en/' if B.EN() else ''))]
    col = lambda rs: ''.join(f'<div><dt>{E(k)}</dt><dd>{T(v)}</dd></div>' for k, v in rs)
    P.append(('masthead-page', U('판권', 'Masthead'), f'''
      <div class="masthead">
        <div class="mh-logo">{B.wordmark_svg()}</div>
        <dl class="mh-col">{col(issue)}</dl>
        <dl class="mh-col">{col(rows)}</dl>
        <p class="mh-fine">{E(U("이 소개서에 실린 작품 이미지와 글의 저작권은 각 작가와 STANDS에 있습니다. 사전 허락 없이 복제하거나 배포할 수 없습니다.", "All images of works and all texts are copyright of the artists and STANDS. Do not reproduce without permission."))}</p>
      </div>''', None))

    # back cover ---------------------------------------------------------------
    P.append(('dark back', '', f'''
      <img class="bleed back-bg" src="{SRC('img/courtyard-poster.jpg')}" alt="">
      <div class="back-shade"></div>
      <div class="back-inner">
        <h2 class="headline">{E(B.L(home, 'cta_title'))}</h2>
        <dl class="contact">
          <div><dt class="mono">Email</dt><dd>{T(contact.get('email'))}</dd></div>
          <div><dt class="mono">Tel</dt><dd>{T(contact.get('tel'))}</dd></div>
          <div><dt class="mono">Instagram</dt><dd>{T(contact.get('instagram'))}</dd></div>
          <div><dt class="mono">Web</dt><dd>{E(B.BASE_URL.replace('https://', '').rstrip('/'))}</dd></div>
        </dl>
      </div>
      <div class="back-logo">{B.wordmark_svg()}</div>''', None))
    return P


def toc(P):
    """Contents page (one row per chapter, as in v0.2), built after numbering so page numbers stay right."""
    rows = ''
    for i, (cls, label, _, t) in enumerate(P, 1):
        if t and t[0] == 'chapter':
            n, title, sub, img, pos = t[1]
            rows += f'''<li><span class="t-num display">{n}</span>
              <div class="t-title"><h3 class="display">{E(title)}</h3><p>{E(U(*sub))}</p></div>
              <img src="{SRC(img)}" alt="" style="object-position:{pos}"><span class="t-page mono">{i:02d}</span></li>'''
    entries_ = [(t[1], i) for i, (_, _, _, t) in enumerate(P, 1) if t and t[0] == 'entry']
    small = ''.join(f'<li><span>{E(n)}</span><span class="mono">{pg:02d}</span></li>' for n, pg in entries_)
    return f'''
      <div class="grid g-toc">
        <div class="toc-left"><h2 class="display h2">Contents</h2><p class="mono toc-issue">{ISSUE} · 2026</p>
          <ol class="toc-small">{small}</ol></div>
        <ol class="toc">{rows}</ol>
      </div>'''


# ---------------------------------------------------------------------------
FONTS = [('Pretendard', 400, 'normal', 'Pretendard-Regular'), ('Pretendard', 500, 'normal', 'Pretendard-Medium'),
         ('Pretendard', 600, 'normal', 'Pretendard-SemiBold'), ('Pretendard', 700, 'normal', 'Pretendard-Bold'),
         ('Archivo Condensed', 800, 'normal', 'ArchivoCondensed-ExtraBold'), ('Archivo Condensed', 900, 'normal', 'ArchivoCondensed-Black'),
         ('Newsreader', 400, 'italic', 'Newsreader-Italic'),
         ('Noto Sans KR', 400, 'normal', 'NotoSansKR-Regular'), ('Noto Sans KR', 600, 'normal', 'NotoSansKR-SemiBold'),
         ('IBM Plex Mono', 400, 'normal', 'IBMPlexMono-Regular'), ('IBM Plex Mono', 500, 'normal', 'IBMPlexMono-Medium')]
FONT_CSS = ''.join(f"@font-face{{font-family:'{f}';font-weight:{w};font-style:{s};src:url('fonts/{ps}.ttf') format('truetype')}}\n"
                   for f, w, s, ps in FONTS if os.path.exists(os.path.join(OUT, 'fonts', ps + '.ttf')))

CSS = r'''
@page{size:297mm 210mm;margin:0}
:root{--black:#000;--paper:#F0F0EE;--paper-2:#E5E5E2;--line:#D3D2CE;--muted:#6C6A71;--accent:#7D7889;--sky:#8FCAD8;
  --display:"Archivo Condensed",sans-serif;--accent-font:"Newsreader",serif;--body:"Pretendard","Noto Sans KR",sans-serif;
  --mono:"IBM Plex Mono","Pretendard","Noto Sans KR",monospace;--m:15mm;--gap:8mm}
*{box-sizing:border-box;font-synthesis:none}
html,body{margin:0;background:#9a989e}
body{font-family:var(--body);color:var(--black);font-size:9.5pt;line-height:1.6;-webkit-print-color-adjust:exact;print-color-adjust:exact}
p{margin:0 0 .8em}
h1,h2,h3,h4{margin:0;font-weight:700}
ul,ol{margin:0;padding:0;list-style:none}
blockquote{margin:0}
.page{width:297mm;height:210mm;position:relative;overflow:hidden;background:var(--paper);padding:calc(var(--m) + 7mm) var(--m) calc(var(--m) + 6mm);margin:0 auto 10mm;break-after:page}
@media print{html,body{background:none}.page{margin:0}}
.page.dark{background:var(--black);color:var(--paper)}
/* running heads and folios */
.chrome{position:absolute;left:var(--m);right:var(--m);display:flex;justify-content:space-between;font-family:var(--mono);font-size:6.5pt;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);z-index:3}
.chrome.top{top:9mm}.chrome.bottom{bottom:8mm}
.chrome .folio{font-family:var(--display);font-weight:900;font-size:9pt;letter-spacing:0;color:var(--black)}
.dark .chrome{color:#a9a6b0}
.dark .chrome .folio{color:var(--paper)}
.bleed-left .chrome span:first-child,.bleed-right .chrome span:last-child{visibility:hidden}
/* type */
.mono{font-family:var(--mono);font-size:7pt;letter-spacing:.08em;text-transform:uppercase}
.display{font-family:var(--display);font-weight:900;text-transform:uppercase;letter-spacing:-.01em;line-height:.92;word-spacing:.12em}
.h2{font-size:38pt;margin-bottom:8mm}
.h-ko{font-size:22pt;line-height:1.3;letter-spacing:-.02em;margin:3mm 0 5mm}
.headline{font-family:var(--body);font-weight:700;font-size:30pt;letter-spacing:-.03em;line-height:1.2}
.lead{font-size:10.5pt;line-height:1.75}
.standfirst{font-family:var(--accent-font);font-style:italic;font-size:14pt;line-height:1.45;margin-bottom:8mm}
:lang(ko) .standfirst{font-family:var(--body);font-style:normal;font-weight:400;font-size:13.5pt;line-height:1.7;letter-spacing:-.02em;color:#2a2830}
.pull{font-family:var(--accent-font);font-style:italic;font-size:19pt;line-height:1.35;padding-top:4mm;border-top:2px solid var(--black)}
:lang(ko) .pull{font-family:var(--body);font-style:normal;font-weight:600;font-size:17pt;line-height:1.5;letter-spacing:-.03em}
.pull.big{font-size:26pt;line-height:1.3;border-top:0;padding-top:0}
:lang(ko) .pull.big{font-size:22pt;line-height:1.45}
.pull.sm{font-size:13pt;margin:4mm 0 5mm;padding-top:3mm;border-top-width:1px}
:lang(ko) .pull.sm{font-size:11.5pt}
.num{color:var(--accent);display:block}
.dark .num{color:#a9a4b6}
.k{display:block;color:var(--muted);margin-bottom:1.8mm}
.closing{position:absolute;left:var(--m);right:var(--m);bottom:calc(var(--m) + 6mm);font-family:var(--accent-font);font-style:italic;font-size:15pt;margin:0;padding-top:4mm;border-top:1px solid var(--line)}
:lang(ko) .closing{font-family:var(--body);font-style:normal;font-weight:500;font-size:14pt;letter-spacing:-.02em}
.tbd{color:var(--accent);outline:1px dashed var(--accent);outline-offset:1mm}
.body{font-size:9.5pt;line-height:1.85}
/* images: frame clips, caption sits below */
.img{margin:0;display:flex;flex-direction:column;min-height:0}
.img .frame{flex:1;min-height:0;overflow:hidden;background:var(--paper-2)}
.img img{width:100%;height:100%;object-fit:cover;display:block}
.img figcaption{font-family:var(--mono);font-size:6.5pt;letter-spacing:.06em;color:var(--muted);margin-top:1.8mm;line-height:1.4}
.img figcaption b{font-weight:500;color:var(--black);margin-right:2mm}
.dark .img figcaption b{color:var(--paper)}
.grid{display:grid;gap:var(--gap);height:100%}
.bleed{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
/* cover */
.cover{display:flex;align-items:center;justify-content:center}
.cover-logo .box{width:44mm;height:44mm;display:block}
.cover-top,.cover-bottom{position:absolute;left:var(--m);right:var(--m);display:flex;justify-content:space-between;align-items:baseline;color:var(--muted)}
.cover-top{top:var(--m)}
.cover-bottom{bottom:calc(var(--m) + 4mm);border-top:1px solid var(--line);padding-top:3mm}
.cover-bottom p{margin:0}
.cover-line{font-size:9pt;letter-spacing:-.01em;color:var(--black)}
/* contents */
.g-toc{grid-template-columns:4fr 7fr;gap:14mm}
.toc-left{display:flex;flex-direction:column}
.toc-issue{color:var(--muted)}
.toc-small{margin-top:auto;columns:2;column-gap:6mm;font-size:7.5pt;border-top:1px solid var(--line);padding-top:3mm}
.toc-small li{display:flex;justify-content:space-between;gap:3mm;line-height:2;break-inside:avoid}
.toc-small .mono{color:var(--muted)}
.toc{border-top:1px solid var(--black)}
.toc li{display:grid;grid-template-columns:20mm 1fr 34mm 12mm;align-items:center;gap:5mm;padding:3mm 0;border-bottom:1px solid var(--line)}
.t-num{font-size:30pt;color:var(--accent)}
.t-title h3{font-size:20pt}
.t-title p{margin:1mm 0 0;color:var(--muted)}
.toc img{width:34mm;height:21mm;object-fit:cover}
.t-page{text-align:right;font-size:9pt}
/* chapter opener */
.opener{padding:0}
.opener::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0) 40%,rgba(0,0,0,.62));z-index:1}
.op-text{position:absolute;left:var(--m);right:var(--m);bottom:calc(var(--m) + 6mm);display:flex;align-items:flex-end;gap:8mm;z-index:2;color:var(--paper)}
.op-num{font-size:150pt;line-height:.72}
.op-title{font-size:56pt;margin-bottom:2mm}
.op-sub{font-family:var(--accent-font);font-style:italic;font-size:15pt;margin:0 0 1mm}
:lang(ko) .op-sub{font-family:var(--body);font-style:normal;font-weight:500;font-size:13pt}
/* question / meaning */
.g-question{grid-template-columns:1fr 1fr;grid-template-rows:auto 1fr}
.year{font-size:120pt;color:var(--paper);line-height:.8}
.g-question .story{grid-column:1;align-self:end;font-size:12pt;line-height:1.8;max-width:120mm}
.q-img{grid-column:2;grid-row:1/3}
.meaning-mark .wordmark{width:100%;height:auto;display:block;margin:2mm 0 12mm}
.cols-2{columns:2;column-gap:14mm;font-size:11pt;line-height:1.85}
.cols-2 p{break-inside:avoid}
/* practice */
.wwd-row{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--gap)}
.wwd{border-top:2px solid var(--black);padding-top:4mm}
.wwd .img .frame{aspect-ratio:4/3;flex:none}
.wwd .img{margin-bottom:4mm}
.wwd h3{font-size:12pt;line-height:1.35;margin:2mm 0 3mm;letter-spacing:-.01em}
.wwd li{font-size:8.5pt;color:#333;line-height:1.7}
.g-service{grid-template-columns:5fr 6fr;gap:12mm}
.g-service.flip{grid-template-columns:6fr 5fr}
.g-service.flip .sv-img{order:-1}
.sv-text{display:flex;flex-direction:column}
.sv-img{height:100%}
.facts{margin-top:6mm;border-top:1px solid var(--line);padding-top:5mm}
.chips{display:flex;flex-wrap:wrap;gap:1.5mm}
.chips li{border:1px solid var(--line);padding:.5mm 2.5mm;font-size:8.5pt;border-radius:10mm}
.sv-ill{width:30mm;height:auto;margin-top:auto;align-self:flex-start}
/* method */
.g-method{grid-template-columns:5fr 6fr;gap:14mm}
.m-left{display:flex;flex-direction:column}
.m-left .standfirst{font-size:12pt}
.m-left .pull{margin-top:auto}
.steps-v{display:flex;flex-direction:column;border-top:1px solid var(--black)}
.steps-v li{display:grid;grid-template-columns:22mm 1fr 20mm;align-items:center;border-bottom:1px solid var(--line);flex:1;min-height:0}
.step-num{font-size:30pt;color:var(--accent)}
.steps-v h4{font-size:12pt}
.steps-v img{height:20mm;width:auto;justify-self:end}
.g-about{grid-template-columns:7fr 4fr;gap:14mm}
.ab-text{display:flex;flex-direction:column}
.ab-h{font-size:38pt;margin:2mm 0 8mm}
.ab-copy{margin-top:auto;font-size:9.5pt;column-gap:9mm}
.ab-img{height:100%}
/* works */
.bleed-left{padding-left:calc(148.5mm + 11mm)}
.ft-img{position:absolute;left:0;top:0;bottom:0;width:148.5mm}
.bleed-right{padding-right:calc(148.5mm + 11mm)}
.fr-img{position:absolute;right:0;top:0;bottom:0;width:148.5mm}
.fr-img figcaption{display:none}
.ft-text,.fr-text{display:flex;flex-direction:column;height:100%}
.feature-title{font-size:30pt;letter-spacing:-.03em;line-height:1.2;margin:4mm 0 6mm}
.ft-text .meta,.fr-text .meta{margin-top:auto}
.fr-figs{display:grid;grid-template-columns:1fr 1fr;gap:5mm;height:34mm}
.meta{margin:5mm 0 0;display:grid;gap:2mm;border-top:1px solid var(--black);padding-top:3mm;font-size:8.5pt}
.meta div{display:grid;grid-template-columns:20mm 1fr;align-items:baseline}
.meta dt{font-family:var(--mono);font-size:6.5pt;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.meta dd{margin:0}
.g-article{grid-template-columns:7fr 4fr;gap:12mm}
.article-main{display:flex;flex-direction:column}
.article-body{margin-top:auto;columns:2;column-gap:9mm;border-top:1px solid var(--black);padding-top:5mm}
.article-body p{break-inside:avoid}
.a-img{height:100%}
.g-seq{grid-template-columns:5fr 3fr;grid-template-rows:1fr 1fr;gap:5mm}
.g-seq .s1{grid-row:1/3}
.g-seq.n1{grid-template-columns:1fr;grid-template-rows:1fr}
.g-seq.n2{grid-template-columns:1fr 1fr;grid-template-rows:1fr}.g-seq.n2 .s1{grid-row:auto}
.cards{display:grid;gap:var(--gap)}
.cards-4{grid-template-columns:repeat(4,1fr);gap:6mm}.cards-3{grid-template-columns:repeat(3,1fr)}.cards-2{grid-template-columns:repeat(2,1fr)}.cards-1{grid-template-columns:1fr 2fr}
.card .frame{aspect-ratio:4/3;flex:none}
.card .img{margin-bottom:3mm}
.card h4{font-size:11pt;margin:1mm 0 1mm}
.meta-line{color:var(--muted);font-size:6.5pt;margin-bottom:2mm}
.card-sum{font-size:8pt;line-height:1.7;color:#333}
/* people */
.profiles{display:grid;grid-template-columns:1fr 1fr;gap:14mm;height:100%}
.profile{display:grid;grid-template-columns:1fr 1fr;gap:6mm;min-height:0}
.pf-img{height:100%}
.pf-text{display:flex;flex-direction:column}
.profile h3{font-size:20pt;margin:2mm 0 1.5mm}
.pf-meta{color:var(--muted)}
.pf-sum{font-size:8.5pt;line-height:1.75;margin-top:auto}
.g-partner{grid-template-columns:5fr 6fr;gap:14mm}
.partner-name{font-size:30pt;letter-spacing:-.03em;line-height:1.2;margin:3mm 0 6mm}
.a-index{border-top:1px solid var(--black)}
.a-index li{display:grid;grid-template-columns:16mm 1fr auto;align-items:baseline;padding:4mm 0;border-bottom:1px solid var(--line)}
.a-n{font-size:22pt;color:var(--accent)}
.a-name{font-size:16pt;font-weight:600;letter-spacing:-.01em}
.a-index .mono{color:var(--muted)}
/* masthead */
.masthead{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12mm;height:100%;align-content:start;font-size:9pt}
.mh-logo{grid-column:1/-1;width:70mm;margin-bottom:6mm}
.mh-logo .wordmark{width:100%;height:auto;display:block}
.mh-col{margin:0;display:grid;gap:3.5mm;align-content:start;border-top:1px solid var(--black);padding-top:3mm}
.mh-col div{display:grid;grid-template-columns:34mm 1fr;align-items:baseline}
.mh-col dt{font-family:var(--mono);font-size:6.5pt;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.mh-col dd{margin:0}
.mh-fine{align-self:start;border-top:1px solid var(--line);padding-top:3mm;color:var(--muted);font-size:7pt}
/* back cover */
.back{padding:0}
.back-shade{position:absolute;inset:0;background:rgba(0,0,0,.6)}
.back-inner{position:absolute;left:var(--m);bottom:calc(var(--m) + 4mm);width:150mm}
.back .headline{font-size:28pt;margin-bottom:10mm}
.contact{display:grid;grid-template-columns:1fr 1fr;gap:4mm 10mm;margin:0}
.contact dt{color:#a9a4b6;margin-bottom:.5mm}.contact dd{margin:0;font-size:11pt}
.back-logo{position:absolute;right:var(--m);bottom:calc(var(--m) + 5mm);width:62mm;color:var(--paper)}
.back-logo .wordmark{width:100%;height:auto;display:block}
/* case studies */
:lang(ko) body{word-break:keep-all}
.ft-work{font-size:10pt;font-weight:600;margin:-3mm 0 5mm;color:#2a2830}
.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:4mm 6mm;margin:0 0 2mm}
.stat{border-top:1px solid var(--black);padding-top:2mm}
.s-v{display:block;font-size:26pt;line-height:1}
.s-v small{font-size:11pt;margin-left:.6mm;letter-spacing:0}
.s-l{display:block;font-size:7.5pt;color:var(--muted);margin-top:1mm}
.g-case2{grid-template-columns:7fr 5fr;gap:12mm}
.c2-main{display:flex;flex-direction:column}
.c2-intro{font-size:9.5pt;margin:5mm 0 0}
.decisions{margin-top:auto;display:grid;grid-template-columns:1fr 1fr;gap:3mm 7mm;border-top:1px solid var(--black);padding-top:4mm}
.decisions h4{font-size:9pt;margin:.5mm 0 1mm}
.decisions p{font-size:7.6pt;line-height:1.6;margin:0;color:#333}
.dn{display:grid;grid-template-rows:1fr 1fr auto;gap:4mm;min-height:0}
.dn-cap{font-size:7.5pt;color:var(--muted);margin:0}
.artist-wall{display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:repeat(3,1fr);gap:4mm 5mm;height:100%}
.aw-text{display:flex;flex-direction:column;justify-content:flex-start}
.aw-h{font-size:12pt;line-height:1.4;margin:2mm 0 3mm;letter-spacing:-.01em}
.aw-text p{font-size:7.6pt;line-height:1.65;color:#333;margin:0}
.aw{min-height:0}
.aw figcaption{font-size:6.2pt}
table.specs,table.index{width:100%;border-collapse:collapse;border-top:1px solid var(--black)}
table.specs th,table.index th{font-family:var(--mono);font-size:6.5pt;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:400;text-align:left;padding:2mm 3mm 2mm 0;border-bottom:1px solid var(--black)}
table.specs td{font-size:7.8pt;line-height:1.45;padding:2.2mm 3mm 2.2mm 0;border-bottom:1px solid var(--line);vertical-align:top}
table.specs td.w{font-weight:600;width:24%}
table.specs td.mono{font-size:7pt;white-space:nowrap;letter-spacing:0;text-transform:none}
.specs-note{font-size:7.5pt;color:var(--muted);margin-top:3mm}
.tr-lead{color:var(--muted);margin:0}
.tr-grid{display:grid;grid-template-columns:repeat(6,1fr);gap:5mm 4mm}
.tr-card .frame{aspect-ratio:4/3;flex:none}
.tr-card h4{font-size:8pt;line-height:1.35;margin:2mm 0 .8mm}
.tr-card .mono{font-size:5.8pt;color:var(--muted);margin:0 0 .8mm;letter-spacing:.04em}
.tr-work{font-size:6.8pt;line-height:1.45;margin:0;color:#333}
.index-cols{display:grid;grid-template-columns:1fr 1fr;gap:8mm}
table.index td{font-size:6.6pt;line-height:1.22;padding:.65mm 2.5mm .65mm 0;border-bottom:1px solid var(--line);vertical-align:top}
table.index td small{display:block;font-size:5.9pt;color:var(--muted);margin-top:.1mm}
table.index td b{font-weight:600}
table.index td.mono{font-size:6.3pt;letter-spacing:0;text-transform:none;color:var(--muted);width:8mm}
table.index td.u{width:17mm;color:var(--muted);font-size:6.2pt}
.page .head-row .h2{margin-bottom:5mm}
.partner-box{display:flex;flex-direction:column}
.partner-box .chips{margin-bottom:8mm}
.pb-k{margin-bottom:2mm}
.partner-box .a-name{font-size:12pt}
.partner-box .a-n{font-size:16pt}
.partner-box .a-index li{padding:2.6mm 0}
.g-partner .partner-box{grid-column:1/-1;max-width:150mm}
/* services: comparison and fit */
.compare{width:100%;border-collapse:collapse;table-layout:fixed}
.compare thead th{text-align:left;vertical-align:bottom;padding:0 6mm 3mm 0;border-bottom:2px solid var(--black);font-weight:400}
.compare thead th:first-child{width:30mm}
.cmp-ill img{height:24mm;width:auto;display:block;margin-bottom:3mm}
.cmp-t{display:block;font-size:13pt;font-weight:700;letter-spacing:-.01em;margin-top:1mm}
.compare tbody th{text-align:left;vertical-align:top;color:var(--muted);font-weight:400;padding:3.5mm 4mm 3.5mm 0;border-bottom:1px solid var(--line)}
.compare td{vertical-align:top;font-size:9pt;line-height:1.6;padding:3.5mm 6mm 3.5mm 0;border-bottom:1px solid var(--line)}
.compare tr.q td b{display:block;font-size:11pt;line-height:1.45;letter-spacing:-.01em;margin-bottom:1.5mm}
.cmp-s{display:block;font-size:8.3pt;color:#333}
.dots{font-size:8.6pt;line-height:1.75}
.fit-q{font-size:11.5pt;line-height:1.4;letter-spacing:-.015em;margin:2mm 0 0;padding:4mm 0 3mm;border-top:1px solid var(--black)}
.fit{margin:0;display:grid;gap:0;border-top:1px solid var(--line)}
.fit div{display:grid;grid-template-columns:20mm 1fr;align-items:baseline;padding:2.1mm 0;border-bottom:1px solid var(--line)}
.fit dt{font-family:var(--mono);font-size:6.8pt;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.fit dd{margin:0;font-size:8.8pt;line-height:1.5}
.fit .fit-case dd{font-weight:600}
.fit .chips{margin:0;gap:1.2mm}
.fit .chips li{font-size:7.6pt;padding:.3mm 2.2mm}
.fit .chips.out li{border-color:var(--accent);color:#3a3741}
'''


def render(lang):
    B.LANG = lang
    P = pages()
    P = [(c, l, toc(P) if c == 'contents' else x, t) for c, l, x, t in P]
    body = []
    for i, (cls, label, inner, _) in enumerate(P, 1):
        if cls == 'cover' or 'back' in cls.split():
            top = bottom = ''
        else:
            top = f'<div class="chrome top"><span>STANDS — {ISSUE}</span><span>{E(label)}</span></div>'
            bottom = f'<div class="chrome bottom"><span>{U("회사 소개서", "Company Profile")} · {datetime.date.today():%Y.%m}</span><span class="folio">{i:02d}</span></div>'
        body.append(f'<section class="page {E(cls)}">{top}{inner}{bottom}</section>')
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<title>STANDS — {U("회사 소개서", "Company Profile")} {ISSUE}</title>
<style>{FONT_CSS}{CSS}</style></head>
<body>{''.join(body)}</body></html>'''


if __name__ == '__main__':
    lang = 'en' if '--lang' in sys.argv and sys.argv[sys.argv.index('--lang') + 1] == 'en' else 'ko'
    if not os.path.isdir(os.path.join(OUT, 'fonts')):
        sys.exit('Fonts missing: run  python build/brochure_fonts.py  first.')
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f'brochure-{lang}.html')
    open(path, 'w', encoding='utf-8').write(render(lang))
    print('wrote', os.path.relpath(path, B.ROOT))

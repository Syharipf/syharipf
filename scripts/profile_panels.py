from base64 import b64encode
from pathlib import Path
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
from urllib.request import Request, urlopen

WIB = timezone(timedelta(hours=7))
COLORS = ['#64e2d8', '#92bfff', '#c49bf8', '#ffbda2', '#9be3ab']


def repositories(login):
    repos = []
    page = 1
    while True:
        url = f'https://api.github.com/users/{login}/repos?type=owner&per_page=100&page={page}'
        with urlopen(Request(url, headers={'User-Agent': 'profile-panels'}), timeout=20) as response:
            batch = json.load(response)
        repos.extend(repo for repo in batch if not repo['fork'] and not repo['private'])
        if len(batch) < 100:
            return repos
        page += 1


def panel(title, height, background=None, texture_height=253):
    texture = ''
    if background:
        reef = Path(__file__).resolve().parents[1] / 'assets/profile' / background
        still = reef.with_name(reef.stem + '-still.webp')
        texture = '<style>.still{display:none}@media(prefers-reduced-motion:reduce){.motion{display:none}.still{display:inline}}</style>'
        for kind, path in [('motion', reef), ('still', still)]:
            encoded = b64encode(path.read_bytes()).decode()
            texture += (f'<image class="{kind}" href="data:image/webp;base64,{encoded}" width="920" '
                        f'height="{texture_height}" preserveAspectRatio="none" opacity=".82"/>')
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}" '
            'font-family="ui-monospace, monospace" font-size="15" fill="#dcebf9">',
            f'<title>{escape(title)}</title>',
            f"""<defs>
              <linearGradient id="deep" x2=".2" y2="1">
                <stop stop-color="#143d55"/><stop offset=".48" stop-color="#0a2037"/><stop offset="1" stop-color="#080d22"/>
              </linearGradient>
              <linearGradient id="trail">
                <stop stop-color="#5cead1"/><stop offset=".55" stop-color="#74baff"/><stop offset="1" stop-color="#db9dff"/>
              </linearGradient>
              <clipPath id="hull"><path d="M0 26L26 0H920V{height-26}L894 {height}H0Z"/></clipPath>
              <pattern id="mesh" width="23" height="23" patternUnits="userSpaceOnUse">
                <path d="M23 0H0V23" fill="none" stroke="#7bbfe2" opacity=".085"/>
              </pattern>
            </defs>
            <g clip-path="url(#hull)">
              <rect width="920" height="{height}" fill="url(#deep)"/>
              {texture}
              <rect width="920" height="{height}" fill="url(#mesh)"/>
            </g>
            <style>
              @media(prefers-reduced-motion:no-preference){{
                .pulse{{animation:pulse 3s infinite alternate}}
                .flow{{animation:flow 14s linear infinite}}
                @keyframes pulse{{from{{opacity:.25}}to{{opacity:1}}}}
                @keyframes flow{{to{{stroke-dashoffset:-144}}}}
              }}
            </style>"""]


def repo_map(repos):
    out = panel('Coding timeline and public repository constellation', 490, 'reef.webp')
    out.append("""<text x="32" y="42" fill="#98f4e7">~/projects</text>
        <text x="29" y="85" font-family="system-ui" font-weight="700" font-size="35">Recent projects</text>
        <text x="32" y="113" fill="#b7d1e3">Newest public repositories · forks excluded</text>
        <path d="M0 220 Q190 153 396 226 T920 200 V490 H0Z" fill="#071427" opacity=".85" clip-path="url(#hull)"/>
        <path class="flow" d="M-20 194 Q31 158 82 158 C155 158 160 200 233 200 S311 158 384 158 S462 200 535 200 S613 158 686 158 S764 200 837 200 Q890 200 933 166"
              stroke="url(#trail)" stroke-width="2" stroke-dasharray="6 6" fill="none"/>""")
    milestones = sorted(repos, key=lambda r: (r['created_at'], r['name']))[-6:]
    for i, repo in enumerate(milestones):
        name = repo['name']
        label = escape(name if len(name) <= 16 else name[:15] + '…')
        date = datetime.fromisoformat(repo['created_at']).strftime('%d %b %Y')
        x, y = 82 + i * 151, 200 if i % 2 else 158
        out.append(f'<g transform="translate({x} {y})" text-anchor="middle"><title>{escape(name)}</title>'
                   '<circle r="12" fill="#8adcee" opacity=".2"/><circle r="5" fill="#a4f6ef"/>'
                   f'<text y="30" font-size="14" font-weight="bold">{label}</text>'
                   f'<text y="50" font-size="14" fill="#a7bed7">{date}</text></g>')
    out.append('''<path d="M28 274H892" stroke="#315068"/>
        <g fill="#8de6d9" font-size="16"><text x="28" y="306">Repository constellation</text>
        <text x="485" y="306">Latest pushes</text></g>
        <text x="890" y="306" text-anchor="end" fill="#a8bbd4">UTC</text>''')
    latest = sorted(repos, key=lambda r: r['pushed_at'] or '', reverse=True)[:5]
    groups = Counter(repo['language'] for repo in repos if repo['language'])
    # Group the five most common languages into constellations of individual repositories.
    for i, (lang, count) in enumerate(groups.most_common(5)):
        x, y = [(88, 366), (236, 361), (385, 366), (160, 439), (322, 439)][i]
        color = COLORS[i]
        out.append(f'<g transform="translate({x} {y})" fill="{color}"><title>{escape(lang)} · {count} repos</title>')
        for j in range(min(count, 20)):
            dx, dy = (j * 37 + 17) % 102 - 51, (j * 23 + 7) % 37 - 37
            out.append(f'<path d="M0 -13L{dx} {dy}" stroke="{color}" opacity=".27"/>'
                       f'<circle class="pulse" cx="{dx}" cy="{dy}" r="2.4" style="animation-delay:-{j % 9 * .3}s"/>')
        out.append(f'<text text-anchor="middle" y="10">{escape(lang)} · {count}</text></g>')
    out.append('<text x="26" y="476" font-size="12" fill="#9dbbd7">Top repository groups by primary language</text>')
    for i, repo in enumerate(latest):
        title = repo['name']
        display = title if len(title) <= 28 else title[:27] + '…'
        date = (repo['pushed_at'] or '')[:10]
        out.append(f'<text x="485" y="{340 + 30*i}"><title>{escape(title)}</title>'
                   f'{escape(display)}<tspan x="894" text-anchor="end" fill="#94bdd7">{date}</tspan></text>')
    return ''.join(out) + '</svg>'


def achievements(weeks, repos, now):
    days = [day for week in weeks for day in week['contributionDays']]
    best = streak = 0
    for day in days:
        streak = streak + 1 if day['contributionCount'] else 0
        best = max(streak, best)
    metrics = [(sum(d['contributionCount'] for d in days), 'Contributions'),
               (sum(d['contributionCount'] > 0 for d in days), 'Active days'),
               (best, 'Best streak · days'), (len(repos), 'Non-fork repos')]
    out = panel('Personal milestones and Jakarta update time', 196)
    local = now.astimezone(WIB)
    for radius in range(86, 260, 26):
        out.append(f'<circle cx="89" cy="91" r="{radius}" stroke="#72d8de" opacity=".18" '
                   'fill="none" clip-path="url(#hull)"/>')
    out.append(f'''<rect width="920" height="196" fill="#041324" opacity=".69" clip-path="url(#hull)"/>
        <g transform="translate(89 91)" stroke="#75ebd8" stroke-linecap="round">
          <circle r="64" stroke-dasharray="1 5.702" stroke-width="5" fill="#0a2136"/>
          <circle r="51" stroke="#466b83" fill="none"/>
          <path d="M0 0V-28" stroke-width="5" transform="rotate({local.hour*30 + local.minute/2})"/>
          <path d="M0 0V-43" stroke-width="3" stroke="#d6acff" transform="rotate({local.minute*6})"/>
          <circle r="4" fill="#e7ffff"/>
        </g>
        <text x="89" y="181" text-anchor="middle">{local:%H:%M} WIB</text>
        <text x="188" y="40" fill="#8ce4d6">GitHub activity · calendar snapshot</text>
        <text x="889" y="40" text-anchor="end" fill="#aec8db">Updated {local:%d %b %Y}</text>
        <path d="M188 145H890" stroke="#315068"/>
        <text x="188" y="176" fill="#aec8db">Contribution period · {days[0]["date"]} — {days[-1]["date"]}</text>''')
    for i, (value, label) in enumerate(metrics):
        out.append(f'<g transform="translate({188+i*180} 0)">'
                   f'<text y="99" font-size="39" font-weight="bold" fill="{COLORS[i]}">{value:,}</text>'
                   f'<text y="126">{label}</text></g>')
    return ''.join(out) + '</svg>'


def activity_chart(weeks, repos):
    out = panel('Public repositories by primary language and contributions by weekday', 258)
    out.append("""<style>@media(prefers-reduced-motion:no-preference){
        .bar{transform-box:fill-box;transform-origin:bottom;animation:rise .9s ease-out}
        @keyframes rise{from{transform:scaleY(0)}}
        .arc{animation:reveal 1.2s ease-out}
        @keyframes reveal{from{opacity:0;stroke-dashoffset:100}}
        }</style>
        <path d="M460 30V228" stroke="#315068"/>
        <g font-size="19" font-weight="bold" fill="#98f4e7">
          <text x="30" y="42">Languages by repository</text>
          <text x="492" y="42">Contributions by weekday</text>
        </g>""")
    counts = Counter(r['language'] for r in repos if r['language'])
    total = sum(counts.values())
    groups = counts.most_common(5)
    rest = total - sum(n for _, n in groups)
    if rest:
        groups.append(('Other', rest))
    offset = 0
    for i, (name, n) in enumerate(groups):
        color = (COLORS + ['#8195b4'])[i]
        share = 100 * n / total
        out.append(f'<circle class="arc" cx="114" cy="146" r="68" fill="none" stroke="{color}" '
                   f'stroke-width="15" pathLength="100" stroke-dasharray="{share*.97} 100" '
                   f'stroke-dashoffset="{-offset}" transform="rotate(-90 114 146)"/>'
                   f'<g transform="translate(218 {83+26*i})" fill="{color}">'
                   f'<circle cy="-5" r="4"/><text x="14">{escape(name[:14])}</text>'
                   f'<text x="210" text-anchor="end">{share:.1f}%</text></g>')
        offset += share
    out.append(f'<text x="114" y="146" font-size="29" text-anchor="middle">{total}</text>'
               '<text x="114" y="168" text-anchor="middle" fill="#abc4dc">repos</text>')
    values = [0] * 7
    for week in weeks:
        for day in week['contributionDays']:
            values[datetime.fromisoformat(day['date']).weekday()] += day['contributionCount']
    for i, label in enumerate('Mon Tue Wed Thu Fri Sat Sun'.split()):
        height = 114 * values[i] / (max(values) or 1)
        out.append(f'<g transform="translate({519+i*56} 0)" text-anchor="middle">'
                   f'<rect x="-15" y="89" width="30" height="114" rx="5" fill="#163149"/>'
                   f'<rect class="bar" x="-15" y="{203-height}" width="30" height="{height}" '
                   f'rx="5" fill="url(#trail)"/><text y="{193-height}">{values[i]}</text>'
                   f'<text y="231" fill="#abc4dc">{label}</text></g>')
    return ''.join(out) + '</svg>'

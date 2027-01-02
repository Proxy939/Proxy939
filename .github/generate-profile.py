from pathlib import Path
from collections import Counter
from html import escape
import json, math, os, re
from io import BytesIO
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from profile_theme import write_panel
from PIL import Image, ImageOps

def github(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Proxy939-profile"}
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(f"https://api.github.com/{path}", headers=headers), timeout=30) as response:
        return json.load(response)


profile = github("users/Proxy939")
repos = []
page = 1
while True:
    batch = github(f"users/Proxy939/repos?type=owner&per_page=100&page={page}")
    repos.extend(repo for repo in batch if not repo["fork"])
    if len(batch) < 100:
        break
    page += 1

red, ink, muted = "#ff484f", "#f3e6e5", "#c3a7a9"


def svg(name, width, height, body, extra=""):
    write_panel(name, f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{name.title()}">
<style>text{{font-family:ui-monospace,Consolas,monospace;fill:{ink}}} {extra}</style>
<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="17" fill="#12090c" stroke="#482026"/>
{"".join(body)}
</svg>
""")


def trimmed(value, limit):
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit-1].rstrip() + "…"


def rect(x,y,w,h,color,r=2):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'

def label(x,y,value,size=18,color=ink,bold=False):
    return f'<text x="{x}" y="{y}" font-size="{size}" style="fill:{color}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>'

def heading(title,hint='',x=34):
    return rect(x,24,12,12,red)+label(x+24,37,title,23,bold=True)+label(x+39+14*len(title),37,hint,16,muted)

font = {
    'A': ('01110','11011','10001','11111','10001','10001','10001'),
    'R': ('11110','10001','10001','11110','10100','10010','10001'),
    'D': ('11110','10001','10001','10001','10001','10001','11110'),
    'H': ('10001','10001','10001','11111','10001','10001','10001'),
    'Y': ('10001','10001','01010','00100','00100','00100','00100'),
}
login = profile["login"]
display_name = profile["name"] or login
first_name = display_name.split()[0].upper()
hero = [label(342, 60, f"{login.upper()}  /  GITHUB PROFILE", 16, muted)]
with urlopen(profile["avatar_url"], timeout=30) as response:
    avatar = ImageOps.autocontrast(ImageOps.fit(Image.open(BytesIO(response.read())).convert("L"), (46, 46)))
for y in range(46):
    for x in range(46):
        radius = math.hypot(x-22.5,y-22.5)
        if radius <= 23:
            light = avatar.getpixel((x,y))
            color = f'#{50+light*3//4:02x}{7+light//7:02x}{14+light//6:02x}' if radius < 22.2 else '#e85c62'
            hero.append(rect(38+6*x,36+6*y,5.1,5.1,color,0.7))
if len(first_name) <= 7 and all(char in font for char in first_name):
    for i, char in enumerate(first_name):
        for row, pattern in enumerate(font[char]):
            for col, bit in enumerate(pattern):
                if bit == '1':
                    x, y = 342 + 91*i + 14*col, 98 + 14*row
                    hero.append(f'<g class="shine" style="animation-delay:{(i*.21+col*.025):.2f}s">{rect(x,y,12,12,"#e92536")}</g>')
else:
    hero.append(label(342, 180, trimmed(display_name, 24), 46, red, True))

hero += [
    label(342, 238, trimmed(profile["bio"] or "", 45), 24, bold=True),
    rect(342, 259, 10, 10, red),
    label(362, 269, trimmed(profile["location"] or "Earth", 48).upper(), 16, muted),
]
svg('banner',1040,350,hero,'.shine { animation: pulse 4s ease-in-out infinite; } @keyframes pulse { 0%,28%,100% { opacity:.84 } 14% { opacity:1; filter:brightness(1.55) } } @media(prefers-reduced-motion:reduce){.shine{animation:none}}')

about = [heading('about','git log --graph'),rect(40,79,2,173,'#aa2633',0)]
latest = sorted(
    (repo for repo in repos if repo["name"].lower() != login.lower()),
    key=lambda repo: (repo["pushed_at"] or "", repo["name"]),
    reverse=True,
)[:3]
rows = [("HEAD", profile["bio"] or display_name, "profile")]
rows.extend(
    ("work", f'{repo["name"]} · {repo["description"]}' if repo["description"] else repo["name"], "public")
    for repo in latest
)
rows.append(("init", f'On GitHub since {profile["created_at"][:4]}', "about"))
for index, (ref, title, tag) in enumerate(rows):
    title = trimmed(title, 65)
    y=87+41*index
    about += [rect(34,y-12,14,14,red,3),label(64,y,ref,16,red),label(133,y,title,19,bold=True),label(915,y,tag,15,muted)]
svg('about',1040,288,about)

stats = [heading('stats','public repositories · log scale'),heading('languages','',650)]
values = [('repos',len(repos)),('stars',sum(r['stargazers_count'] for r in repos)),('forks',sum(r['forks_count'] for r in repos)),('issues',sum(r['open_issues_count'] for r in repos))]
maximum = max(1, *(value for _, value in values))
for i,(name,value) in enumerate(values):
    x=35+i*147
    segments=math.ceil(13*math.log1p(value)/math.log1p(maximum))
    stats += [label(x,230-segments*11,f'{value:,}',23,bold=True),label(x,268,name,17,muted)]
    for row in range(segments):
        stats.append(rect(x,238-11*row,90,9,'#ff5660' if row==segments-1 else '#cb2134'))
counts = Counter(repo['language'] for repo in repos if repo['language'])
buckets = counts.most_common(4)
remaining = counts.total()-sum(count for _,count in buckets)
if remaining:
    buckets.append(('Other',remaining))
colors = [red,'#f4e8e6','#f5838d','#a6273c','#69505c']
cell=0
cumulative=0
for i,(name,count) in enumerate(buckets):
    cumulative+=count
    end=round(100*cumulative/counts.total())
    while cell<end:
        stats.append(rect(650+16*(cell%10),64+16*(cell//10),14,14,colors[i]))
        cell+=1
    stats += [rect(830,70+30*i,11,11,colors[i]),label(848,80+30*i,name,16,bold=True),label(974,80+30*i,f'{100*count/counts.total():.0f}%',15,muted)]
stats.append(label(650,268,'Primary language per original repo',15,muted))
svg('stats',1040,291,stats)


query = f"author:{login} is:pr is:public -user:{login}"
repositories = set()
for page in range(1, 11):
    params = urlencode({"q": query, "per_page": 100, "page": page})
    results = github(f"search/issues?{params}")
    if results["incomplete_results"] or results["total_count"] > 1000:
        raise ValueError("GitHub returned incomplete open-source contribution results")
    for pr in results["items"]:
        repository = pr["repository_url"].removeprefix("https://api.github.com/repos/")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise ValueError("Unexpected pull request repository")
        repositories.add(repository)
    if page * 100 >= results["total_count"]:
        break

names = sorted(repositories, key=str.casefold)
body = [heading("open-source contributions")]
for index, name in enumerate(names):
    y = 57 + index * 52
    body.append(f'<g class="repo-row" style="animation-delay:{index * .12:.2f}s">')
    body.append(rect(34, y, 972, 42, "#221317", 8))
    body.append(rect(50, y + 16, 10, 10, red))
    body.append(label(73, y + 27, name, min(22, int(1480 / len(name))), ink, True))
    body.append("</g>")
svg("oss-repositories", 1040, 72 + 52 * len(names), body, """.repo-row { animation:repo-pulse 4s ease-in-out infinite; }
@keyframes repo-pulse {
    0%, 36%, 100% { opacity:1; transform:translateY(0); }
    18% { opacity:.8; transform:translateY(-2px); }
}
""")

readme = Path("README.md")
content = readme.read_text(encoding="utf-8")
start = "<!-- open-source:start -->"
end = "<!-- open-source:end -->"
before, _ = content.split(start, 1)
_, after = content.split(end, 1)
alt = escape("Open-source contributions: " + ", ".join(names), quote=True)
panel = (
    '<p><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/oss-repositories-static.svg">'
    f'<img src="assets/oss-repositories.svg" width="100%" alt="{alt}"></picture></p>'
)
readme.write_text(before + start + "\n" + panel + "\n" + end + after, encoding="utf-8")

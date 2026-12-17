import json
import os
import urllib.request
from datetime import datetime
import calendar
import math

username = "Qunerum"
org_name = "QunetraHub"
mainClr = "f0b2bc"
backClr = "0d1117"
backTClr = "444"
w = 1000
h = 480
statW = w / 2 + 100
statH = 160
statX = w - statW - 20
statY = h - 30
statLineClr = mainClr
commitTxtClr = "aaa"
commitCurTxtClr = "ccc"
commitTxtSize = 10
maxLangs = 13
maxRepos = 10
minPct = 0.0



cnt = [
	f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">',
	f'<rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="15" fill="#{backClr}" stroke="#{mainClr}" stroke-width="3"/>',
]
token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
headers = {
	"User-Agent": "Python-SVG-Generator",
	"Accept": "application/vnd.github+json",
}
if token:
	headers["Authorization"] = f"Bearer {token}"
req_count = 0
def api_request(url, payload=None, method=None, extra_headers=None, timeout=10):
	global req_count
	req_count += 1
	print(f"\rRequest: {req_count}/83\033[K", end='');
	req_headers = dict(headers)
	if extra_headers:
		req_headers.update(extra_headers)
	data_bytes = None
	if payload is not None:
		data_bytes = json.dumps(payload).encode("utf-8")
		if method is None:
			method = "POST"
	req = urllib.request.Request(
		url,
		data=data_bytes,
		headers=req_headers,
		method=method,
	)
	with urllib.request.urlopen(req, timeout=timeout) as resp:
		return json.loads(resp.read().decode("utf-8"))
def getCommit(day: int, month: int, year: int) -> int:
	target_date = f"{year:04d}-{month:02d}-{day:02d}"
	from_dt = f"{target_date}T00:00:00Z"
	to_dt = f"{target_date}T23:59:59Z"
	query = """
	query($login: String!, $from: DateTime!, $to: DateTime!) {
	  user(login: $login) {
	    contributionsCollection(from: $from, to: $to) {
	      contributionCalendar {
	        weeks {
	          contributionDays {
	            date
	            contributionCount
	          }
	        }
	      }
	    }
	  }
	}
	"""
	result = api_request(
		"https://api.github.com/graphql",
		payload={
			"query": query,
			"variables": {
				"login": username,
				"from": from_dt,
				"to": to_dt,
			},
		},
		extra_headers={"Content-Type": "application/json"},
		timeout=10,
	)
	if "errors" in result:
		raise RuntimeError(f"Błąd GraphQL API: {result['errors']}")
	weeks = (result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"])
	for week in weeks:
		for entry in week["contributionDays"]:
			if entry["date"] == target_date:
				return int(entry["contributionCount"])
	return 0
def get_all_repos():
	repos = []
	page = 1
	while True:
		batch = api_request(f"https://api.github.com/users/{username}/repos?type=owner&per_page=100&page={page}")
		if not batch:
			break
		repos.extend(batch)
		if len(batch) < 100:
			break
		page += 1
	return repos
def get_repo_languages(owner, repo_name):
	return api_request(f"https://api.github.com/repos/{owner}/{repo_name}/languages")
def fetch_linguist_colors():
	url = ("https://raw.githubusercontent.com/github-linguist/linguist/main/lib/linguist/languages.yml")
	colors = {}
	current_lang = None
	req = urllib.request.Request(url, headers=headers)
	with urllib.request.urlopen(req, timeout=15) as resp:
		for raw_line in resp.read().decode("utf-8", errors="ignore").splitlines():
			if raw_line and not raw_line[0].isspace() and raw_line.endswith(":"):
				current_lang = raw_line[:-1].strip().strip('"')
			elif current_lang and raw_line.startswith("  color:"):
				val = raw_line.split(":", 1)[1].strip().strip('"').lstrip("#")
				if val:
					colors[current_lang] = val
				current_lang = None
	return colors
def get_org_repos():
	if not org_name:
		return []
	repos = []
	page = 1
	while True:
		batch = api_request(f"https://api.github.com/orgs/{org_name}/repos?type=all&per_page=100&page={page}")
		if not batch:
			break
		repos.extend(batch)
		if len(batch) < 100:
			break
		page += 1
	return repos
def format_bytes(num_bytes: int) -> str:
	units = ["B", "KiB", "MiB", "GiB", "TiB"]
	val = float(max(0, num_bytes))
	for unit in units:
		if val < 1024.0 or unit == units[-1]:
			if unit == "B":
				return f"{int(val)} B"
			return f"{val:.1f} {unit}"
		val /= 1024.0

def addText(x, y, c, fs, t, b = 0):
	global cnt
	s = ''
	if b == 1:
		s = 'font-weight="bold" '
	cnt.append(f'<text x="{x}" y="{y}" fill="#{c}" font-family="monospace" {s}font-size="{fs}">{t}</text>')
def addLine(x1, y1, x2, y2, c, t, p = 0):
	global cnt
	cnt.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#{c}" stroke-width="{t}" stroke-dasharray="{p} {p}"/>')
def addRect(x, y, w, h, r, c):
	global cnt
	cnt.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#{c}"/>')
def addWheel(x, y, r, c):
	global cnt
	cnt.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#{c}"/>')
def addDonutChart(cx, cy, r, sw, segments, bg_color="0d1117"):
	global cnt
	circ = 2 * math.pi * r
	total_pct = sum(p for p, _ in segments)
	scale = (100.0 / total_pct) if total_pct > 100.0 else 1.0
	offset = 0.0
	for pct, clr in segments:
		norm_pct = max(0.0, pct * scale)
		seg_len = (norm_pct / 100.0) * circ
		if seg_len <= 0:
			continue
		c_hex = clr.lstrip("#")
		cnt.append(
			f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#{c_hex}" '
			f'stroke-width="{sw}" stroke-dasharray="{seg_len:.6f} {circ:.6f}" '
			f'stroke-dashoffset="{-offset:.6f}" transform="rotate(-90 {cx} {cy})"/>'
		)
		offset += seg_len
	if bg_color:
		inner_r = max(0.0, r - sw / 2)
		cnt.append(f'<circle cx="{cx}" cy="{cy}" r="{inner_r:.2f}" fill="#{bg_color.lstrip("#")}"/>')

data = api_request(f"https://api.github.com/users/{username}")
now = datetime.now()
y = now.year
m = now.month
d = now.day
dim = calendar.monthrange(y, m)[1]
maxC = 0
allC = 0
coms = []
for i in range(1, dim + 1):
	if i <= now.day:
		c = getCommit(i, m, y)
		allC += c
		if c > maxC:
			maxC = c
		coms.append(c)

user_repos = get_all_repos()
org_repos = get_org_repos()
combined_repos = []
seen_full_names = set()
for r in user_repos + org_repos:
	full_name = r.get("full_name") or r["name"]
	if full_name not in seen_full_names:
		seen_full_names.add(full_name)
		combined_repos.append(r)
stars = sum(r["stargazers_count"] for r in combined_repos)

ti = 2
ts = 20
stc = statX - 20 - commitTxtSize
addText(20, ti * ts, mainClr, 24, f"{data["name"]}", 1)
ti += 0.9
addText(20, ti * ts, "555", 10, f"@{data["login"]}", 1)
ti += 1.1
addText(20, ti * ts, "7ee787", 12, "C Mid Developer")
ti += 1
addText(20, ti * ts, "7ee787", 12, "OS: Arch Linux + KDE Plasma")
ti += 1
addText(20, ti * ts, "7ee787", 12, "Editor: Kate")
ti += 1
addText(20, ti * ts, "7ee787", 12, f"Location: {data["location"]}")
ti += 1
addText(20, ti * ts, "7ee787", 12, "Spoken: PL, RU, ENG")
ti += 0.8
addLine(2, ti * ts, stc, ti * ts, mainClr, 2)
ti += 1.2
addText(20, ti * ts, "7ee787", 12, "Focus: OSDev, Graphics, LangDev, AI")
ti += 1
addText(20, ti * ts, "7ee787", 12, "Projects:")
ti += 1
addText(20, ti * ts, "7ee787", 12, "-> OS: Qunetra, QSC")
ti += 1
addText(20, ti * ts, "7ee787", 12, "-> GFX/Media: QGPU, QEngine, QFont, QSound")
ti += 1
addText(20, ti * ts, "7ee787", 12, "-> Langs: QCode, QCode+, QAsm, Qune")
ti += 1
addText(20, ti * ts, "7ee787", 12, "-> AI/Net/Web: QCNN, QChat, CrossCalc")
ti += 1
addText(20, ti * ts, "7ee787", 12, "Core: C99, x86 Asm")
ti += 1
addText(20, ti * ts, "7ee787", 12, "Tools: GCC, NASM, Make, QEMU")
ti += 0.8
addLine(2, ti * ts, stc, ti * ts, mainClr, 2)
ti += 1.2
addText(20, ti * ts, "7ee787", 12, f"Public Repos: {data["public_repos"]}")
ti += 1
addText(20, ti * ts, "7ee787", 12, f"Followers: {data["followers"]}")
ti += 1
addText(20, ti * ts, "7ee787", 12, f"Following: {data["following"]}")
ti += 1
addText(20, ti * ts, "7ee787", 12, f"Stars: {stars}")
ti += 1

addText(20, h - 16, backTClr, 12, f"Last update: {d}.{m}.{y} - {now.hour:02}:{now.minute:02}")
addLine(stc, 2, stc, h - 2, mainClr, 2)

total_bytes = {}
repo_stats = []
for r in combined_repos:
	if r.get("fork"):
		continue
	owner_login = r.get("owner", {}).get("login") or username
	langs = get_repo_languages(owner_login, r["name"])
	repo_b = sum(langs.values())
	repo_stats.append((r["name"], repo_b, langs))
	for lang, byte_count in langs.items():
		total_bytes[lang] = total_bytes.get(lang, 0) + byte_count
all_bytes = sum(total_bytes.values())
top5_repos = sorted(repo_stats, key=lambda x: x[1], reverse=True)
lang_stats = []
if all_bytes > 0:
	for lang, b in sorted(total_bytes.items(), key=lambda x: x[1], reverse=True):
		pct = (b / all_bytes) * 100.0
		lang_stats.append((lang, pct, b))
linguist_colors = fetch_linguist_colors()
clrs = [
	(lang, linguist_colors.get(lang, "8b949e"))
	for lang, _pct, _b in lang_stats
]
langs_donut = []
legend_items = []
other_pct = 0.0
kept_count = 0
for lang, pct, _b in lang_stats:
	if kept_count >= maxLangs - 1 or pct < minPct:
		other_pct += pct
	else:
		clr = linguist_colors.get(lang, "8b949e")
		langs_donut.append((pct, clr))
		legend_items.append((lang, pct, clr))
		kept_count += 1
if other_pct > 0:
	other_clr = "8b949e"
	langs_donut.append((other_pct, other_clr))
	legend_items.append(("Other", other_pct, other_clr))
ly = statY - statH - 40
lx = w - ly / 2 + 20
lr = 90
lw = 40
lcd = 5
lcw = 5
addDonutChart(lx, ly / 2, lr - lw / 2, lw, langs_donut)
lcr = lr - lw - lcd
addWheel(lx, ly / 2, lcr, mainClr)
addWheel(lx, ly / 2, lcr - lcw, backClr)
lsx = 280
lrx = lx - lsx - 20
addRect(lrx, 20, 200, len(legend_items) * 16 + 8, 5, "000")
for idx, (lang, pct, clr) in enumerate(legend_items, start=1):
	row_y = 20 + idx * 16
	lang_x = lx - lsx
	addWheel(lang_x - 10, row_y - 4, 4, clr)
	addText(lang_x, row_y, clr, 12, f"{idx}. {lang} ({pct:.2f}%)", 1)
addLine(lrx - 10, 2, lrx - 10, ly, mainClr, 2)

tox = stc + 10
toy = 26
addText(tox, toy, mainClr, 16, f"Top {maxRepos} Repos ", 1)
addText(tox + 120, toy, backTClr, 10, f"by size", 1)
for idx, (repo_name, repo_b, langs) in enumerate(top5_repos[:maxRepos], start=1):
	row_y = toy + idx * 18
	top_lang = max(langs, key=langs.get) if langs else None
	dot_clr = linguist_colors.get(top_lang, "8b949e") if top_lang else "8b949e"
	atx = 4
	if idx < 10:
		atx += 6
	addText(tox + atx, row_y, "ccc", 11, f"{idx}. {repo_name} ({format_bytes(repo_b)})", 1)
addText(stc + 10, ly - 10, backTClr, 12, f"All bytes: {format_bytes(all_bytes)}")

addLine(stc, ly, w - 2, ly, mainClr, 2)
last = 0
stepX = statW / 31
stepY = statH / maxC
for i in range(1, maxC + 1):
	y = statY - i * stepY
	tx = commitTxtSize * 2
	if i < 10:
		tx = commitTxtSize * 1.5
	addText(statX - tx, y + 3, commitTxtClr, commitTxtSize, f"{i}")
	addLine(statX, y, statW + statX, y, "333", 0.4)
addText(statX + 10, statY - statH - 16, commitTxtClr, 16, f"{allC} commits in {calendar.month_name[m]} {now.year}")
addLine(statX, statY, statX, statY - statH, "333", 0.4)
addText(statX - 10, statY + 12, commitTxtClr, commitTxtSize, "0")
for i in range(1, dim + 1):
	x = statX + i * stepX
	addLine(x, statY, x, statY - statH, "333", 0.4)
	tx = commitTxtSize / 3
	if i >= 10:
		tx = commitTxtSize / 2
	if i == d:
		addText(x - tx, statY + 12, commitCurTxtClr, commitTxtSize, f"{i}", 1)
	else:
		addText(x - tx, statY + 12, commitTxtClr, commitTxtSize, f"{i}")
	if i <= now.day:
		c = coms[i - 1]
		scy = statY - c * stepY
		if i == d:
			addLine(x, statY, x, scy, "888", 1, 5)
		addLine(statX + (i - 1) * stepX, statY - last * stepY, x, scy, statLineClr, 2)
		addWheel(x, scy, 2.5, statLineClr)
		last = c
addLine(statX, statY, statW + statX, statY, "bbb", 1)

cnt.append("</svg>")
with open("stats.svg", "w", encoding="utf-8") as f:
	f.write("\n".join(cnt))

print()

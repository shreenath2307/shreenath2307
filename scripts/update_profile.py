"""Rewrites the auto-updated part of README.md and draws profile/activity.svg."""
import datetime as dt, json, os, re, urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "shreenath2307")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SKIP = {USER.lower(), "aws_weather_"}  # repos never listed
ICONS = {"JavaScript": "js", "TypeScript": "ts", "Python": "py", "HTML": "html", "CSS": "css",
         "C++": "cpp", "C": "c", "Dart": "dart", "Java": "java", "Kotlin": "kotlin", "Go": "go",
         "Rust": "rust", "PHP": "php", "Swift": "swift", "Shell": "bash"}


def api(path, body=None):
    req = urllib.request.Request("https://api.github.com" + path,
                                 data=json.dumps(body).encode() if body else None)
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def cell(text):
    return (text or "").replace("|", "/").replace("<", "&lt;").replace("\n", " ").strip()


def latest_block():
    repos = [r for r in api(f"/users/{USER}/repos?per_page=100&sort=pushed&type=owner")
             if not r["fork"] and not r["private"] and r["name"].lower() not in SKIP]

    size = {}
    for r in repos[:30]:
        for lang, n in api(f"/repos/{r['full_name']}/languages").items():
            size[lang] = size.get(lang, 0) + n
    icons = [ICONS[l] for l in sorted(size, key=size.get, reverse=True) if l in ICONS]

    out = []
    if icons:
        out += ["**Languages in my public repos right now**", "",
                f'<img src="https://skillicons.dev/icons?i={",".join(icons)}" alt="{", ".join(icons)}">', ""]

    out += ["**Recently pushed**", "", "| Repository | About | Language | Last push |", "|---|---|---|---|"]
    for r in repos[:5]:
        out.append(f"| [{r['name']}]({r['html_url']}) | {cell(r['description'])} | "
                   f"{r['language'] or ''} | {r['pushed_at'][:10]} |")

    found = api(f"/search/commits?q=author:{USER}+-user:{USER}&sort=author-date&order=desc&per_page=100")
    others = {}
    for item in found["items"]:
        repo = item["repository"]
        others.setdefault(repo["full_name"], (repo["html_url"], item["commit"]["author"]["date"][:10]))
    if others:
        out += ["", "**Recent commits in other people's repos**", ""]
        out += [f"- [{name}]({url}), last on {day}" for name, (url, day) in list(others.items())[:6]]
    return "\n".join(out)


def activity_svg():
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "weeks{contributionDays{date contributionCount}}}}}}")
    data = api("/graphql", {"query": query, "variables": {"u": USER}})
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]][-31:]
    top = max(1, max(d["contributionCount"] for d in days))
    pts = [(50 + i * 920 / max(1, len(days) - 1), 220 - d["contributionCount"] / top * 150)
           for i, d in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#EDF1F2"/>' for x, y in pts)
    labels = "".join(f'<text x="{pts[i][0]:.1f}" y="245" text-anchor="middle">{int(days[i]["date"][8:])}</text>'
                     for i in range(0, len(days), 3))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="260" viewBox="0 0 1000 260" '
            'font-family="monospace" font-size="13" fill="#8FA8D6">'
            '<rect width="1000" height="260" rx="14" fill="#0F2A30"/>'
            f'<text x="30" y="36" font-size="18" fill="#EDF1F2">Contributions, last {len(days)} days</text>'
            f'<text x="30" y="74">{top}</text><text x="30" y="224">0</text>'
            f'<polygon points="50,220 {line} 970,220" fill="#7FB8C0" opacity=".25"/>'
            f'<polyline points="{line}" fill="none" stroke="#7FB8C0" stroke-width="3"/>{dots}{labels}</svg>')


def main():
    # Each part is independent: if one API call fails, the previous version stays.
    try:
        readme = open("README.md", encoding="utf-8").read()
        block = latest_block()
        readme = re.sub(r"(<!--AUTO:START-->).*?(<!--AUTO:END-->)",
                        lambda m: f"{m[1]}\n{block}\n{m[2]}", readme, flags=re.S)
        open("README.md", "w", encoding="utf-8").write(readme)
    except Exception as e:
        print("::warning::latest work not updated:", e)
    try:
        os.makedirs("profile", exist_ok=True)
        svg = activity_svg()
        open("profile/activity.svg", "w", encoding="utf-8").write(svg)
    except Exception as e:
        print("::warning::activity graph not updated:", e)


if __name__ == "__main__":
    main()

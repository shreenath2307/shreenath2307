"""Rewrites the auto-updated part of README.md."""
import json, os, re, urllib.request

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


def main():
    try:
        readme = open("README.md", encoding="utf-8").read()
        block = latest_block()
        readme = re.sub(r"(<!--AUTO:START-->).*?(<!--AUTO:END-->)",
                        lambda m: f"{m[1]}\n{block}\n{m[2]}", readme, flags=re.S)
        open("README.md", "w", encoding="utf-8").write(readme)
    except Exception as e:
        print("::warning::latest work not updated:", e)


if __name__ == "__main__":
    main()

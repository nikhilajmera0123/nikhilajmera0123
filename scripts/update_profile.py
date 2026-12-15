"""Rebuild assets/stats.svg and the README activity list from the GitHub API."""
import json, os, re, urllib.request
from html import escape

USER = "nikhilajmera0123"

def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def card(repos, stars, followers, langs):
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda x: -x[1])[:4]
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 250" font-family="Segoe UI,Arial,sans-serif">',
         '<rect width="600" height="250" rx="14" fill="#000"/>']
    for x, v, label in ((100, repos, "Public repos"), (300, stars, "Stars earned"), (500, followers, "Followers")):
        s.append(f'<g text-anchor="middle"><text x="{x}" y="55" font-size="34" fill="#22d3ee">{v}</text>'
                 f'<text x="{x}" y="80" font-size="16" fill="#e6edf3">{label}</text></g>')
    for i, (name, size) in enumerate(top):
        y, pct = 125 + i * 32, size / total * 100
        s.append(f'<text x="30" y="{y}" font-size="15" fill="#e6edf3">{escape(name)}</text>'
                 f'<rect x="200" y="{y-11}" width="{max(3, pct*3):.0f}" height="12" rx="6" fill="#a855f7"/>'
                 f'<text x="570" y="{y}" font-size="15" text-anchor="end" fill="#e6edf3">{pct:.1f}%</text>')
    if not top:
        s.append('<text x="300" y="160" text-anchor="middle" fill="#8b949e">Languages appear after the first workflow run</text>')
    return "".join(s) + "</svg>"

def activity(events):
    verbs = {"PushEvent": "Pushed to", "PullRequestEvent": "Pull request in", "IssuesEvent": "Issue in",
             "CreateEvent": "Created in", "ReleaseEvent": "Released"}
    lines = []
    for e in events:
        repo = e["repo"]["name"]
        if e["type"] not in verbs or repo == f"{USER}/{USER}":
            continue
        line = f"- {verbs[e['type']]} [{repo}](https://github.com/{repo}) on {e['created_at'][:10]}"
        if line not in lines:
            lines.append(line)
    return "\n".join(lines[:5]) or "No recent public activity."

def main():
    user = get(f"/users/{USER}")
    repos = [r for r in get(f"/users/{USER}/repos?per_page=100") if not r["fork"]]
    langs = {}
    for r in repos:
        if r["name"] != USER:
            for k, v in get(f"/repos/{r['full_name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
    open("assets/stats.svg", "w").write(card(user["public_repos"], sum(r["stargazers_count"] for r in repos),
                                            user["followers"], langs))
    text = open("README.md", encoding="utf-8").read()
    block = f"<!--ACTIVITY:START-->\n{activity(get(f'/users/{USER}/events/public?per_page=50'))}\n<!--ACTIVITY:END-->"
    text = re.sub(r"<!--ACTIVITY:START-->.*?<!--ACTIVITY:END-->", lambda _: block, text, flags=re.S)
    open("README.md", "w", encoding="utf-8").write(text)

if __name__ == "__main__":
    main()

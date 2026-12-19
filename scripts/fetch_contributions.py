#!/usr/bin/env python3
"""
Scrape real daily contribution counts from GitHub's public contributions page
(the same fragment the profile page renders) and write data/contributions.json.

No token, no login, no GraphQL. Standard library only, so the workflow needs no
pip install. Run by .github/workflows/update-profile-art.yml before the renderer.

Only public contributions are visible this way. Private contributions, if you
turn them on in GitHub settings, do not show up here.
"""
import datetime
import json
import os
import re
import sys
import urllib.request

USERNAME = os.environ.get("GH_PROFILE_USER", "ahmdelsayed")
URL = "https://github.com/users/%s/contributions" % USERNAME
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "contributions.json")

TD = re.compile(r'<td[^>]*class="ContributionCalendar-day"[^>]*>')
TIP = re.compile(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', re.S)


def fetch_html():
    req = urllib.request.Request(URL, headers={"User-Agent": "profile-readme-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def parse(html):
    tips = dict(TIP.findall(html))
    days = []
    for td in TD.findall(html):
        date = re.search(r'data-date="([^"]+)"', td)
        level = re.search(r'data-level="(\d+)"', td)
        cell_id = re.search(r'id="([^"]+)"', td)
        if not (date and cell_id):
            continue
        tip = re.sub(r"<[^>]+>", "", tips.get(cell_id.group(1), ""))
        if re.search(r"no contribution", tip, re.I):
            count = 0
        else:
            m = re.match(r"\s*(\d+)", tip)
            count = int(m.group(1)) if m else 0
        days.append({
            "date": date.group(1),
            "count": count,
            "level": int(level.group(1)) if level else 0,
        })
    days.sort(key=lambda d: d["date"])
    return days


def streaks(days):
    """Longest run of days with at least one contribution, and the run that ends today."""
    longest = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        longest = max(longest, run)

    today = datetime.date.today().isoformat()
    current = 0
    for d in reversed(days):
        # today may still be empty early in the day; that does not break the streak
        if d["date"] == today and d["count"] == 0:
            continue
        if d["count"] > 0:
            current += 1
        else:
            break
    return current, longest


def api(path, token=None):
    """One authenticated REST call, or None if it fails. Token comes from Actions."""
    headers = {"User-Agent": "profile-readme-bot/1.0", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001 - a missing number must never break the art
        print("api %s failed: %s" % (path, e), file=sys.stderr)
        return None


def extras(token):
    """Stars, pull requests, issues and contributed-to repos, from the same run."""
    out = {"stars": 0, "pull_requests": 0, "issues": 0, "contributed_to": 0}
    repos = api("/users/%s/repos?per_page=100&type=owner" % USERNAME, token)
    if isinstance(repos, list):
        out["stars"] = sum(int(r.get("stargazers_count") or 0) for r in repos)
    for key, q in (("pull_requests", "type:pr"), ("issues", "type:issue")):
        d = api("/search/issues?q=author:%s+%s&per_page=1" % (USERNAME, q), token)
        if isinstance(d, dict):
            out[key] = int(d.get("total_count") or 0)
    if token:
        body = json.dumps({"query": 'query{user(login:"%s"){repositoriesContributedTo(first:1,'
                                    'contributionTypes:[COMMIT,ISSUE,PULL_REQUEST]){totalCount}}}'
                                    % USERNAME}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                     headers={"Authorization": "Bearer " + token,
                                              "User-Agent": "profile-readme-bot/1.0",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            out["contributed_to"] = int(d["data"]["user"]["repositoriesContributedTo"]["totalCount"])
        except Exception as e:  # noqa: BLE001
            print("graphql failed: %s" % e, file=sys.stderr)
    return out


def public_repos():
    """Repo count straight from the public API. Falls back to 0 if it is rate limited."""
    req = urllib.request.Request(
        "https://api.github.com/users/%s" % USERNAME,
        headers={"User-Agent": "profile-readme-bot/1.0", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8")).get("public_repos", 0)
    except Exception as exc:            # noqa: BLE001 - the card falls back to the saved number
        print("repo count unavailable: %s" % exc, file=sys.stderr)
        return 0


def fetch_avatar():
    """Save his public avatar at 460px, the largest GitHub serves."""
    url = "https://github.com/%s.png?size=460" % USERNAME
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "raw.png")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "profile-art"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        blob = resp.read()
    if len(blob) < 2000:
        sys.exit("avatar download looks empty, keeping the old one")
    with open(dest, "wb") as fh:
        fh.write(blob)
    print("avatar: %d bytes" % len(blob))


def main():
    fetch_avatar()
    days = parse(fetch_html())
    if not days:
        sys.exit("no calendar cells found: GitHub markup may have changed")

    monthly = {}
    for d in days:
        monthly.setdefault(d["date"][:7], 0)
        monthly[d["date"][:7]] += d["count"]

    current, longest = streaks(days)
    best = max(days, key=lambda d: d["count"])
    active = [d for d in days if d["count"] > 0]

    data = {
        "username": USERNAME,
        "public_repos": public_repos(),
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "range": {"from": days[0]["date"], "to": days[-1]["date"]},
        "total": sum(d["count"] for d in days),
        "active_days": len(active),
        "current_streak": current,
        "longest_streak": longest,
        "busiest": {"date": best["date"], "count": best["count"]},
        "monthly": monthly,
        "extras": extras(os.environ.get("GITHUB_TOKEN")),
        "days": days,
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    print("%s: %d contributions, %d active days, longest streak %d" % (USERNAME, data["total"], len(active), longest))


if __name__ == "__main__":
    main()

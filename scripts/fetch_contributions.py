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
        "days": days,
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    print("%s: %d contributions, %d active days, longest streak %d" % (USERNAME, data["total"], len(active), longest))


if __name__ == "__main__":
    main()

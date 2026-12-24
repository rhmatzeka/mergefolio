#!/usr/bin/env python3
"""Track public contributions across GitHub projects."""
import argparse
from collections import Counter
from datetime import date
from html import escape
import json
from pathlib import Path
import re
import subprocess

QUERY = """
query($term:String!, $after:String) {
  search(query:$term, type:ISSUE, first:100, after:$after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest {
      number title url state mergedAt updatedAt repository { nameWithOwner }
    } }
  }
}
"""


def fetch(user, excluded):
    search = f"is:pr is:public author:{user} -user:{user} sort:updated-desc"
    for repo in excluded:
        search += f" -repo:{repo}"
    args = ["gh", "api", "--hostname", "github.com", "graphql",
            "-f", "query=" + QUERY, "-f", "term=" + search]
    rows = {}
    cursor = []
    while True:
        result = json.loads(subprocess.check_output(args + cursor))["data"]["search"]
        if result["issueCount"] > 1000:
            raise ValueError("GitHub Search exceeded 1,000 results. Narrow with --exclude.")
        for pr in result["nodes"]:
            pr["repo"] = pr.pop("repository")["nameWithOwner"]
            rows[pr["url"]] = pr
        page = result["pageInfo"]
        if not page["hasNextPage"]:
            if len(rows) != result["issueCount"]:
                raise ValueError("Search changed while paging. Please retry.")
            return sorted(rows.values(), key=lambda p: p["mergedAt"] or p["updatedAt"], reverse=True)
        cursor = ["-f", "after=" + page["endCursor"]]


def report(user, rows, goal, web3, excluded, demo=False):
    counts = Counter(p["state"] for p in rows)
    merged = counts["MERGED"]
    items = []
    for p in rows:
        repo = p["repo"]
        tag = repo.lower().split("/")[0] in web3
        stamp = (p["mergedAt"] or p["updatedAt"])[:10]
        owner = escape(repo.split("/")[0])
        state = p["state"]
        badge = '<span class="tag">Web3</span>' if tag else ""
        items.append(f"""<a href="{escape(p['url'])}" data-status="{state}" data-web="{int(tag)}">
  <span class="avatar" aria-hidden="true">{escape(repo[0].upper())}<img loading="lazy" referrerpolicy="no-referrer" alt="" src="https://github.com/{owner}.png?size=80"></span>
  <span class="summary"><strong>{escape(p['title'])}</strong>
    <span class="meta">{escape(repo)} <span>#{p['number']}</span> {badge}</span>
  </span>
  <span class="badge"><svg><use href="#{state}"/></svg>{state.title()}</span>
  <time datetime="{stamp}">{date.fromisoformat(stamp).strftime("%b %d, %Y")}</time>
  <svg class="arrow"><use href="#out"/></svg>
</a>""")
    link = ('<a class="demo" href="./slots.html"><svg><use href="#cube"/></svg>'
            'Web3 demo<svg><use href="#out"/></svg></a>') if demo else ""
    replacements = dict(
        portfolio=('<a class="portfolio" href="https://rahmateka.my.id/" target="_blank" rel="noopener noreferrer"><svg><use href="#briefcase"/></svg>'
                   'Portfolio<svg><use href="#out"/></svg></a>') if user.lower() == "rhmatzeka" else "",
        demo=link, web3=json.dumps(sorted(web3)).replace("<", r"\u003c"), user=user, goal=str(goal), merged=str(merged), opened=str(counts["OPEN"]),
        closed=str(counts["CLOSED"]), total=str(len(rows)), percent=str(min(100, merged * 100 // goal)),
        repos=str(len({p["repo"] for p in rows})), today=date.today().strftime("%b %d, %Y"),
        excluded=escape(", ".join([user+"/*", *excluded])), items="".join(items))
    template = Path(__file__).with_name("report.html").read_text()
    return re.sub(r"@@(\w+)@@", lambda m: replacements[m[1]], template)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user")
    parser.add_argument("--exclude", action="append", default=[], metavar="OWNER/REPO")
    parser.add_argument("--goal", type=int, default=100)
    parser.add_argument("--web3", default="ethereum,foundry-rs,alloy-rs,paradigmxyz,sigp,openzeppelin,solana-foundation,anza-xyz,status-im,btcsuite,hyperledger,wevm,codama-idl,celestiaorg,ipfs")
    parser.add_argument("--html", type=Path)
    parser.add_argument("--demo", action="store_true", help="Link the accompanying slots.html demo")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9-]+", args.user) or args.goal < 1 or any(
        not re.fullmatch(r"[\w.-]+/[\w.-]+", r) for r in args.exclude
    ):
        parser.error("Check login, excluded owner/repo and positive goal.")
    try:
        rows = fetch(args.user, args.exclude)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Could not read public PRs. Check gh auth status. {exc}\n")
    if args.html:
        args.html.write_text(report(args.user, rows, args.goal, set(args.web3.lower().split(",")), args.exclude, args.demo))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    counts = Counter(p["state"] for p in rows)
    print(f"@{args.user}  {counts['MERGED']}/{args.goal} merged · {counts['OPEN']} open · {counts['CLOSED']} closed")
    for p in rows:
        if p["state"] == "OPEN":
            print(p["url"], " ".join(p["title"].split()))


if __name__ == "__main__":
    main()

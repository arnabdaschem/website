#!/usr/bin/env python3
"""Find a tool's Zenodo DOI and write it where it belongs.

  zenodo_doi.py website          add missing "doi" lines to _data/code-tools.yml
  zenodo_doi.py website --check  only report what Zenodo has, change nothing
  zenodo_doi.py tool OWNER/REPO --wait MINUTES
                                 add the DOI to README.md and CITATION.cff

It always uses the "all versions" DOI, so one DOI covers every later release.
A DOI that is already there is never changed. Standard library only.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OWNER = "arnabdaschem"
ORCID = "0000-0002-8722-9056"  # only accept Zenodo records that list this author
API = "https://zenodo.org/api/records"
DOI = re.compile(r"10\.5281/zenodo\.\d+")
TOOLS = Path("_data/code-tools.yml")


class ZenodoDown(Exception):
    """Zenodo answered none of the searches."""


def search(query):
    url = API + "?" + urllib.parse.urlencode({"q": query, "size": 25})
    request = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": f"{OWNER}-website-doi/1.0 (+https://arnabdas.net)",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["hits"]["hits"]


def belongs_to(record, repo):
    """True if the record archives this GitHub repository and lists the author."""
    meta = record.get("metadata", {})
    links = [r.get("identifier", "") for r in meta.get("related_identifiers") or []
             if r.get("relation", "").lower() == "issupplementto"]
    links.append((meta.get("custom") or {}).get("code:codeRepository") or "")
    home = f"https://github.com/{repo}".lower()
    same_repo = any(re.fullmatch(re.escape(home) + r"(\.git)?(/.*)?", link.lower())
                    for link in links)
    same_author = any(ORCID in (c.get("orcid") or "") for c in meta.get("creators") or [])
    return same_repo and same_author


def find_doi(repo):
    """Return the all-versions DOI of OWNER/REPO, or None if Zenodo has none yet."""
    name = repo.split("/")[1]
    queries = [
        f'creators.orcid:"{ORCID}"',
        f'metadata.creators.person_or_org.identifiers.identifier:"{ORCID}"',
        f'"github.com/{repo}"',
        f'"{name}"',
    ]
    answered = False
    for query in queries:
        try:
            hits = search(query)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as error:
            print(f"  search {query}: {error}")
            continue
        answered = True
        found = {r["conceptdoi"] for r in hits if r.get("conceptdoi") and belongs_to(r, repo)}
        print(f"  search {query}: {len(hits)} records, {len(found)} for {repo}")
        if len(found) > 1:
            sys.exit(f"Zenodo has several separate records for {repo}: "
                     f"{', '.join(sorted(found))}. Add the right one by hand.")
        if found:
            doi = found.pop()
            if not DOI.fullmatch(doi):
                sys.exit(f"Unexpected DOI from Zenodo: {doi!r}")
            return doi
    if not answered:
        raise ZenodoDown(f"Zenodo did not answer any search for {repo}")
    return None


def value(block, key):
    match = re.search(rf'^\s+{key}:[ \t]*["\']?([^"\'\n#]+)', block, re.M)
    return match.group(1).strip() if match else None


def update_website(check):
    text = TOOLS.read_text(encoding="utf-8")
    parts = re.split(r"(?m)^(?=- name:)", text)
    down = wrong = False
    for i, block in enumerate(parts[1:], 1):
        repo, have = value(block, "repo"), value(block, "doi")
        if not repo or (have and not check):
            continue
        full = f"{OWNER}/{repo}"
        print(full)
        try:
            doi = find_doi(full)
        except ZenodoDown as error:
            print(f"  {error}")
            down = True
            continue
        print(f"  on the website: {have or 'none'}; on Zenodo: {doi or 'none yet'}")
        if have:
            wrong = wrong or (doi is not None and doi != have)
        elif doi:
            # after the "zip" line if there is one, otherwise after "repo"
            anchor = "zip" if value(block, "zip") else "repo"
            parts[i] = re.sub(rf"(?m)^(\s+){anchor}:.*$",
                              lambda m: f'{m.group(0)}\n{m.group(1)}doi: "{doi}"',
                              block, count=1)
    new = "".join(parts)
    if check:
        print("Check only: nothing was changed.")
    elif new != text:
        TOOLS.write_text(new, encoding="utf-8")
        print(f"Updated {TOOLS}")
    if wrong:
        sys.exit("A DOI on the website differs from the one on Zenodo.")
    if down:
        sys.exit("Zenodo could not be reached. The next run tries again.")


def add_to_citation(text, doi):
    if re.search(r"(?m)^doi:", text):
        return text
    if re.search(r"(?m)^version:", text):
        return re.sub(r"(?m)^version:.*$", lambda m: f"{m.group(0)}\ndoi: {doi}", text, count=1)
    return text.rstrip("\n") + f"\ndoi: {doi}\n"


def add_to_readme(text, repo, doi):
    if DOI.search(text):
        return text
    url = f"https://doi.org/{doi}"
    badge = f"[![DOI](https://zenodo.org/badge/DOI/{doi}.svg)]({url})"
    text = re.sub(r"\A(# .*\n)", lambda m: f"{m.group(1)}\n{badge}\n", text, count=1)
    return re.sub(
        rf"(?m)^(>.*\[Computer software\]\.) https://github\.com/{re.escape(repo)}/?[ \t]*$",
        lambda m: f"{m.group(1)} Zenodo. {url}\n\nThis DOI always points to the newest version.",
        text, count=1)


def update_tool(repo, wait):
    edits = {"README.md": lambda t, d: add_to_readme(t, repo, d), "CITATION.cff": add_to_citation}
    files = {Path(n): f for n, f in edits.items() if Path(n).exists()}
    probe = "10.5281/zenodo.0"
    if all(f(p.read_text(encoding="utf-8"), probe) == p.read_text(encoding="utf-8")
           for p, f in files.items()):
        print("The DOI is already in place.")
        return
    deadline = time.monotonic() + wait * 60
    while True:
        try:
            doi = find_doi(repo)
        except ZenodoDown as error:
            print(f"  {error}")
            doi = None
        if doi:
            break
        if time.monotonic() >= deadline:
            sys.exit(f"No Zenodo DOI for {repo} after {wait} minutes. Check that the repository "
                     "was switched on at zenodo.org (account menu, GitHub) BEFORE the release "
                     "was published. Then use 'Run workflow' to try again.")
        print("  not there yet, trying again in a minute", flush=True)
        time.sleep(60)
    for path, edit in files.items():
        old = path.read_text(encoding="utf-8")
        new = edit(old, doi)
        if new != old:
            path.write_text(new, encoding="utf-8")
            print(f"Added {doi} to {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    site = commands.add_parser("website")
    site.add_argument("--check", action="store_true")
    tool = commands.add_parser("tool")
    tool.add_argument("repo")
    tool.add_argument("--wait", type=float, default=0)
    args = parser.parse_args()
    if args.command == "website":
        update_website(args.check)
    else:
        update_tool(args.repo, args.wait)

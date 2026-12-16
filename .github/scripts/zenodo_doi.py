#!/usr/bin/env python3
"""Keeps citations and the Code page up to date. Standard library only.

  zenodo_doi.py website [--check]   runs in the website repository: finds every
      tool on Zenodo, adds new ones to _data/code-tools.yml and fills in a
      missing "doi" or "zip". --check only reports.
  zenodo_doi.py tool OWNER/REPO [--wait MINUTES]   runs in a tool repository:
      writes CITATION.cff from README.md. With --wait (after a release) it
      also waits for the Zenodo DOI and adds it to both files.

It always uses the "all versions" DOI, so one DOI covers every later release.
Text written by hand is never replaced.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OWNER = "arnabdaschem"
FAMILY, GIVEN, SHORT = "Das", "Arnab", "Das, A."
ORCID = "0000-0002-8722-9056"  # only accept Zenodo records that list this author
AFFILIATION = "Department of Chemistry, University of Massachusetts Amherst"
CODE_PAGE = "https://arnabdas.net/code/"
DOI = re.compile(r"10\.5281/zenodo\.\d+")
TOOLS = Path("_data/code-tools.yml")
CITATION = Path("CITATION.cff")
MARKER = "# Written automatically from README.md. To edit this file by hand, delete this line first."


class Unreachable(Exception):
    """Zenodo or GitHub did not answer."""


def get(url, headers=None):
    request = urllib.request.Request(url, headers={
        "User-Agent": f"{OWNER}-website-doi/2.0 (+https://arnabdas.net)", **(headers or {})})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            problem = error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            problem = error
        time.sleep(5 * attempt)
    raise Unreachable(f"{urllib.parse.urlsplit(url).netloc}: {problem}")


def github(path, raw=False):
    headers = {"Accept": "application/vnd.github.raw+json" if raw
               else "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    body = get("https://api.github.com/repos/" + path, headers)
    return body if raw or body is None else json.loads(body)


# ---------------------------------------------------------------- Zenodo

def zenodo_tools():
    """{repository name in lower case: (name, {all-versions DOIs})} for this author."""
    found = {}
    for page in range(1, 41):
        query = urllib.parse.urlencode({"q": f'creators.orcid:"{ORCID}"', "size": 25, "page": page})
        body = get("https://zenodo.org/api/records?" + query, {"Accept": "application/json"})
        hits = json.loads(body or "{}").get("hits", {}).get("hits", [])
        for record in hits:
            meta, doi = record.get("metadata", {}), record.get("conceptdoi") or ""
            if not DOI.fullmatch(doi):
                continue
            if not any(ORCID in (c.get("orcid") or "") for c in meta.get("creators") or []):
                continue
            links = [r.get("identifier") or "" for r in meta.get("related_identifiers") or []
                     if (r.get("relation") or "").lower() == "issupplementto"]
            links.append((meta.get("custom") or {}).get("code:codeRepository") or "")
            names = {re.sub(r"\.git$", "", m.group(1)) for m in (re.match(
                rf"https://github\.com/{OWNER}/([\w.-]+)(?:/|$)", link, re.I) for link in links) if m}
            for name in names:
                found.setdefault(name.lower(), (name, set()))[1].add(doi)
        if len(hits) < 25:
            break
    return found


def one_doi(tools, name):
    dois = tools.get(name.lower(), (name, set()))[1]
    if len(dois) > 1:
        print(f"::warning::Zenodo has several separate records for {name}: "
              f"{', '.join(sorted(dois))}. Add the right one by hand.")
        return None
    return next(iter(dois), None)


# ---------------------------------------------------------------- README

def plain(text):
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)          # pictures
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)      # links: keep the words
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    return re.sub(r"\s+", " ", text).strip()


def read_readme(text):
    """Return (heading, first real paragraph, line number of the heading)."""
    heading, where, paragraph, fenced = "", None, [], False
    for number, line in enumerate(text.splitlines()):
        line = line.rstrip()
        if re.match(r"\s*(```|~~~)", line):
            fenced = not fenced
            if paragraph:
                break
            continue
        if fenced:
            continue
        top = re.match(r"#\s+(.+?)\s*#*$", line) or re.match(r"<h1[^>]*>(.+?)</h1>", line, re.I)
        if top and where is None and not paragraph:
            heading, where = plain(re.sub(r"<[^>]+>", "", top.group(1))).replace("`", ""), number
            continue
        usable = plain(line) and not re.match(r"\s*([#>|<]|[-*+]\s|\d+[.)]\s|[-=*_]{3,}\s*$)", line)
        if usable:
            paragraph.append(line.strip())
        elif paragraph:
            break
    return heading, plain(" ".join(paragraph)), where


def shorten(text, limit):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = max(cut.rfind(mark) for mark in (". ", "! ", "? "))
    return cut[:stop + 1] if stop > 60 else cut.rsplit(" ", 1)[0] + " ..."


def full_title(heading, about, name):
    heading, about = heading or name, plain(about or "").rstrip(".")
    return heading if ":" in heading or " " in heading or not about else f"{heading}: {about}"


# ---------------------------------------------------------------- tool repository

def field(text, key):
    match = re.search(rf"(?m)^{key}:[ \t]*(.+?)[ \t]*$", text)
    if not match:
        return ""
    value = match.group(1)
    if value.startswith('"'):
        try:
            return json.loads(value)
        except ValueError:
            pass
    return "" if value in (">", ">-", "|", "|-") else value.strip("\"'")


def citation(repo, info, readme, old, version, date, doi):
    """The text of CITATION.cff. A file without the marker keeps its own words."""
    if old and MARKER not in old:
        for key, value in (("version", version), ("date-released", date)):
            if value:
                old = re.sub(rf"(?m)^{key}:.*$", lambda m: f"{key}: {value}", old, count=1)
        if doi and not re.search(r"(?m)^doi:", old):
            old = old.rstrip("\n") + f"\ndoi: {doi}\n"
        return old
    heading, summary, _ = read_readme(readme)
    title = full_title(heading, info.get("description"), repo.split("/")[1])
    license_id = (info.get("license") or {}).get("spdx_id") or ""
    if license_id in ("", "NOASSERTION") and any(
            "permission is hereby granted, free of charge" in " ".join(
                p.read_text(encoding="utf-8", errors="replace").lower().split())
            for p in Path(".").iterdir() if p.is_file() and p.name.lower().startswith("license")):
        license_id = "MIT"  # GitHub can need a moment to recognise a new license file
    version = version or field(old, "version")
    date = date or field(old, "date-released") or time.strftime("%Y-%m-%d", time.gmtime())
    doi = field(old, "doi") or doi
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    lines = [
        MARKER,
        "cff-version: 1.2.0",
        'message: "If you use this software in your research, please cite it as below."',
        "type: software",
        f"title: {quote(title)}",
        f"abstract: {quote(shorten(summary or title, 1500))}",
        "authors:",
        f"  - family-names: {FAMILY}",
        f"    given-names: {GIVEN}",
        f'    orcid: "https://orcid.org/{ORCID}"',
        f"    affiliation: {quote(AFFILIATION)}",
    ]
    lines += [f"version: {quote(version)}"] if version else []
    lines += [f"doi: {doi}"] if doi else []
    lines += [f"date-released: {date}"]
    lines += [f"license: {license_id}"] if license_id not in ("", "NOASSERTION") else []
    lines += [f'repository-code: "https://github.com/{repo}"', f'url: "{CODE_PAGE}"']
    if info.get("topics"):
        lines += ["keywords:"] + [f"  - {quote(topic)}" for topic in info["topics"]]
    return "\n".join(lines) + "\n"


def readme_with_doi(text, repo, title, version, year, doi):
    if version:
        text = re.sub(r"\(Version [^)\n]+\) \[Computer software\]",
                      lambda m: f"(Version {version}) [Computer software]", text)
    if DOI.search(text):
        return text
    url = f"https://doi.org/{doi}"
    where = read_readme(text)[2]
    lines = text.splitlines(keepends=True)
    lines.insert(0 if where is None else where + 1,
                 f"\n[![DOI](https://zenodo.org/badge/DOI/{doi}.svg)]({url})\n"
                 + ("\n" if where is None else ""))
    text = "".join(lines)
    text, changed = re.subn(
        rf"(?m)^(>.*\[Computer software\]\.) https://github\.com/{re.escape(repo)}/?[ \t]*$",
        lambda m: f"{m.group(1)} Zenodo. {url}\n\nThis DOI always points to the newest version.",
        text, count=1)
    if not changed and not re.search(r"(?im)^#+ .*\b(cite|citing|citation)", text):
        text = text.rstrip("\n") + (
            f"\n\n## How to cite\n\n> {SHORT} ({year}). *{title}* [Computer software]. "
            f"Zenodo. {url}\n\nThis DOI always points to the newest version.\n")
    return text


def update_tool(repo, wait):
    def readme_path():
        return next((p for p in sorted(Path(".").iterdir()) if p.name.lower() == "readme.md"), None)

    if not readme_path():
        print("No README.md yet, so there is nothing to do.")
        return
    info = github(repo) or {}
    if info.get("is_template"):
        print("This is the template repository, so there is nothing to do.")
        return
    version = date = doi = None
    if wait is not None:
        release = github(f"{repo}/releases/latest")
        if not release:
            print("No release yet, so only CITATION.cff is checked.")
        else:
            version, date = re.sub(r"^v(?=\d)", "", release["tag_name"]), release["published_at"][:10]
            deadline = time.monotonic() + wait * 60
            while not doi:
                try:
                    doi = one_doi(zenodo_tools(), repo.split("/")[1])
                except Unreachable as error:
                    print(f"  {error}")
                if doi:
                    break
                if time.monotonic() >= deadline:
                    sys.exit(f"::error::No Zenodo DOI for {repo} after {wait:g} minutes. Most likely "
                             "the Zenodo switch for this repository was off when the release was "
                             "published. Turn it on at zenodo.org (account menu, GitHub), then "
                             "publish a new release with the next number, such as v1.0.1.")
                print("  no DOI yet, trying again in a minute", flush=True)
                time.sleep(60)
            print(f"Zenodo DOI: {doi}")
            subprocess.run(["git", "pull", "--ff-only", "--quiet"], check=True)
    path = readme_path()
    readme = path.read_text(encoding="utf-8")
    old = CITATION.read_text(encoding="utf-8") if CITATION.exists() else ""
    new = citation(repo, info, readme, old, version, date, doi)
    if new != old:
        CITATION.write_text(new, encoding="utf-8")
        print("Updated CITATION.cff")
    if doi:
        title = field(new, "title") or repo.split("/")[1]
        changed = readme_with_doi(readme, repo, title, version, date[:4], doi)
        if changed != readme:
            path.write_text(changed, encoding="utf-8")
            print(f"Updated {path}")


# ---------------------------------------------------------------- website

def value(block, key):
    match = re.search(rf'^\s+{key}:[ \t]*["\']?([^"\'\n#]+)', block, re.M)
    return match.group(1).strip() if match else None


def zip_name(releases):
    return next((asset["name"] for release in releases or [] if not release["draft"]
                 for asset in release["assets"] if asset["name"].lower().endswith(".zip")), None)


def new_block(name, doi):
    """The Code page entry of a tool, made from its repository."""
    repo = f"{OWNER}/{name}"
    info = github(repo)
    if not info or info["private"]:
        return None
    heading, summary, _ = read_readme(github(f"{repo}/readme", raw=True) or "")
    title = (field(github(f"{repo}/contents/CITATION.cff", raw=True) or "", "title")
             or full_title(heading, info["description"], name))
    releases = github(f"{repo}/releases?per_page=100") or []
    sizes = github(f"{repo}/languages") or {}
    languages = [k for k, size in sizes.items() if size >= 0.05 * sum(sizes.values())][:3]
    short = title.split(":")[0].strip()
    license_id = (info.get("license") or {}).get("spdx_id") or ""
    published = [r["published_at"] for r in releases if r["published_at"]]
    entry = {
        "name": short if len(short) <= 40 else name,
        "section": "Gaussian tools" if "gaussian" in f"{name} {title}".lower() else "Other tools",
        "languages": " and ".join(filter(None, [", ".join(languages[:-1]), *languages[-1:]])) or "Script",
        "license": license_id if license_id not in ("", "NOASSERTION") else "See repository",
        "description": shorten(summary or info["description"] or title, 400),
        "repo": name,
        "zip": zip_name(releases),
        "doi": doi,
        "title": title,
        "year": min(published)[:4] if published else time.strftime("%Y"),
    }
    lines = [f"  {key}: {json.dumps(text, ensure_ascii=False)}" for key, text in entry.items() if text]
    return "-" + lines[0][1:] + "\n" + "\n".join(lines[1:]) + "\n"


def update_website(check):
    text = TOOLS.read_text(encoding="utf-8")
    tools = zenodo_tools()
    print(f"Zenodo lists {len(tools)} tool(s): {', '.join(n for n, _ in tools.values())}")
    parts = re.split(r"(?m)^(?=- name:)", text)
    for i, block in enumerate(parts[1:], 1):
        repo = value(block, "repo")
        if not repo:
            continue
        doi, have = one_doi(tools, repo), value(block, "doi")
        print(f"{repo}: website {have or 'none'}, Zenodo {doi or 'none yet'}")
        if have and doi and have != doi:
            print(f"::warning::{repo}: the website has {have}, the all-versions DOI is {doi}.")
        # a missing zip goes after "repo", a missing doi after "zip"
        if not value(block, "zip"):
            name = zip_name(github(f"{OWNER}/{repo}/releases?per_page=100"))
            if name:
                block = re.sub(r"(?m)^(\s+)repo:.*$",
                               lambda m: f"{m.group(0)}\n{m.group(1)}zip: {json.dumps(name)}", block, count=1)
        if doi and not have:
            anchor = "zip" if value(block, "zip") else "repo"
            block = re.sub(rf"(?m)^(\s+){anchor}:.*$",
                           lambda m: f'{m.group(0)}\n{m.group(1)}doi: "{doi}"', block, count=1)
        parts[i] = block
    new = "".join(parts)
    for name, _ in sorted(tools.values()):
        # an entry with "#" in front of its lines is hidden on purpose: leave it out
        if re.search(rf'(?im)^[#\s-]*repo:\s*["\']?{re.escape(name)}["\']?\s*$', text):
            continue
        doi = one_doi(tools, name)
        block = doi and new_block(name, doi)
        if block:
            print(f"New tool: {name}\n{block}")
            new = new.rstrip("\n") + "\n\n" + block
    if check:
        print("Check only: nothing was changed.")
    elif new != text:
        TOOLS.write_text(new, encoding="utf-8")
        print(f"Updated {TOOLS}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    site = commands.add_parser("website")
    site.add_argument("--check", action="store_true")
    tool = commands.add_parser("tool")
    tool.add_argument("repo")
    tool.add_argument("--wait", type=float)
    args = parser.parse_args()
    try:
        if args.command == "website":
            update_website(args.check)
        else:
            update_tool(args.repo, args.wait)
    except Unreachable as error:
        sys.exit(f"::error::Could not reach {error}. The next run tries again.")

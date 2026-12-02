"""Find how to pull a company's postings straight from its careers page.

Per company, in order: (1) fingerprint a known careers URL: its address, its HTML, the page behind
its "Search jobs" link, and for a page built by JavaScript one headless render of it; (2) probe the
public board APIs with slug variants of the name (accepted only when the board plainly belongs to
that company); (3) ask Claude, with web tools and the career-page-discovery skill, for the careers
URL, ATS board and search URL of whatever is still unresolved. Every route is validated by pulling
its job list.

Every route keeps the company's own careers page (`careers_url`) next to the ATS board
(`board_url`), so results can always link a person straight to the company. Routes found without a
careers page get one looked up once (`careers_url_checked`)."""

import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit

from resume_taylor.config import CAREER_DISCOVERY_SKILL_PATH
from resume_taylor.pipeline.prompts import load_skill
from resume_taylor.pipeline.runtime import warn

from . import claude
from . import render as rendering
from .connectors import EMPTY_OK, connector_for, workday
from .normalize import norm_company
from .routes import RouteBook, is_company_page, known_route

_PATTERNS = [
    ("greenhouse", re.compile(r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)", re.I)),
    ("greenhouse", re.compile(r"boards-api\.greenhouse\.io/v1/boards/([A-Za-z0-9_-]+)", re.I)),
    ("lever", re.compile(r"jobs\.(?:eu\.)?lever\.co/([A-Za-z0-9_-]+)", re.I)),
    ("ashby", re.compile(r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)", re.I)),
    ("smartrecruiters", re.compile(r"(?:careers|jobs)\.smartrecruiters\.com/([A-Za-z0-9_-]+)", re.I)),
    ("workable", re.compile(r"apply\.workable\.com/([A-Za-z0-9_-]+)", re.I)),
    ("recruitee", re.compile(r"([A-Za-z0-9-]+)\.recruitee\.com", re.I)),
    ("bamboohr", re.compile(r"([A-Za-z0-9-]+)\.bamboohr\.com/(?:careers|jobs)", re.I)),
    ("breezy", re.compile(r"([A-Za-z0-9-]+)\.breezy\.hr", re.I)),
    ("rippling", re.compile(r"ats\.rippling\.com/(?:api/v2/board/)?([A-Za-z0-9_-]+)", re.I)),
]
_TEAMTAILOR = re.compile(r"([A-Za-z0-9-]+\.teamtailor\.com)", re.I)
_WORKDAY = re.compile(
    r"([A-Za-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com/(?:[a-z]{2}(?:-[A-Z]{2})?/)?([A-Za-z0-9_-]+)", re.I
)
_WORKDAY_SITE = re.compile(
    r"(wd\d+)\.myworkdaysite\.com/(?:[a-z]{2}(?:-[A-Za-z]{2})?/)?recruiting/([A-Za-z0-9_-]+)/([A-Za-z0-9_-]+)", re.I
)
_EIGHTFOLD = re.compile(r"([A-Za-z0-9-]+\.eightfold\.ai)", re.I)
_RESERVED = {"embed", "v1", "api", "jobs", "careers", "en", "wday", "www", "app", "help", "assets", "cdn", "static",
             "recruiting"}


def fingerprint(text: str) -> dict | None:
    """A route from any URL or HTML that mentions a known ATS, else None."""
    if not text:
        return None
    for m in _WORKDAY.finditer(text):  # keep looking past a reserved first match
        tenant, wd, site = m.groups()
        if site.lower() not in _RESERVED:
            return {"ats": "workday", "host": f"{tenant}.{wd}.myworkdayjobs.com", "tenant": tenant, "site": site}
    for m in _WORKDAY_SITE.finditer(text):
        wd, tenant, site = m.groups()
        return {"ats": "workday", "host": f"{wd}.myworkdaysite.com", "tenant": tenant, "site": site, "recruiting": True}
    for ats, pat in _PATTERNS:
        for m in pat.finditer(text):
            token = m.group(1)
            if token.lower() not in _RESERVED:
                return {"ats": ats, "token": token}
    m = _TEAMTAILOR.search(text)
    if m and m.group(1).split(".")[0].lower() not in _RESERVED:
        return {"ats": "teamtailor", "host": m.group(1).lower()}
    m = _EIGHTFOLD.search(text)
    if m:
        dom = parse_qs(urlsplit(text).query).get("domain") or re.findall(r"domain=([A-Za-z0-9.-]+)", text)
        if dom:
            return {"ats": "eightfold", "host": m.group(1), "domain": dom[0]}
    return None


_SUFFIX = re.compile(r"\b(inc|llc|ltd|corp|corporation|co|company|plc|gmbh|group|holdings|the)\b\.?", re.I)


def slug_variants(name: str) -> list[str]:
    base = _SUFFIX.sub(" ", name.lower())
    words = re.findall(r"[a-z0-9]+", base)
    if not words:
        return []
    out = ["".join(words), "-".join(words)]
    if len(words) > 1:
        out.append(words[0])
    seen, uniq = set(), []
    for s in out:
        if s and s not in seen:
            seen.add(s)
            uniq.append(s)
    return uniq


def _name_matches(board_name: str, company: str, strict: bool = False) -> bool:
    a, b = norm_company(board_name), norm_company(company)
    if not (a and b):
        return False
    return a == b or (not strict and min(len(a), len(b)) >= 5 and (a in b or b in a))


def probe(client, company: str) -> tuple[dict, int] | None:
    """Try the public board APIs under slug variants. Returns (route, job_count) or None."""
    from .connectors import ashby, lever

    words = re.findall(r"[a-z0-9]+", _SUFFIX.sub(" ", company.lower()))
    for slug in slug_variants(company)[:3]:
        exact = slug in ("".join(words), "-".join(words))
        strict = not exact  # the first word alone ("johnson") must be the whole name of the board
        info = client.get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}")
        if info and _name_matches(info.get("name", ""), company, strict):
            return {"ats": "greenhouse", "token": slug}, -1
        info = client.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
        if info and _name_matches(info.get("name", ""), company, strict):
            return {"ats": "workable", "token": slug}, -1
        sr = client.get_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings", params={"limit": 1})
        if sr and sr.get("content") and _name_matches((sr["content"][0].get("company") or {}).get("name", ""), company, strict):
            return {"ats": "smartrecruiters", "token": slug}, -1
        rc = client.get_json(f"https://{slug}.recruitee.com/api/offers/")
        if rc and rc.get("offers") and _name_matches(rc["offers"][0].get("company_name", ""), company, strict):
            return {"ats": "recruitee", "token": slug}, -1
        if exact:  # these two APIs do not name the company, so only trust the unambiguous slug
            for mod, ats in ((lever, "lever"), (ashby, "ashby")):
                if client.get_json(mod.API.format(token=slug), params={"mode": "json"} if ats == "lever" else None):
                    return {"ats": ats, "token": slug}, -1
    return None


# Workday tenants live on a numbered host (tenant.wd5.myworkdayjobs.com). A question to a tenant that
# exists with a site name that does not answers 404 "Job_Posting_Site_ID"; a tenant that does not exist
# on that host answers 422. That makes probing cheap: one request per host, then the site names.
WORKDAY_HOSTS = ("wd1", "wd5", "wd3", "wd12", "wd103", "wd501", "wd502", "wd115", "wd105", "wd108", "wd10")
_PROBE_PAYLOAD = {"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""}


def _workday_sites(tenant: str, words: list[str]) -> list[str]:
    cap = "".join(w.capitalize() for w in words) or tenant.capitalize()
    sites = ["Careers", "External", f"{cap}Careers", f"{cap}_Careers", f"{tenant}careers", cap, tenant.upper(),
             "SearchJobs", f"{cap}_External", "External_Career_Site", "ExternalCareerSite", "Global"]
    seen: set[str] = set()
    return [s for s in sites if not (s in seen or seen.add(s))]


def probe_workday(client, company: str) -> tuple[dict, int] | None:
    """A Workday career site for the company by trying its name as the tenant on each Workday host.
    Accepted only when the site lists openings, so the name alone never decides. (route, total) or None."""
    words = re.findall(r"[a-z0-9]+", _SUFFIX.sub(" ", company.lower()))
    for tenant in dict.fromkeys(["".join(words), words[0] if words else ""]):
        if not tenant:
            continue
        for wd in WORKDAY_HOSTS:
            host = f"{tenant}.{wd}.myworkdayjobs.com"
            exists = False
            for site in _workday_sites(tenant, words):
                status, body = client.post_status(f"https://{host}/wday/cxs/{tenant}/{site}/jobs", _PROBE_PAYLOAD)
                if status == 200 and isinstance(body, dict) and (body.get("total") or 0) > 0:
                    return {"ats": "workday", "host": host, "tenant": tenant, "site": site}, int(body["total"])
                if status == 404 and "Job_Posting_Site_ID" in str((body or {}).get("message", "")):
                    exists = True  # the tenant is here: keep trying site names
                    continue
                if not exists:
                    break  # not a tenant on this host (422) or unreachable: next host
    return None


def validate(client, route: dict, company: str) -> int | None:
    """Number of postings the route returns, or None if it returns nothing usable. A Workday board
    reports its real total; 0 there means the board answered and is empty."""
    conn = connector_for(route)
    if not conn:
        return None
    try:
        if route["ats"] == "workday":
            total = workday.board_total(client, route)
            if total is not None:
                return total
        jobs = conn.list_jobs(client, route, company, [""] if route["ats"] in ("workday", "eightfold") else [])
    except (KeyError, ValueError, TypeError):
        return None
    return len(jobs) if jobs or route["ats"] in EMPTY_OK else None


def _fingerprint_page(url: str, html: str, links: list[str]) -> dict | None:
    route = fingerprint(html or "") or fingerprint(" ".join(links))
    if not route and "teamtailor-cdn" in (html or ""):  # a Teamtailor site on the company's own domain
        route = {"ats": "teamtailor", "host": urlsplit(url).netloc.lower()}
    return route


def fingerprint_careers_page(client, careers_url: str) -> dict | None:
    """The ATS behind a careers page: its URL, its HTML, the page its 'Search jobs' link opens, and,
    when the page is built by JavaScript, the same checks on one headless render."""
    route = fingerprint(careers_url)
    if route or not client.allowed_by_robots(careers_url):
        return route
    html = client.get_text(careers_url, robots=True) or ""
    anchors = rendering.static_anchors(html, careers_url)
    route = _fingerprint_page(careers_url, html, [h for h, _ in anchors])
    for link in ([] if route else rendering.job_search_links(anchors)):
        route = fingerprint(link) or (_fingerprint_page(link, client.get_text(link, robots=True) or "", [])
                                      if client.allowed_by_robots(link) else None)
        if route:
            return route
    if route:
        return route
    page = rendering.render(careers_url)
    if not page:
        return None
    route = _fingerprint_page(page.url, page.html, [h for h, _ in page.anchors] + page.frames)
    for link in ([] if route else rendering.job_search_links(page.anchors)):
        route = fingerprint(link)
        if not route and client.allowed_by_robots(link):
            inner = rendering.render(link)
            route = _fingerprint_page(link, inner.html, [h for h, _ in inner.anchors] + inner.frames) if inner else None
        if route:
            break
    return route


def _resolve_deterministic(client, company: str, careers_url: str) -> tuple[dict, str] | None:
    if careers_url:
        route = fingerprint_careers_page(client, careers_url)
        if route:
            return route, "fingerprint"
    found = probe(client, company)
    if found:
        return found[0], "probe"
    return None


def discover_routes(client, book: RouteBook, companies: list[dict], *, force: bool = False,
                    model: str | None = None, effort: str | None = None, progress=print) -> dict[str, dict]:
    """companies: [{name, careers_url?}]. Fills `book`; returns {name: route record}."""
    results: dict[str, dict] = {}
    todo = []
    backfill: list[dict] = []
    for c in companies:
        existing = book.usable(c["name"])
        if existing and not force and not (c.get("careers_url") and existing.get("careers_url") != c["careers_url"]):
            results[c["name"]] = existing
            if not existing.get("careers_url") and not existing.get("careers_url_checked"):
                backfill.append(c)
        elif not force and not c.get("careers_url") and (failed := book.recent_failure(c["name"])):
            results[c["name"]] = failed  # looked for recently and found nothing; retry in a few days
        else:
            todo.append(c)

    empty_found: dict[str, dict] = {}  # name -> a working board that lists nothing right now

    def work(c):
        """(route, method, count) for the best deterministic answer: a verified seed, then the careers
        page / board-name probe, then a Workday tenant probe. A board that lists nothing never beats one
        that lists openings, so an empty name-matched account cannot hide the company's real site."""
        name = c["name"]
        seed = known_route(name)
        if seed:
            count = validate(client, seed, name)
            if count:
                return c, (seed, "seed", count)
        outcome = None
        found = _resolve_deterministic(client, name, c.get("careers_url", ""))
        if found:
            route, method = found
            count = validate(client, route, name)
            outcome = (route, method, count)
            if count:
                return c, outcome
        wd = probe_workday(client, name)
        if wd:
            return c, (wd[0], "probe", wd[1])
        return c, outcome

    pending = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for c, found in pool.map(work, todo):
            if found and found[2]:
                route, method, count = found
                results[c["name"]] = book.set(c["name"], {**route, "careers_url": c.get("careers_url", "")}, method=method, job_count=count)
                progress(f"{c['name']}: {route['ats']}, {count} postings")
                if not c.get("careers_url"):
                    backfill.append(c)
            else:
                # A board that exists but lists nothing is not an answer: look for the company's own
                # site next, and only fall back to "no openings" when everything is empty.
                if found and found[2] == 0:
                    # A board that was only matched by the company's name (never reached from its own
                    # site) and lists nothing is probably someone else's placeholder: say so.
                    empty_found[c["name"]] = {**found[0], "careers_url": c.get("careers_url", ""),
                                              **({"unconfirmed": True} if found[1] == "probe" else {})}
                pending.append(c)

    # Claude, with web tools, for what the deterministic steps could not place, plus the careers
    # page of companies whose job board was found without one.
    todo_claude = [(c, False) for c in pending] + [(c, True) for c in backfill]
    if todo_claude:
        rules = load_skill(CAREER_DISCOVERY_SKILL_PATH)
        for i in range(0, len(todo_claude), 10):
            batch = todo_claude[i:i + 10]
            listing = "\n".join(f"- {c['name']}" + (f" (careers page: {c['careers_url']})" if c.get("careers_url") else "")
                                + (f" (job board already known: {results[c['name']].get('board_url', '')})" if only else "")
                                for c, only in batch)
            reply = claude.ask(
                rules + "\n\nTask: DISCOVER. Reply with JSON only: {\"companies\": [{\"name\": str, \"careers_url\": str, "
                "\"ats_url\": str, \"search_url\": str, \"notes\": str}]}.",
                f"Find the official careers page and applicant-tracking board for each company:\n{listing}",
                tools=claude.WEB_TOOLS, model=model, effort=effort, label="Career-page discovery",
            )
            by_name = {norm_company(x.get("name", "")): x for x in (reply or {}).get("companies", []) if isinstance(x, dict)}
            for c, only in batch:
                hit = by_name.get(norm_company(c["name"]), {})
                found_url = str(hit.get("careers_url") or "").strip()
                found_url = found_url if is_company_page(found_url) else ""
                search = _search_template(str(hit.get("search_url") or ""), found_url or c.get("careers_url", ""))
                if only:  # the board is known; keep only the careers page (and its search link) Claude found
                    rec = results[c["name"]]
                    rec.update({"careers_url": found_url or rec.get("careers_url", ""), "careers_url_checked": True})
                    if search:
                        rec["search_url"] = search
                    continue
                url = c.get("careers_url") or found_url
                route = fingerprint(hit.get("ats_url", "")) or (fingerprint_careers_page(client, url) if url else None)
                method = "claude"
                if route:
                    count = validate(client, route, c["name"])
                    if count:
                        extra = {"careers_url": url, **({"search_url": search} if search else {})}
                        results[c["name"]] = book.set(c["name"], {**route, **extra}, method=method, job_count=count)
                        progress(f"{c['name']}: {route['ats']}, {count} postings")
                        continue
                    if count == 0:
                        empty_found.setdefault(c["name"], {**route, "careers_url": url})
                if url:
                    route = {"ats": "careers_page", "careers_url": url, **({"search_url": search} if search else {})}
                    count = validate(client, route, c["name"])
                    if count:
                        results[c["name"]] = book.set(c["name"], route, method="claude", job_count=count,
                                                      note="Read from the page itself; fewer fields than an ATS feed.")
                        progress(f"{c['name']}: careers page, {count} postings")
                        continue
                if c["name"] in empty_found:
                    keep = {**empty_found[c["name"]], "careers_url": url or empty_found[c["name"]].get("careers_url", ""),
                            "careers_url_checked": True, **({"search_url": search} if search else {})}
                    unconfirmed = bool(keep.get("unconfirmed"))
                    results[c["name"]] = book.set(
                        c["name"], keep, method="claude", job_count=0, status="empty",
                        note=("A board with this company's name lists nothing, and its real careers site could not be read. "
                              "Add its careers URL if you know it." if unconfirmed
                              else "Career site found, but it lists no openings right now."))
                    progress(f"{c['name']}: {keep['ats']}, no openings right now")
                    continue
                results[c["name"]] = book.set(c["name"], {"ats": "", "careers_url": url}, method="none", job_count=None,
                                              status="failed", note=hit.get("notes") or "No careers page found.")
                warn(f"No postings route found for {c['name']}.")
    book.save()
    return results


def _search_template(template: str, careers_url: str) -> str:
    """A careers-site search URL with {q}, kept only when it is on the company's own site."""
    t = template.strip()
    if "{q}" not in t or not is_company_page(t) or not careers_url:
        return ""
    return t if rendering.site_of(t) == rendering.site_of(careers_url) else ""

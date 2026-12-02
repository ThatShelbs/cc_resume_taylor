"""`python -m resume_taylor.search.check "Novartis"`: explain what a search would see at one company.

For when a company shows "No openings" and you know it should not: this finds the company's job board
the way a search does (saved route, shipped seed, careers page, name probe, Workday tenant probe),
reads it live, and prints the board's own opening count, how many titles match your roles, a few
titles that were set aside as not your role, and whether the site could be read at all. It changes nothing
(no Claude call, nothing saved)."""

import argparse
import json
from pathlib import Path

from .connectors import connector_for
from .discovery import _resolve_deterministic, probe_workday, validate
from .http import Client
from .prefs import load_prefs
from .relevance import RoleFamily
from .routes import RouteBook, known_route
from .run import _trouble_text


def find_route(client, book: RouteBook, company: str, careers_url: str = "") -> tuple[dict | None, str]:
    """(route, where it came from). Never asks Claude, never writes anything."""
    saved = book.get(company)
    if saved and saved.get("status") == "resolved" and (saved.get("job_count") or saved.get("method") != "probe"):
        return saved, "saved route"
    seed = known_route(company)
    if seed and validate(client, seed, company):
        return seed, "shipped seed"
    found = _resolve_deterministic(client, company, careers_url)
    if found and validate(client, found[0], company):
        return found[0], found[1]
    wd = probe_workday(client, company)
    if wd:
        return wd[0], "workday probe"
    return (found[0] if found else saved), ("name probe, lists nothing" if found else "none")


def check_company(client, book: RouteBook, company: str, family: RoleFamily, careers_url: str = "") -> dict:
    route, where = find_route(client, book, company, careers_url)
    out: dict = {"company": company, "route_from": where, "route": route, "listed": 0, "on_role": [], "off_role": [],
                 "board_total": None, "trouble": "", "verdict": ""}
    conn = connector_for(route)
    if not route or not conn:
        out["verdict"] = "No job board found. Add the company's careers URL in the Companies list."
        return out
    with client.watch() as w:
        jobs = conn.list_jobs(client, route, company, family.search_terms())
    on_role, off = family.split(jobs)
    out.update(listed=len(jobs), on_role=[(p["title"], ", ".join(p.get("locations") or [])) for p in on_role],
               off_role=family.off_role_titles(jobs, 8), board_total=w["info"].get("board_total"),
               trouble=_trouble_text(w["trouble"]))
    if out["trouble"] and not jobs:
        out["verdict"] = f"Could not read the board: {out['trouble']}."
    elif out["board_total"] == 0:
        out["verdict"] = "The board answered and lists no openings."
    elif not jobs:
        out["verdict"] = f"The board lists {out['board_total'] if out['board_total'] is not None else 'some'} openings but none matched your search words."
    elif not on_role:
        out["verdict"] = f"{len(jobs)} listings, none match your role titles (see the set-aside examples)."
    else:
        out["verdict"] = f"{len(on_role)} of {len(jobs)} listings match your role titles."
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Explain what a job search sees at one company.")
    ap.add_argument("company")
    ap.add_argument("--careers-url", default="")
    ap.add_argument("--prefs", help="preferences.json (default: the app's)")
    ap.add_argument("--routes", help="company_routes.json (default: the app's)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not (args.prefs and args.routes):
        from resume_taylor.api.storage.paths import default_data_root

        root = Path(default_data_root()) / "job_search"
        args.prefs = args.prefs or str(root / "preferences.json")
        args.routes = args.routes or str(root / "company_routes.json")
    prefs = load_prefs(args.prefs)
    family = RoleFamily.from_prefs(prefs)
    client = Client()
    res = check_company(client, RouteBook(args.routes), args.company, family, args.careers_url)
    if args.json:
        print(json.dumps(res, indent=2, default=str))
        return 0
    r = res["route"] or {}
    print(f"{res['company']}: {res['verdict']}")
    print(f"  Board: {r.get('ats', 'none')} ({res['route_from']}) {r.get('host', '') or r.get('token', '')}")
    print(f"  Board's own count: {res['board_total'] if res['board_total'] is not None else 'unknown'}; "
          f"listed by your search words: {res['listed']}")
    print(f"  Your role words: {', '.join(family.search_terms()) or '(none set)'}")
    for title, where in res["on_role"][:15]:
        print(f"  + {title}  [{where}]")
    for title in res["off_role"]:
        print(f"  - set aside: {title}")
    if res["trouble"]:
        print(f"  Trouble reading: {res['trouble']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

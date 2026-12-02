"""Why big companies showed 'No openings right now': name-matched empty boards beating the real Workday
site, throttled sites read as empty, frozen/capped counts, an all-words role gate, and location parsing.
Offline: payloads follow the shapes the live Workday and Workable endpoints return."""

import json
from datetime import datetime, timedelta, timezone

import httpx

from resume_taylor.search import check, discovery, filters, geo, normalize, run
from resume_taylor.search import claude as claude_mod
from resume_taylor.search.connectors import workday
from resume_taylor.search.http import Client
from resume_taylor.search.prefs import Preferences
from resume_taylor.search.relevance import RoleFamily
from resume_taylor.search.routes import RouteBook, known_route

NOW = datetime(2026, 11, 16, tzinfo=timezone.utc)


def make_client(handler):
    return Client(transport=httpx.MockTransport(handler), sleep=lambda s: None)


def workday_world(titles, *, host="zeta.wd5.myworkdayjobs.com", tenant="zeta", site="Careers", decoy_slug=None,
                  locations=None):
    """A Workday tenant (like the live one: `total` only on page 1, 422 for a tenant that is not on this
    host, 404 'Job_Posting_Site_ID' for a wrong site) plus optionally an empty name-matched Workable account."""
    posts = [{"title": t, "externalPath": f"/job/Remote-USA/{i}_R{i}", "postedOn": "Posted 3 Days Ago",
              "locationsText": (locations or ["Remote Position (USA)"])[i % len(locations or [1])], "bulletFields": [f"R-{i}"]}
             for i, t in enumerate(titles)]

    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        if req.url.host == "apply.workable.com" and decoy_slug and req.url.path.endswith(f"/accounts/{decoy_slug}"):
            return httpx.Response(200, json={"name": "Zeta Pharma", "description": None, "jobs": []})
        if req.url.host == host and req.method == "POST":
            if req.url.path == f"/wday/cxs/{tenant}/{site}/jobs":
                body = json.loads(req.content)
                q = body["searchText"].lower()
                hits = [p for p in posts if all(w in p["title"].lower() for w in q.split())]
                page = hits[body["offset"]:body["offset"] + body["limit"]]
                return httpx.Response(200, json={"total": len(hits) if body["offset"] == 0 else 0, "jobPostings": page})
            return httpx.Response(404, json={"errorCode": "S21", "httpStatus": 404, "message": "not found: Job_Posting_Site_ID=x"})
        if req.method == "POST":
            return httpx.Response(422, json={"errorCode": "HTTP_422"})
        return httpx.Response(404)
    return handler


# -- Workday: real totals, paging, status -------------------------------------------------------

def test_workday_pages_to_the_boards_total_and_reports_it():
    titles = [f"Director, Data Science {i}" for i in range(45)]
    c = make_client(workday_world(titles))
    route = {"ats": "workday", "host": "zeta.wd5.myworkdayjobs.com", "tenant": "zeta", "site": "Careers"}
    with c.watch() as w:
        jobs = workday.list_jobs(c, route, "Zeta", [""])
    assert len(jobs) == 45  # not cut at 20 or 100
    assert w["info"]["board_total"] == 45 and w["trouble"] == []


def test_workday_keyword_search_still_reports_the_whole_boards_total():
    titles = ["Director, Data Science", "Nurse", "Pilot", "Chef"]
    c = make_client(workday_world(titles))
    route = {"ats": "workday", "host": "zeta.wd5.myworkdayjobs.com", "tenant": "zeta", "site": "Careers"}
    with c.watch() as w:
        jobs = workday.list_jobs(c, route, "Zeta", ["data science"])
    assert [j["title"] for j in jobs] == ["Director, Data Science"]
    assert w["info"]["board_total"] == 4


def test_a_throttled_board_is_blocked_not_empty_and_does_not_demote_the_route(tmp_path):
    c = make_client(lambda req: httpx.Response(429))
    route = {"ats": "workday", "host": "pfizer.wd1.myworkdayjobs.com", "tenant": "pfizer", "site": "PfizerCareers", "status": "resolved"}
    d = run.pull_company_detail(c, route, "Pfizer", ["data science"], "target", family=RoleFamily(["Director Data Science"]))
    assert d["blocked"] and d["jobs"] == [] and "rate limiting" in d["trouble"]
    assert run._coverage_status(route, d["jobs"], d["off_role"], d["err"], d["blocked"]) == "blocked"
    book = RouteBook(tmp_path / "r.json")
    book.set("Pfizer", route, method="seed", job_count=657)
    book.record_run("Pfizer", 0, board_total=None, on_role=0, blocked=True)
    assert book.get("Pfizer")["status"] == "resolved" and book.get("Pfizer")["job_count"] == 657
    assert book.get("Pfizer")["last_run"]["blocked"] is True


def test_a_board_that_answers_with_nothing_is_empty_not_blocked():
    c = make_client(lambda req: httpx.Response(200, json={"total": 0, "jobPostings": []}))
    route = {"ats": "workday", "host": "x.wd1.myworkdayjobs.com", "tenant": "x", "site": "Careers", "status": "resolved"}
    d = run.pull_company_detail(c, route, "X", ["data science"], "target", family=RoleFamily(["Director Data Science"]))
    assert not d["blocked"] and d["board_total"] == 0
    assert run._coverage_status(route, [], 0, "", d["blocked"]) == "empty"


def test_a_throttled_host_is_tried_again_after_its_pause():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(429) if calls["n"] <= 3 else httpx.Response(200, json={"ok": True})

    c = make_client(handler)
    assert c.post_json("https://a.example/x", {}) is None and c.is_blocked("a.example")
    c._blocked["a.example"] -= 10_000  # the pause has run out
    assert c.post_json("https://a.example/x", {}) == {"ok": True}


# -- route book ---------------------------------------------------------------------------------

def test_record_run_keyword_miss_on_a_busy_board_is_not_empty_and_job_count_follows_the_total(tmp_path):
    book = RouteBook(tmp_path / "r.json")
    book.set("Novartis", {"ats": "workday", "host": "h", "tenant": "t", "site": "s"}, method="seed", job_count=100)
    book.record_run("Novartis", 0, board_total=841, on_role=0)  # none of your words matched, but the board is busy
    r = book.get("Novartis")
    assert r["status"] == "resolved" and r["job_count"] == 841 and r["last_run"]["board_total"] == 841
    book.record_run("Novartis", 0, board_total=0)
    assert book.get("Novartis")["status"] == "empty"


def test_name_matched_empty_boards_saved_by_older_versions_read_as_unconfirmed(tmp_path):
    old = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat(timespec="seconds")
    (tmp_path / "r.json").write_text(json.dumps({
        "novartis": {"ats": "workable", "token": "novartis", "status": "empty", "method": "probe", "job_count": 0,
                     "verified_at": old, "note": "No openings listed at the last search."},
        "jj": {"ats": "workable", "token": "johnson", "status": "resolved", "method": "probe", "job_count": 0,
               "verified_at": old},
    }))
    book = RouteBook(tmp_path / "r.json")
    assert book.get("novartis")["unconfirmed"] is True
    assert book.usable("novartis") is None  # looked at again (3 days), not trusted for a week
    assert book.usable("jj") is None  # a "resolved" board with 0 postings is never trusted


def test_shipped_seed_knows_the_real_pharma_boards():
    assert known_route("Novartis")["host"] == "novartis.wd3.myworkdayjobs.com"
    assert known_route("Johnson & Johnson Innovative Medicine")["site"] == "JJ"
    assert known_route("Eli Lilly")["host"].startswith("lilly.wd115")
    assert known_route("Nobody Inc") is None


# -- discovery ----------------------------------------------------------------------------------

def test_workday_probe_finds_the_tenant_and_site_and_ignores_an_empty_board():
    c = make_client(workday_world([f"Role {i}" for i in range(7)]))
    route, total = discovery.probe_workday(c, "Zeta Pharma")
    assert route == {"ats": "workday", "host": "zeta.wd5.myworkdayjobs.com", "tenant": "zeta", "site": "Careers"} and total == 7
    assert discovery.probe_workday(make_client(workday_world([])), "Zeta Pharma") is None


def test_an_empty_name_matched_workable_account_does_not_hide_the_real_workday_site(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_mod, "ask", lambda *a, **k: None)
    c = make_client(workday_world([f"Director {i}" for i in range(30)], decoy_slug="zetapharma"))
    book = RouteBook(tmp_path / "r.json")
    out = discovery.discover_routes(c, book, [{"name": "Zeta Pharma"}], progress=lambda *_: None)
    rec = out["Zeta Pharma"]
    assert rec["status"] == "resolved" and rec["ats"] == "workday" and rec["job_count"] == 30
    assert "unconfirmed" not in rec


def test_an_empty_name_matched_board_alone_is_saved_as_unconfirmed_not_no_openings(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_mod, "ask", lambda *a, **k: None)
    c = make_client(workday_world([], decoy_slug="zetapharma"))
    out = discovery.discover_routes(c, RouteBook(tmp_path / "r.json"), [{"name": "Zeta Pharma"}], progress=lambda *_: None)
    rec = out["Zeta Pharma"]
    assert rec["status"] == "empty" and rec["unconfirmed"] is True and "could not be read" in rec["note"]


def test_a_seeded_board_is_used_when_it_lists_openings(tmp_path, monkeypatch):
    monkeypatch.setattr(claude_mod, "ask", lambda *a, **k: None)
    c = make_client(workday_world([f"Role {i}" for i in range(9)], host="novartis.wd3.myworkdayjobs.com", tenant="novartis",
                                  site="Novartis_Careers"))
    out = discovery.discover_routes(c, RouteBook(tmp_path / "r.json"), [{"name": "Novartis"}], progress=lambda *_: None)
    assert out["Novartis"]["method"] == "seed" and out["Novartis"]["job_count"] == 9


def test_check_company_explains_the_board(tmp_path):
    c = make_client(workday_world(["Director, Machine Learning", "Senior Director, Artificial Intelligence", "Pilot"]))
    res = check.check_company(c, RouteBook(tmp_path / "r.json"), "Zeta Pharma", RoleFamily(["Director of ML", "Director of AI"]))
    assert res["route_from"] == "workday probe" and res["board_total"] == 3
    assert [t for t, _ in res["on_role"]] == ["Director, Machine Learning", "Senior Director, Artificial Intelligence"]
    assert "match your role titles" in res["verdict"]


# -- role gate ----------------------------------------------------------------------------------

def test_role_gate_treats_spelled_out_and_short_forms_as_the_same_role():
    fam = RoleFamily(["Director of ML", "Director of AI", "Director of Analytics", "Director of Business Intelligence"])
    for t in ("Director, Machine Learning", "Senior Director, Artificial Intelligence", "Director, Business Insights",
              "Head of Generative AI", "Director, Business Intelligence"):
        assert fam.matches(t), t
    assert not fam.matches("Director, Biostatistics")
    terms = fam.search_terms()
    assert "machine learning" in terms and "artificial intelligence" in terms and len(terms) <= 8
    assert fam.off_role_titles([{"title": "Pilot"}, {"title": "Director, Machine Learning"}]) == ["Pilot"]


# -- location -----------------------------------------------------------------------------------

USER = Preferences(relocation="no", home_location="Lake in the Hills, Illinois", radius_miles=60,
                   anchor_cities=["Pleasant Prairie Wisconsin"], allowed_cities=["Chicago, IL"], remote_states=["IL"],
                   min_level="ic").normalized()


def _posting(locations, mode="unknown"):
    return normalize.new_posting(source="x", ats="workday", company="Acme", title="Director, Data Science",
                                 locations=locations, work_mode=mode, posted_at=(NOW - timedelta(days=2)).isoformat(),
                                 posted_at_source="ats", url="https://x/1")


def test_home_area_resolves_and_nearby_pharma_towns_pass():
    assert len(filters._anchors(USER)) == 2  # Lake in the Hills, and the comma-less "Pleasant Prairie Wisconsin"
    for where in ("Schaumburg, IL", "Deerfield, IL", "Lake Forest, IL", "Chicago, IL"):
        assert filters.apply_filters(_posting([where]), USER, now=NOW).ok, where
    assert not filters.apply_filters(_posting(["Indianapolis, IN"]), USER, now=NOW).ok


def test_foreign_places_are_not_mistaken_for_us_states():
    assert geo.parse_location("Petah Tikva, IL")["country"] == "other"
    assert geo.parse_location("Hyderabad Wework Krishe Emerald")["country"] == "other"
    assert geo.parse_location("Peoria, IL")["country"] == "US"
    assert geo.parse_location("London, KY")["country"] == "US"


def test_comma_less_city_and_state_parse():
    loc = geo.parse_location("Pleasant Prairie Wisconsin")
    assert (loc["city"], loc["state"]) == ("Pleasant Prairie", "WI") and loc["lat"] is not None
    assert geo.parse_location("Remote - Illinois")["city"] is None


def test_hydrating_a_posting_re_reads_its_locations():
    p = _posting(["2 Locations"])
    assert filters.apply_filters(p, USER, now=NOW).ok  # unplaceable on the list page: passes, flagged
    p["locations"] = ["Dublin, Ireland", "Cork, Ireland"]  # the full list arrives with the detail
    v = filters.apply_filters(p, USER, now=NOW)
    assert not v.ok and v.reason == "location"

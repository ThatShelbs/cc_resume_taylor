"""Skills handling: pulling the skills list out of the draft, filtering entries that are
sentences rather than labels, and merging in the profile's tools/skills the posting also names."""

import re

SKILLS_SECTION_HEADING_RE = re.compile(
    r"^(core competencies|skills|skills\s*&?\s*tools|technical\s+(skills|toolkit))\s*:?\s*$",
    re.IGNORECASE,
)


def _clean_heading_line(line: str) -> str:
    return re.sub(r"^#{1,6}\s*|\*+", "", line).strip().rstrip(":")


def _split_skill_items(text: str) -> list:
    """Split on the model's item separator, then on "," — but never split a
    comma that's inside parentheses, since skill names sometimes list
    examples in parens (e.g. "Uplift Modeling (CausalML, PyLift)"), which a
    naive comma-split would break apart. The separator varies by run ("|",
    "·", "•", ";"), so normalize them all to "|" first — otherwise an entire
    unsplit category collapses into one long "item" that then fails the
    length check in clean_skill_label() and the whole category is lost."""
    text = re.sub(r"\s*[·•;]\s*", "|", text)
    items = []
    for chunk in text.split("|"):
        depth = 0
        current = ""
        for ch in chunk:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            if ch == "," and depth == 0:
                items.append(current)
                current = ""
            else:
                current += ch
        items.append(current)
    return [i.strip() for i in items if i.strip()]


CATEGORY_LINE_RE = re.compile(r"^-?\s*\*\*([^*]+):\*\*\s*(.+)$")


_SKILL_SENTENCE_PREFIX_RE = re.compile(
    r"^(led|built|drove|designed|managed|developed|created|delivered|"
    r"positioned|foundational|proven|owns?|owned|deployed|engineered)\b",
    re.IGNORECASE,
)


def clean_skill_label(raw: str) -> str | None:
    """Backstop against a skill entry being a full sentence, project
    description, or duration/scope qualifier — e.g. "Team Leadership" is a
    skill, "Team Leadership (8+ years managing direct reports)" is not. The
    length limit is deliberately loose: the 1-3 word ideal is enforced as a
    rule of thumb in the prompt, and legitimate standard terms are sometimes
    longer (e.g. "Data Science End-to-End Project Facilitation"), so this only
    rejects entries long enough to clearly be prose. Strips an overly long
    trailing parenthetical and keeps the base label when possible, rather than
    discarding the whole entry."""
    label = raw.strip()

    match = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", label)
    if match:
        base, paren = match.group(1).strip(), match.group(2).strip()
        if len(paren) > 20 or re.search(r"\d", paren):
            label = base  # the parenthetical is an explanation, not a short qualifier

    # A tenure/duration reference ("8+ years managing...") is an achievement
    # claim, not a skill label — reject rather than try to salvage it.
    if re.search(r"\d+\+?\s*years?\b", label, re.IGNORECASE):
        return None

    # A dollar figure, a mid-sentence preposition ("... of a $1B+ multi-brand"),
    # or a numeric scope qualifier ("... teams of 12+") signals a fragment cut
    # out of a longer sentence, not a clean label — these can still be short
    # enough to pass the length check.
    if "$" in label or re.search(
        r"\b(of|for|with)\s+(a|the)\b|\bof\s+\d", label, re.IGNORECASE
    ):
        return None

    if not label or len(label.split()) > 7 or len(label) > 55:
        return None
    if _SKILL_SENTENCE_PREFIX_RE.match(label):
        return None
    return label


def extract_skills_from_draft(draft: str) -> list:
    """Deterministically pull every skill/tool out of the draft's
    competencies section — the JSON-transcription step doesn't reliably
    flatten this. Primarily detects the categorized layout ("**Category:**
    item | item", optionally bulleted) structurally, wherever it appears,
    since the model uses a different heading each run ("CORE COMPETENCIES",
    "CORE STRENGTHS", ...) rather than matching on heading text. Falls back
    to a heading-based search for a flat, uncategorized list. Every candidate
    item is passed through clean_skill_label() as a backstop against verbose,
    sentence-like entries slipping through despite the prompt instruction."""
    lines = draft.splitlines()

    items = []
    for line in lines:
        match = CATEGORY_LINE_RE.match(line.strip())
        if match:
            for raw in _split_skill_items(match.group(2)):
                cleaned = clean_skill_label(raw)
                if cleaned:
                    items.append(cleaned)
    if items:
        return items

    start = None
    for i, line in enumerate(lines):
        if SKILLS_SECTION_HEADING_RE.match(_clean_heading_line(line)):
            start = i + 1
            break
    if start is None:
        return []

    for line in lines[start:]:
        stripped = line.strip()
        if not stripped:
            continue
        if re.match(r"^#{1,6}\s+\S", stripped) or re.match(r"^-{3,}$", stripped):
            break  # next section heading or a horizontal-rule divider
        content = re.sub(r"^[-*]\s+", "", stripped)  # drop a bullet marker, if any
        for raw in _split_skill_items(content):
            cleaned = clean_skill_label(raw)
            if cleaned:
                items.append(cleaned)
    return items


def skill_key(skill: str) -> str:
    return re.sub(r"\s*\([^)]*\)", "", skill).strip().lower()


def merge_and_sort_skills(tailored_skills: list, profile_skills: dict, job_text: str) -> list:
    """The model curates the actual skills list (mix of tools, soft skills,
    frameworks, and DS subfields, picked for relevance to this posting). This
    is just a narrow safety net: force-include a profile tool/skill only when
    the job posting itself explicitly names it too (e.g. "Python" shouldn't
    be missing when both the profile and the posting mention it) — it doesn't
    dump the whole profile in, which would fight the model's curation. Merge,
    dedup, then order skills the posting names first (what a screener and a
    recruiter's eye hit first), alphabetical within each group."""
    job_lower = job_text.lower()
    must_include = [
        s
        for s in profile_skills["tools"] + profile_skills["skills"]
        if skill_key(s) and skill_key(s) in job_lower
    ]

    seen = {}
    for skill in tailored_skills + must_include:
        key = skill_key(skill)
        if key and key not in seen:
            seen[key] = skill
    return sorted(
        seen.values(),
        key=lambda s: (not re.search(rf"(?<!\w){re.escape(skill_key(s))}(?!\w)", job_lower), s.lower()),
    )


MAX_SKILL_GROUPS = 5
MAX_GROUP_LABEL_WORDS = 8


def _sorted_group(items: list) -> list:
    return sorted(items, key=lambda s: s.lower())


def build_skill_groups(skills: list, draft: str) -> list | None:
    """Group the final skills under the headlines the draft used ("**Headline:** a, b"),
    at most MAX_SKILL_GROUPS of them, in the draft's order, with each group's skills in
    alphabetical order. A skill the draft didn't categorize joins the smallest group; when
    the draft used more headlines than allowed, the smallest are folded into the next
    smallest. None when the draft had no headlines or fewer than two groups result, in
    which case the docx renders a flat line."""
    category_of = {}
    order = []
    for line in draft.splitlines():
        match = CATEGORY_LINE_RE.match(line.strip())
        if not match:
            continue
        label = match.group(1).strip()
        if len(label.split()) > MAX_GROUP_LABEL_WORDS:
            continue
        for raw in _split_skill_items(match.group(2)):
            cleaned = clean_skill_label(raw)
            if cleaned:
                category_of.setdefault(skill_key(cleaned), label)
                if label not in order:
                    order.append(label)
    if not category_of:
        return None

    groups = {label: [] for label in order}
    loose = []
    for skill in skills:
        label = category_of.get(skill_key(skill))
        (groups[label] if label else loose).append(skill)
    groups = {label: items for label, items in groups.items() if items}
    if not groups:
        return None
    for skill in loose:
        smallest = min(groups, key=lambda label: len(groups[label]))
        groups[smallest].append(skill)
    while len(groups) > MAX_SKILL_GROUPS:
        by_size = sorted(groups, key=lambda label: len(groups[label]))
        small, target = by_size[0], by_size[1]
        groups[target].extend(groups.pop(small))
    if len(groups) < 2:
        return None
    return [{"label": label, "skills": _sorted_group(items)} for label, items in groups.items()]


def consistent_skill_groups(groups, skills: list) -> list | None:
    """The groups reconciled with the current skills list, which an edit in the app can
    change: removed skills drop out, newly added ones join the smallest group, and each
    group stays alphabetical. None (a flat line) when there are no usable groups."""
    if not groups:
        return None
    wanted = {skill_key(s): s for s in skills}
    kept = {}
    rebuilt = []
    for group in groups:
        items = []
        for skill in group["skills"]:
            key = skill_key(skill)
            if key in wanted and key not in kept:
                kept[key] = True
                items.append(wanted[key])
        if items:
            rebuilt.append({"label": group["label"], "items": items})
    if len(rebuilt) < 2:
        return None
    for key, skill in wanted.items():
        if key not in kept:
            min(rebuilt, key=lambda g: len(g["items"]))["items"].append(skill)
    return [{"label": g["label"], "skills": _sorted_group(g["items"])} for g in rebuilt]

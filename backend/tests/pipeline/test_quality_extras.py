"""Recency trimming, title guard, skill groups, and the voice-pass acceptance check."""

import docx

from resume_taylor.pipeline.guards_quality import limit_bullets_by_recency, warn_unsupported_title
from resume_taylor.pipeline.render.docx_builder import build_docx
from resume_taylor.pipeline.runtime import WARNINGS
from resume_taylor.pipeline.skill_lists import build_skill_groups, consistent_skill_groups
from resume_taylor.pipeline.voice_pass import _acceptable


def _warned(fn, *args):
    before = len(WARNINGS)
    fn(*args)
    return WARNINGS[before:]


def test_recency_caps_old_roles_but_never_drops_an_employer():
    jobs = [
        {"company": "New", "dates": "2021 - Present"},
        {"company": "Old", "dates": "Jan 2005 - Dec 2010"},
        {"company": "Undated", "dates": ""},
    ]
    bullets = {c: [f"{c} bullet {i}." for i in range(6)] for c in ("New", "Old", "Undated")}
    trimmed = limit_bullets_by_recency(bullets, jobs, 2026)
    assert len(trimmed["New"]) == 5 and len(trimmed["Undated"]) == 5
    assert trimmed["Old"] == ["Old bullet 0.", "Old bullet 1."]


def test_title_warning_only_when_the_title_is_not_the_candidates_own():
    assert _warned(warn_unsupported_title, "Head of Analytics with 10 years.", "Head of Analytics", "Analyst at Acme")
    assert not _warned(
        warn_unsupported_title, "Head of Analytics with 10 years.", "Head of Analytics", "Head of Analytics, Acme"
    )


def test_skill_groups_follow_the_draft_alphabetized_and_reconcile_edits():
    draft = "**Tools:** SQL | Python\n**Leadership:** Team Leadership\n"
    skills = ["SQL", "Team Leadership", "python", "Git"]
    groups = build_skill_groups(skills, draft)
    assert groups == [
        {"label": "Tools", "skills": ["python", "SQL"]},
        {"label": "Leadership", "skills": ["Git", "Team Leadership"]},  # uncategorized Git joins the smallest group
    ]
    assert consistent_skill_groups(groups, [s for s in skills if s != "Git"] + ["Rust"]) == [
        {"label": "Tools", "skills": ["python", "SQL"]},
        {"label": "Leadership", "skills": ["Rust", "Team Leadership"]},
    ]
    assert build_skill_groups(skills, "no categories here") is None


def test_skill_groups_are_capped_at_five():
    draft = "".join(f"**Area {i}:** Skill {i}a, Skill {i}b\n" for i in range(7))
    skills = [f"Skill {i}{c}" for i in range(7) for c in "ab"]
    groups = build_skill_groups(skills, draft)
    assert len(groups) == 5
    assert sorted(s for g in groups for s in g["skills"]) == sorted(skills)
    assert all(g["skills"] == sorted(g["skills"], key=str.lower) for g in groups)


def test_grouped_skills_render_as_labeled_lines(tmp_path):
    out = tmp_path / "r.docx"
    data = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
        "phone": "",
        "location": "",
        "summary": "Analyst.",
        "skills": ["Python", "Team Leadership"],
        "skill_groups": [
            {"label": "Tools", "skills": ["Python"]},
            {"label": "Leadership", "skills": ["Team Leadership"]},
        ],
    }
    build_docx(data, out)
    texts = [p.text for p in docx.Document(str(out)).paragraphs]
    i = texts.index("Tools")
    assert texts[i + 1] == "Python"
    j = texts.index("Leadership")
    assert texts[j + 1] == "Team Leadership"


def test_voice_pass_rewrites_must_keep_numbers_and_stay_short():
    original = "Spearheaded a seamless migration cutting costs 12%."
    assert _acceptable(original, "Led a migration that cut costs 12%.")
    assert not _acceptable(original, "Led a migration that cut costs 15%.")
    assert not _acceptable(original, "Led a robust migration that cut costs 12%.")
    assert not _acceptable(original, "Led a migration that cut costs 12% across every team and region we supported.")

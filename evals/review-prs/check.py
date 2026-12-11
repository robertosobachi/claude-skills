#!/usr/bin/env python3
"""Script checks S1-S18 from checklist.md on one saved review-prs report.

Usage: check.py <report.md>
Prints one line per check and exits 1 if any check fails.
"""
import re
import sys

COMMENT_EMOJI = ("🔴", "❓", "💡")
FINAL_LABEL = re.compile(r"final comment", re.IGNORECASE)
VERDICTS = ("✅ OK to merge", "⚠️ Merge after fix", "❌ Not yet")
BANNED = (
    "delve", "robust", "seamless", "crucial", "comprehensive", "leverage",
    "ensure", "regression", "edge case", "race condition", "idempotent",
    "side effect", "refactor", "consider ", "note that", "worth noting", "nit:",
)
PRONOUNS = re.compile(r"\b(we|you|let's)\b", re.IGNORECASE)
MAX_WORDS = 25
MAX_CODE_SPANS = 1
CHECKED = "Evidence behind the note:"
NOTE_LABEL = re.compile(r"reviewer note", re.IGNORECASE)
NOTE_MAX_WORDS = 80
EVIDENCE_LINE = re.compile(r"^\s*[-*] [^:]+: (OK|Concern|Not checked)\b")
RUN_CLAIM = re.compile(r"\b(tested|ran)\b", re.IGNORECASE)
I_SEE = re.compile(r"^\W*(LGTM\W*)?I see\b", re.IGNORECASE)
BULLET = re.compile(r"\s*[-*] ")
ANCHOR = re.compile(r"^`[^`\s]+:(\d+)(?:-(\d+))?`(?: \(outside the diff[^)]*\))?$")
PR_ANCHOR = re.compile(r"^`PR (?:size|history|description)`(?: \(post as a PR comment\))?$")
UNCOUNTED_ANCHOR = re.compile(r"^`PR (?:history|description)`")


def is_final(c):
    """A final comment sits under a `Final comment #<n>` line. Older reports had no
    label, so an LGTM, ⚠ or ❌ opener still counts as final."""
    if FINAL_LABEL.search(c["anchor"]):
        return True
    text = c["text"].lstrip("✅ ").lstrip()
    return text.startswith("LGTM") or text.startswith(("⚠", "❌"))


def reviewer_notes(report):
    """Return the text of each fenced block whose last non-blank line above
    mentions "Reviewer note"."""
    report = re.sub(r"<!--.*?-->", "", report, flags=re.DOTALL)
    notes, last = [], ""
    for m in re.finditer(r"```[^\n]*\n(.*?)```", report, flags=re.DOTALL):
        before = report[:m.start()].rstrip().splitlines()
        last = before[-1].strip() if before else ""
        if NOTE_LABEL.search(last):
            notes.append(m.group(1).strip())
    return notes


def strip_code(text):
    return re.sub(r"`[^`]*`", "", text)


def parse(report):
    """Return (lines outside quotes, comments). A comment is a dict with text, has_why
    and anchor, the last non-blank line outside quotes above it."""
    report = re.sub(r"<!--.*?-->", "", report, flags=re.DOTALL)
    report = re.sub(r"```.*?```", "", report, flags=re.DOTALL)
    lines = report.splitlines()
    outside, comments = [], []
    i = 0
    while i < len(lines):
        if not lines[i].lstrip().startswith(">"):
            outside.append(lines[i])
            i += 1
            continue
        anchor = next((l.strip() for l in reversed(outside) if l.strip()), "")
        block = []
        while i < len(lines) and lines[i].lstrip().startswith(">"):
            block.append(re.sub(r"^\s*>\s?", "", lines[i]))
            i += 1
        text, has_why = [], False
        for line in block:
            if line.strip().startswith("Why:"):
                has_why = True
                break
            text.append(line)
        if not has_why:
            nxt = next((l for l in lines[i:] if l.strip()), "")
            has_why = nxt.strip().startswith("Why:")
        body = " ".join(t.strip() for t in text if t.strip())
        if body:
            comments.append({"text": body, "lines": text, "has_why": has_why,
                             "anchor": anchor})
    return outside, comments


def check(report):
    outside, comments = parse(report)
    n_prs = sum(1 for l in outside for v in VERDICTS if v in l)
    results = []

    def add(key, ok, detail=""):
        results.append((key, ok, detail))

    def short(c):
        return c["text"][:60]

    add("S1 verdict", n_prs >= 1, f"{n_prs} verdict line(s)")

    bad = [short(c) for c in comments
           if not is_final(c) and not c["text"].startswith(COMMENT_EMOJI)]
    bad += [short(c) for c in comments
            if is_final(c) and c["text"].startswith(COMMENT_EMOJI)]
    add("S2 emoji", not bad, "; ".join(bad))

    bad = [short(c) for c in comments if not c["has_why"]]
    add("S3 why", not bad, "; ".join(bad))

    bad = [f"{len(c['text'].split())}w: {short(c)}" for c in comments
           if len(c["text"].split()) > MAX_WORDS]
    add("S4 length", not bad, "; ".join(bad))

    finals = sum(1 for c in comments if is_final(c))
    add("S5 final comment", n_prs >= 1 and finals >= n_prs, f"{finals} for {n_prs} PR(s)")

    bad = [short(c) for c in comments
           if "LGTM" in c["text"] and not (is_final(c) and c["text"].startswith("LGTM"))]
    add("S6 LGTM", not bad, "; ".join(bad))

    bad = [short(c) for c in comments if "—" in strip_code(c["text"])]
    add("S7 em dash", not bad, "; ".join(bad))

    bad = []
    for c in comments:
        text = strip_code(c["text"]).lower()
        hits = [w for w in BANNED if re.search(rf"\b{w}", text)]
        if hits:
            bad.append(f"{','.join(hits)}: {short(c)}")
    add("S8 words", not bad, "; ".join(bad))

    ideas = sum(1 for c in comments
                if c["text"].startswith("💡") and not UNCOUNTED_ANCHOR.match(c["anchor"]))
    add("S9 suggestions", ideas <= 2 * max(n_prs, 1), f"{ideas} for {n_prs} PR(s)")

    bad = [short(c) for c in comments
           if not c["text"].startswith("❓") and not is_final(c)
           and PRONOUNS.search(strip_code(c["text"]))]
    add("S10 pronouns", not bad, "; ".join(bad))

    finals = [c for c in comments if is_final(c)]
    bad = [f"list in comment: {short(c)}" for c in finals
           if any(BULLET.match(l) or CHECKED in l for l in c["lines"])]
    blocks = sum(1 for l in outside if CHECKED in l)
    if blocks < len(finals):
        bad.append(f"{blocks} `{CHECKED}` block(s) for {len(finals)} final comment(s)")
    add("S11 checked block", bool(finals) and not bad, "; ".join(bad))

    bad = [short(c) for c in finals
           if RUN_CLAIM.search(strip_code(c["text"])) and "CI" not in c["text"]]
    add("S12 no run claims", not bad, "; ".join(bad))

    bad = [short(c) for c in finals if I_SEE.match(c["text"])]
    add("S13 no I see", not bad, "; ".join(bad))

    bad = [f"{n} spans: {short(c)}" for c in comments
           if (n := len(re.findall(r"`[^`]*`", c["text"]))) > MAX_CODE_SPANS]
    add("S14 code names", not bad, "; ".join(bad))

    bad = []
    for c in comments:
        if is_final(c) or PR_ANCHOR.match(c["anchor"]):
            continue
        m = ANCHOR.match(c["anchor"])
        if not m or (m.group(2) and int(m.group(1)) >= int(m.group(2))):
            bad.append(f"{c['anchor'][:40] or 'none'}: {short(c)}")
    add("S15 anchor", not bad, "; ".join(bad))

    approvals = [c for c in finals if not c["text"].startswith(("⚠", "❌"))]
    openers = [" ".join(c["text"].lower().split()[:3]) for c in approvals]
    dupes = sorted({o for o in openers if openers.count(o) > 1})
    add("S16 opener varies", not dupes, "; ".join(dupes))

    notes = reviewer_notes(report)
    bad = []
    if len(notes) < n_prs:
        bad.append(f"{len(notes)} note(s) for {n_prs} PR(s)")
    for note in notes:
        words = len(note.split())
        sentences = len(re.findall(r"[.!?](?=\s|$)", note))
        if words >= NOTE_MAX_WORDS:
            bad.append(f"{words}w: {note[:40]}")
        if not 3 <= sentences <= 5:
            bad.append(f"{sentences} sentences: {note[:40]}")
        if any(re.match(r"\s*([-*] |#)", l) for l in note.splitlines()):
            bad.append(f"list or header: {note[:40]}")
        if "—" in note:
            bad.append(f"em dash: {note[:40]}")
    thumbs = sum(1 for n in notes if n.startswith("👍"))
    oks = sum(1 for l in outside if "✅ OK to merge" in l)
    if thumbs > oks:
        bad.append(f"{thumbs} 👍 note(s) for {oks} ✅ verdict(s)")
    add("S17 reviewer note", not bad, "; ".join(bad))

    bad, in_block = [], False
    for l in outside:
        if CHECKED in l:
            in_block = True
            continue
        if in_block:
            if re.match(r"\s*[-*] ", l):
                if not EVIDENCE_LINE.match(l):
                    bad.append(l.strip()[:50])
            elif l.strip():
                in_block = False
    add("S18 evidence", blocks > 0 and not bad, "; ".join(bad) or f"{blocks} block(s)")

    return results


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__.strip())
    with open(sys.argv[1], encoding="utf-8") as f:
        results = check(f.read())
    for key, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {key}" + (f"  ({detail})" if detail else ""))
    passed = sum(ok for _, ok, _ in results)
    print(f"{passed}/{len(results)} script checks passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()

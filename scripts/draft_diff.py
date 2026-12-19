#!/usr/bin/env python3
"""Diff the emails Claude drafted against what you actually sent.

Drafts come from Claude Code session transcripts (every `scripts/stage_draft.sh` call and the
body file it was given). Sent mail comes from `paths.sent_mail` in config.local.json: a folder of
.eml/.emlx files (searched recursively, e.g. an Apple Mail "Sent" .mbox folder) or a single mbox file.

  python3 -I scripts/draft_diff.py            # since last run (cursor in logs/.draft_diff_last), else 14 days
  python3 -I scripts/draft_diff.py 30         # last 30 days; does not move the cursor
  python3 -I scripts/draft_diff.py --selftest

Per draft: similarity ratio + word-level edits. >= .97 = sent as-is, < .4 = rewritten or unsent.
Last line: the acceptance rate, which /learn-from-edits logs so the trend is visible over time.
"""
import datetime as dt
import difflib
import email
import glob
import html
import json
import mailbox
import os
import re
import sys
import time
from email import policy

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
STATE = os.path.join(ROOT, "logs", ".draft_diff_last")


def cfg() -> dict:
    try:
        return json.load(open(os.path.join(ROOT, "config.local.json")))
    except (OSError, ValueError):
        return {}


def text(h: str) -> str:
    if "<" not in h:
        return h
    h = re.sub(r"(?is)<(style|head).*?</\1>", "", h)
    h = re.sub(r"(?i)<li[^>]*>", "- ", h)
    h = re.sub(r"(?i)<(br|/p|/div|/li|/tr)[^>]*>", "\n", h)
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def norm(s: str, sig: str) -> str:
    """Drop the quoted thread and the signature, collapse whitespace."""
    s = re.split(r"\n\s*(From: |-----Original|On .{5,80} wrote:|_{8,})", s)[0]
    s = re.split(sig, s, flags=re.M)[0]
    return re.sub(r"\s+", " ", s).strip()


def drafts_since(since_iso: str, globs: list[str]) -> dict:
    """{key: (timestamp, key, body)} for the last staged version of each draft."""
    out = {}
    for f in (f for g in globs for f in glob.glob(os.path.expanduser(g), recursive=True)):
        writes = {}
        for line in open(f, errors="ignore"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") != "assistant" or d.get("timestamp", "") < since_iso:
                continue
            for c in d.get("message", {}).get("content") or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                i = c.get("input", {})
                if c["name"] == "Write":
                    writes[os.path.basename(i.get("file_path", ""))] = i.get("content", "")
                cmd = i.get("command", "") if c["name"] == "Bash" else ""
                for h in re.finditer(r"cat\s*>\s*(\S+)\s*<<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\2", cmd, re.S):
                    writes[os.path.basename(h.group(1).strip('"'))] = h.group(3)
                if m := re.search(r'stage_draft\.sh\s+(reply|new)\s+("[^"]*"|\S+)', cmd):
                    body = next((v for k, v in reversed(writes.items()) if k and k in cmd), "")
                    if body:
                        out[m.group(2)] = (d["timestamp"][:16], m.group(2), body)
    return out


def sent_since(since_iso: str, src: str, sig: str) -> list[tuple]:
    src = os.path.expanduser(src)
    msgs = []
    if os.path.isfile(src):
        msgs = list(mailbox.mbox(src, factory=lambda f: email.message_from_binary_file(f, policy=policy.default)))
    for f in glob.glob(os.path.join(src, "**", "*.eml*"), recursive=True) if os.path.isdir(src) else []:
        raw = open(f, "rb").read()
        if f.endswith(".emlx"):  # Apple Mail: first line is the byte length of the message
            n, raw = raw.split(b"\n", 1)
            raw = raw[: int(n)]
        msgs.append(email.message_from_bytes(raw, policy=policy.default))
    out = []
    for msg in msgs:
        try:
            t = email.utils.parsedate_to_datetime(msg["date"]).astimezone(dt.timezone.utc).isoformat()[:16]
        except (TypeError, ValueError):
            continue
        b = msg.get_body(("plain", "html"))
        if b and t >= since_iso:
            out.append((t, str(msg["subject"]), norm(text(b.get_content()), sig)))
    return out


def compare(drafts: dict, sent: list, sig: str) -> list[dict]:
    """Match each draft to the most similar mail sent within ~10 days after it."""
    rows = []
    for ts, key, body in sorted(drafts.values()):
        a = norm(text(body), sig)
        later = [s for s in sent if ts <= s[0] <= ts[:8] + "99"]
        if not later:
            rows.append({"ts": ts, "key": key, "ratio": None})
            continue
        s = max(later, key=lambda s: difflib.SequenceMatcher(None, a[:600], s[2][:600]).ratio())
        r = difflib.SequenceMatcher(None, a, s[2]).ratio()
        edits = []
        if 0.4 <= r < 0.97:
            aw, bw = a.split(" "), s[2].split(" ")
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, aw, bw, autojunk=False).get_opcodes():
                if op != "equal":
                    edits.append((" ".join(aw[i1:i2])[:300], " ".join(bw[j1:j2])[:300]))
        rows.append({"ts": ts, "key": key, "subject": s[1], "ratio": r, "edits": edits})
    return rows


def report(rows: list[dict]) -> str:
    lines = []
    for r in rows:
        if r["ratio"] is None:
            lines.append(f"\n##### {r['ts']} {r['key'][:60]}: no sent mail yet")
            continue
        tag = "  (sent as-is)" if r["ratio"] >= 0.97 else "  (rewritten or unsent)" if r["ratio"] < 0.4 else ""
        lines.append(f"\n##### {r['ratio']:.2f} {r['ts']} {r['subject'][:70]}{tag}")
        lines += [f"  - {a}\n  + {b}" for a, b in r["edits"]]
    matched = [r for r in rows if r["ratio"] is not None]
    asis = sum(r["ratio"] >= 0.97 for r in matched)
    edited = sum(0.4 <= r["ratio"] < 0.97 for r in matched)
    pct = f"{asis / len(matched):.0%}" if matched else "n/a"
    lines.append(f"\nSUMMARY drafts={len(rows)} matched={len(matched)} as_is={asis} edited={edited} "
                 f"rewritten_or_unsent={len(matched) - asis - edited} acceptance={pct}")
    return "\n".join(lines)


def _selftest() -> None:
    sig = r"^--\s*$"
    assert norm("Hi Sam,\nThanks.\n--\nJordan Lee\nAcme", sig) == "Hi Sam, Thanks."
    assert text("<p>Hi</p><br>there") == "Hi\n\nthere"
    d = {"x": ("2026-12-01T10:00", "x", "Hi Sam, the pilot review is on Jan 8. Happy to walk through it.")}
    s = [("2026-12-01T11:00", "Pilot", "Hi Sam, the pilot review is on Jan 8. I will send the agenda by Jan 3.")]
    r = compare(d, s, sig)[0]
    assert 0.4 <= r["ratio"] < 0.97 and r["edits"], r
    assert "acceptance=0%" in report(compare(d, s, sig))
    print("draft_diff selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
        sys.exit()
    c = cfg()
    src = c.get("paths", {}).get("sent_mail")
    if not src:
        sys.exit("Set paths.sent_mail in config.local.json (folder of .eml/.emlx, or an mbox file).")
    sig = c.get("signature_marker", r"^--\s*$")
    globs = [os.path.join(c.get("paths", {}).get("claude_config_dir", "~/.claude"), "projects", "**", "*.jsonl")]
    explicit = len(sys.argv) > 1
    if explicit:
        since = time.time() - float(sys.argv[1]) * 86400
    elif os.path.exists(STATE):
        since = float(open(STATE).read()) - 2 * 86400  # overlap: drafts are often sent a day or two later
    else:
        since = time.time() - 14 * 86400
    since_iso = dt.datetime.fromtimestamp(since, dt.timezone.utc).isoformat()[:16]
    print(report(compare(drafts_since(since_iso, globs), sent_since(since_iso, src, sig), sig)))
    if not explicit:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        open(STATE, "w").write(str(time.time()))

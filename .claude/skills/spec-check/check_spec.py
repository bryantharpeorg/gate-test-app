#!/usr/bin/env python3
"""The countable half of a spec review. Needs only Python 3.9+ and git; no model, no network, no spec format.

  check_spec.py facts   SPEC.md --base origin/main               what the reviewer has to answer, one id each
  check_spec.py verdict SPEC.md --base origin/main review.json   checks the reviewer's answers and decides

Run it in the repository, on the branch with the spec. Exit: 0 accepted, 1 rejected, 2 review unusable, 3 needs a person."""
import argparse, difflib, json, pathlib, re, subprocess, sys

def git(*a):
    p = subprocess.run(["git", *a], capture_output=True, text=True, errors="replace")
    return p.stdout if p.returncode == 0 else None

def stop(why): print(why, file=sys.stderr); sys.exit(2)

flat = lambda t: " ".join(re.sub(r"[*_`]|\\(?=\W)", "", t).split()).lower()
FILES = None

def resolve(path):
    """Tracked files that a spec may mean with this path: the exact one, or those that end with it."""
    global FILES
    FILES = FILES if FILES is not None else set((git("ls-tree", "-r", "--name-only", "-z", "--full-tree", "HEAD") or "").split("\0"))
    path = path.removeprefix("./")
    return [path] if path in FILES else sorted(f for f in FILES if f.endswith("/" + path))

def lines_of(path): return (git("show", f"HEAD:{path}") or "").splitlines()

def statements(text):
    """The sentences, list items and table rows of a markdown text, without code blocks, numbering or checkboxes."""
    text = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$|<!--.*?-->|\A---\n.*?^---$|^ {0,3}#{1,6} [^\n]*$", "\n\n", text)
    out = []
    for block in re.split(r"\n\s*\n|\n(?=\s*(?:[-*+]|\d+[.)])\s|\s*\|)", text):
        block = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?", "", block).strip()
        if not block or re.fullmatch(r"[|\s:-]+", block): continue
        out += [" ".join(s.split()) for s in re.split(r"(?<=[.!?])\s+(?=[A-Z`*\"(])", block) if len(s.split()) > 2]
    return out

def earlier(spec, base):
    """Every earlier version of the spec: on the base branch and in each commit since, also under another name."""
    path, seen = spec, []
    log = git("log", "--follow", "--name-status", "--format=%x00%H", f"{base}..HEAD", "--", spec) or ""
    for entry in log.split("\0")[1:]:
        commit, _, names = entry.partition("\n")
        seen.append(git("show", f"{commit}:{path}"))
        for old, new in re.findall(r"(?m)^R\d*\t(.+)\t(.+)$", names): path = old if new == path else path
    fork = (git("merge-base", base, "HEAD") or base).strip()
    return [t for t in [*seen[1:], git("show", f"{fork}:{path}")] if t]

def facts(spec, base):
    text = git("show", f"HEAD:{spec}")
    if text is None: stop(f"{spec} is not committed on this branch")
    if git("rev-parse", "--verify", f"{base}^{{commit}}") is None: stop(f"base {base} not found; fetch it (fetch-depth: 0)")
    now, whole, refuse, ask, items = statements(text), flat(text), [], [], {}
    prose = re.sub(r"`[^`]*`", "", text)
    for m in re.finditer(r"\[NEEDS CLARIFICATION[^\]]*\]|\bTBD\b|\?\?\?", prose): ask.append(f"open question in the spec: {m[0]}")
    if re.search(r"(?m)^(<{7}|>{7}) ", text): refuse.append("merge conflict markers in the spec")
    for path, a, b in dict.fromkeys(re.findall(r"(?<![\w/.])([\w@.\-/\[\]]*[\w\]]\.[A-Za-z]\w{0,5}):(\d+)(?:\s*[-–]\s*(\d+))?", text)):
        found, name = resolve(path), f"{path}:{a}" + (f"-{b}" if b else "")
        if not found: refuse.append(f"cites {name}, but no such file is in the repository")
        elif not any(int(a) >= 1 and int(b or a) <= len(l) and any(x.strip() for x in l[int(a) - 1:int(b or a)]) for l in map(lines_of, found)):
            refuse.append(f"cites {name}, but the file has no such line, or it is blank")
    for i, s in enumerate((s for s in now if "`" in s or re.search(r"\w/\w+[\w/]*\.\w+", s)), 1): items[f"S{i}"] = {"says": s}
    lost = {}
    for old in reversed(earlier(spec, base)):
        for s in statements(old):
            if flat(s) not in whole: lost.setdefault(flat(s), s)
    for i, s in enumerate(lost.values(), 1):
        near = difflib.get_close_matches(s, now, 1, 0.55)
        items[f"D{i}"] = {"said": s, "now": near[0] if near else "(nothing similar left)"}
    return text, refuse, ask, items

def misfit(x, rule, at="the review"):
    """Where a review breaks review.schema.json. It can come as text or as a file, and then nothing else has checked its form."""
    if "enum" in rule: return [] if x in rule["enum"] else [f"{at} is {str(x)[:40]!r}, not one of: {', '.join(rule['enum'])}"]
    if not isinstance(x, {"object": dict, "array": list, "string": str, "boolean": bool}[rule["type"]]): return [f"{at} is not of type {rule['type']}"]
    if isinstance(x, list): return [m for i, y in enumerate(x, 1) for m in misfit(y, rule["items"], f"{at}[{i}]")]
    if not isinstance(x, dict): return []
    return [f"{at} has no '{k}'" for k in rule["required"] if x.get(k) is None] + [
        m for k, y in x.items() if k in rule["properties"] and y is not None for m in misfit(y, rule["properties"][k], f"{at}.{k}")]

def verdict(text, refuse, ask, items, review):
    """Trust no answer that can't be found where it claims to be: the reviewer finds, this decides."""
    bad, block, advice = misfit(review, json.loads(pathlib.Path(__file__).with_name("review.schema.json").read_text())), [], []
    if bad: review, items = {}, {}
    answers = {a["id"]: a for a in review.get("answers", [])}
    whole = flat(text)
    def in_code(where, quote):
        path, _, _ = (where or "").partition(":")
        return bool(flat(quote or "")) and any(flat(quote) in flat("\n".join(lines_of(f))) for f in resolve(path)[:5])
    for key in items:
        a = answers.get(key)
        if a is None: bad.append(f"{key} has no answer")
        elif a["verdict"] == "true" and not resolve((a.get("code") or "").partition(":")[0]):
            bad.append(f"{key} is called true, but names no file that shows it")
    for n, f in enumerate(review.get("findings", []), 1):
        quotes, why = f.get("spec_quotes") or [], []
        why += [f'not in the spec: "{q[:80]}"' for q in quotes if flat(q) not in whole]
        if not quotes and f["kind"] != "dropped": why.append("quotes nothing from the spec")
        if f["kind"] == "contradiction" and len(quotes) < 2: why.append("a contradiction needs both quotes")
        if f["kind"] in ("false_claim", "conflict") and not in_code(f.get("code"), f.get("code_quote")): why.append(f"code quote not found in {f.get('code') or 'any file'}")
        if f["kind"] == "dropped" and f.get("id") not in items: why.append("names no D item")
        if f["kind"] in ("contradiction", "undecided") and f["blocks"] and not (f.get("today") and resolve((f.get("code") or "").partition(":")[0])):
            why.append("to block, it needs `today` and `code`: what today's code does in exactly this case, and where you saw it")
        line = f"{f['kind']}: {f['what']}" + (f" [{f['code']}]" if f.get("code") else "") + (f" Repair: {f['repair']}" if f.get("repair") else "")
        if why: bad.append(f"finding {n} ({f['kind']}): " + "; ".join(why)); advice.append("(unproven) " + line)
        elif not f.get("blocks"): advice.append(line)
        else: (ask if f["kind"] == "undecided" else block).append(line)
    told = {f.get("id") for f in review.get("findings", [])}
    bad += [f"{k} is answered '{a['verdict']}' but no finding has that id" for k, a in answers.items() if k in items and a["verdict"] in ("false", "dropped") and k not in told]
    result = "rejected" if refuse or block else "needs_person" if ask else "review_unusable" if bad else "accepted"
    return {"result": result, "script_refuses": refuse, "blocking": block, "for_a_person": ask, "advice": advice, "review_problems": bad}

def finish(out):
    print(json.dumps(out, indent=1, ensure_ascii=False)); sys.exit({"accepted": 0, "rejected": 1, "review_unusable": 2, "needs_person": 3}[out["result"]])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=["facts", "verdict"]); p.add_argument("spec"); p.add_argument("review", nargs="?"); p.add_argument("--base", default="origin/main")
    o = p.parse_args(); found = facts(o.spec, o.base)
    if o.step == "facts":
        print(json.dumps({"spec": o.spec, "base": o.base, "script_refuses": found[1], "for_a_person": found[2], "answer_each": found[3]}, indent=1, ensure_ascii=False))
        sys.exit(1 if found[1] else 3 if found[2] else 0)
    try: review = json.load(open(o.review) if o.review else sys.stdin)
    except ValueError: review = None
    finish(verdict(*found, review))

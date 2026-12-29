#!/usr/bin/env python3
"""The whole check without an agent program: script, model, script. For CI and any place without a coding agent. Needs Python 3.9+ and git.

  OPENAI_API_KEY=... OPENAI_BASE_URL=https://ollama.com/v1 MODEL=kimi-k3.1-pro review.py SPEC.md --base origin/main

Works with every service that offers OpenAI's chat completions with tool calls. The model can only read files that are committed in this
repository: it gets no shell, no network and nothing outside. Exit: 0 accepted, 1 rejected, 2 review unusable, 3 needs a person."""
import argparse, fnmatch, json, os, pathlib, re, sys, time, urllib.error, urllib.request
sys.dont_write_bytecode = True
import check_spec
from check_spec import git, resolve, lines_of, stop

HERE = pathlib.Path(__file__).resolve().parent
TURNS, LINES = 80, 400

def tool(name, what, rule): return {"type": "function", "function": {"name": name, "description": what, "parameters": rule}}
def takes(required, **kinds): return {"type": "object", "required": required, "properties": {k: {"type": v} for k, v in kinds.items()}}
TOOLS = [
    tool("read_file", f"Numbered lines of a file, at most {LINES} at once", takes(["path"], path="string", start="integer", end="integer")),
    tool("search", "Every line that matches an extended regular expression, in the whole repository or below a path", takes(["pattern"], pattern="string", path="string")),
    tool("list_files", "The files whose path matches a pattern, for example src/*.py or *", takes(["pattern"], pattern="string")),
    tool("submit_review", "Hand in the finished review", json.loads((HERE / "review.schema.json").read_text()))]

def run(name, a):
    if name == "read_file":
        found = resolve(str(a.get("path", "")))
        if len(found) != 1: return "no such file" if not found else "which one? " + ", ".join(found[:20])
        lines, start = lines_of(found[0]), max(1, int(a.get("start") or 1))
        end = min(len(lines), int(a.get("end") or len(lines)), start + LINES - 1)
        return f"{found[0]}, lines {start}-{end} of {len(lines)}\n" + "\n".join(f"{n}\t{lines[n - 1]}" for n in range(start, end + 1))
    if name == "search":
        hits = (git("grep", "-nIE", "--full-name", "-e", str(a.get("pattern", "")), "HEAD", "--", ":/" + str(a.get("path") or "")) or "").splitlines()
        return "\n".join(h[5:305] for h in hits[:150]) + (f"\n... and {len(hits) - 150} more" if len(hits) > 150 else "") or "nothing found"
    if name == "list_files":
        resolve(""); hits = sorted(fnmatch.filter(check_spec.FILES, str(a.get("pattern") or "*")))
        return "\n".join(hits[:500]) + (f"\n... and {len(hits) - 500} more" if len(hits) > 500 else "") or "nothing found"
    return "no such tool"

def ask(messages, model, url, key):
    body = json.dumps({"model": model, "messages": messages, "tools": TOOLS}).encode()
    head = {"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "spec-check"}
    for wait in (5, 20, 60, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url.rstrip("/") + "/chat/completions", body, head), timeout=600) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            why = f"{e.code} {e.read()[:300].decode(errors='replace')}"
            if e.code < 500 and e.code not in (408, 409, 429): break
        except (OSError, ValueError) as e: why = str(e)
        if wait: time.sleep(wait)
    stop(f"the model did not answer: {why}")

def review(spec, base, model, url, key):
    text, refuse, person, items = check_spec.facts(spec, base)
    if refuse: return check_spec.verdict(text, refuse, person, {}, {"answers": [], "findings": []})   # no need to pay for a review yet
    messages = [{"role": "system", "content": (HERE / "SKILL.md").read_text().split("---\n", 2)[2]},
                {"role": "user", "content": f"Review the spec {spec}. Step 1 is done, its list is below. Read with your tools, then hand in the review "
                 "with submit_review; step 3 is run for you.\n" + json.dumps({"answer_each": items}, indent=1, ensure_ascii=False)}]
    began, used, out = time.time(), [0, 0, 0], None
    for turn in range(1, TURNS + 1):
        reply = ask(messages, model, url, key); u = reply.get("usage") or {}; cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        used = [a + b for a, b in zip(used, (u.get("prompt_tokens") or 0, cached, u.get("completion_tokens") or 0))]
        said = reply["choices"][0]["message"]; messages.append(said); calls, done = said.get("tool_calls") or [], None
        for call in calls:
            try: name, a = call["function"]["name"], json.loads(call["function"]["arguments"] or "{}"); answer = "received" if name == "submit_review" else run(name, a)
            except (ValueError, TypeError, AttributeError) as e: name, answer = "", f"not usable: {e}"
            if name == "submit_review": done = a
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": answer})
        if not calls:                                   # some models write the review as text; verdict() checks its form either way
            try: done = json.loads(re.search(r"\{.*\}", said.get("content") or "", re.S)[0])
            except (TypeError, ValueError): messages.append({"role": "user", "content": "Go on, and hand in the review with submit_review."})
        if done is None: continue
        first, out = out is None, check_spec.verdict(text, refuse, person, items, done)
        if not (first and out["review_problems"]): break
        messages.append({"role": "user", "content": "The script can't use this yet. Correct it and submit the whole review once more:\n- " + "\n- ".join(out["review_problems"])})
    print(f"{model}: {turn} turns, {time.time() - began:.0f} s, {used[0]:,} tokens in ({used[1]:,} of them cached), {used[2]:,} out", file=sys.stderr)
    return out or stop(f"no review after {TURNS} turns")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec"); p.add_argument("--base", default="origin/main"); o = p.parse_args(); env = os.environ
    if not (env.get("OPENAI_API_KEY") and env.get("MODEL")): stop("set OPENAI_API_KEY and MODEL, and OPENAI_BASE_URL for any service but OpenAI")
    check_spec.finish(review(o.spec, o.base, env["MODEL"], env.get("OPENAI_BASE_URL") or "https://api.openai.com/v1", env["OPENAI_API_KEY"]))

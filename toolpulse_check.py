#!/usr/bin/env python3
"""Toolpulse check for GitHub Actions (MIT, Avanciq). Standard library only. Reads inputs from TP_* environment variables.
Exit 0 = ok, 1 = failed a rule you switched on, 2 = could not reach Toolpulse. It never runs your code and never sends secrets (only the server name + hash)."""
import json, os, sys, urllib.parse, urllib.request, urllib.error

def env(k, d=""): return os.environ.get(k, d).strip()
def flag(k, d="false"): return env(k, d).lower() in ("1", "true", "yes")
def out(k, v):
    f = os.environ.get("GITHUB_OUTPUT")
    if f: open(f, "a").write(f"{k}={v}\n")
def esc(s): return str(s).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
def summary(md):
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f: open(f, "a").write(md + "\n")

def main():
    server, tool = env("TP_SERVER"), env("TP_TOOL")
    api = (env("TP_API") or "https://toolpulse.avanciq.com").rstrip("/")
    hf = env("TP_HASH_FILE")
    approved = open(hf).read().strip() if hf and os.path.exists(hf) else ""
    q = {"server": server, "fresh": "1"}
    if tool: q["tool"] = tool
    if approved: q["approved_hash"] = approved
    h = {"User-Agent": "toolpulse-github-action/1.0", "Accept": "application/json"}
    if env("TP_KEY"): h["Authorization"] = "Bearer " + env("TP_KEY")
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"{api}/v1/check?" + urllib.parse.urlencode(q), headers=h), timeout=60))
    except urllib.error.HTTPError as e:
        try: msg = json.load(e).get("message")
        except Exception: msg = e.reason
        print(f"::error title=Toolpulse::{esc(msg)}"); return 2
    except Exception as e:
        print(f"::error title=Toolpulse::could not reach Toolpulse ({esc(type(e).__name__)})"); return 2
    fl = r.get("hidden_instruction_flags") or []
    cur = r.get("current_hash") or ""
    chg = (r.get("changed_since") or {})
    out("current-hash", cur); out("flags", len(fl))
    bad = []
    lines = [f"### Toolpulse: {r.get('server', server)}", f"- Works today: {r.get('works_today')}", f"- Tools: {r.get('tools')}", f"- Current hash: `{cur}`", f"- Page: {r.get('page', '')}"]
    if r.get("known") is False: print(f"::notice title=Toolpulse::{esc(r.get('message') or 'not in the log')}"); lines.append("- Not in the Toolpulse log yet.")
    for f in fl:
        print(f"::{'error' if flag('TP_FAIL_FLAGS', 'true') else 'warning'} title=Toolpulse flag in tool {esc(f.get('tool'))}::{esc(f.get('why'))}: {esc((f.get('text') or '')[:300])}")
        lines.append(f"- FLAG `{f.get('tool')}`: {f.get('why')}: `{(f.get('text') or '')[:200]}`")
    if fl and flag("TP_FAIL_FLAGS", "true"): bad.append(f"{len(fl)} hidden-instruction flag(s)")
    if chg.get("changed"):
        print(f"::{'error' if flag('TP_FAIL_CHANGE', 'true') else 'warning'} title=Toolpulse tool change::Tool surface differs from the approved hash in {hf}. Review it, then set update-hash: true or commit {cur}.")
        for c in (chg.get("changes_since") or [])[:10]: print(f"::notice title=Toolpulse change::{esc(c.get('kind'))} {esc(c.get('tool') or '')}")
        lines.append(f"- CHANGED since approved hash `{approved}`")
        if flag("TP_FAIL_CHANGE", "true") and not flag("TP_UPDATE"): bad.append("tool surface changed since the approved hash")
    if r.get("works_today") is False and flag("TP_FAIL_DOWN"): bad.append("server did not answer")
    if flag("TP_UPDATE") and hf and cur and not fl:
        open(hf, "w").write(cur + "\n"); print(f"::notice title=Toolpulse::wrote the current hash to {hf}. Commit it.")
    elif flag("TP_UPDATE") and fl: print("::error title=Toolpulse::not writing the hash while flags are open")
    if flag("TP_UPDATE") and fl: bad.append("flags open, hash not updated")
    if not approved and not flag("TP_UPDATE"): print(f"::notice title=Toolpulse::no approved hash yet. Run once with update-hash: true to start tracking changes ({cur}).")
    summary("\n".join(lines))
    if bad: print("::error title=Toolpulse::" + esc("; ".join(bad))); return 1
    print("Toolpulse: ok"); return 0

if __name__ == "__main__": sys.exit(main())

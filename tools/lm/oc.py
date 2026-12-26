#!/usr/bin/env python
"""Run the local LM Studio model through opencode in a locked-down sandbox, for token-heavy read-and-digest jobs.

  python -I tools/lm/oc.py --name digest1 --prompt-file spec.md --in a.md b.log [--model ID] [--timeout 1800]
  python -I tools/lm/oc.py --name probe --prompt "..." --in file.txt

The sandbox is %TEMP%\\a7r3-oc\\<name>: copies of the inputs in work/in, a private opencode home (xdg/), so the
user's global config, MCP servers (chrome-devtools) and plugins are NOT loaded. Permissions: read, glob, grep, list
only; shell, web, subagents, edits and anything outside the folder are denied, and --auto is never passed.
The model is the one LM Studio has loaded (nothing is ever loaded or swapped from here).
Output: <sandbox>/answer.md (the model's final text), log.txt; one status line is printed.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

LM = "http://127.0.0.1:1234"


def opencode_exe() -> Path:
    cands = sorted(Path(os.environ["APPDATA"], "ai.opencode.desktop", "cli").glob("*/opencode-cli.exe"))
    if not cands:
        sys.exit("opencode-cli.exe not found under %APPDATA%\\ai.opencode.desktop\\cli")
    return cands[-1]


def loaded_model(want=None):
    with urllib.request.urlopen(LM + "/api/v0/models", timeout=10) as r:
        data = json.load(r)["data"]
    live = [m for m in data if m.get("state") == "loaded" and m.get("type") in ("llm", "vlm")]
    if want:
        live = [m for m in live if m["id"] == want]
    if not live:
        sys.exit("no LM Studio model is loaded%s; load one in LM Studio first (this tool never loads or swaps models)" % (" with id %s" % want if want else ""))
    return live[0]["id"], int(live[0].get("loaded_context_length") or 32768)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--in", dest="inputs", nargs="*", default=[])
    ap.add_argument("--model")
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args()
    if bool(a.prompt) == bool(a.prompt_file):
        sys.exit("give exactly one of --prompt / --prompt-file")
    model, ctx = loaded_model(a.model)

    root = Path(os.environ["TEMP"], "a7r3-oc")
    box = (root / a.name).resolve()
    if box.parent != root.resolve():
        sys.exit("bad --name")
    if box.exists():
        shutil.rmtree(box)
    work, cfgdir = box / "work", box / "xdg" / "c" / "opencode"
    (work / "in").mkdir(parents=True)
    cfgdir.mkdir(parents=True)
    for p in a.inputs:
        src = Path(p)
        if src.is_dir():
            shutil.copytree(src, work / "in" / src.name)
        else:
            shutil.copy2(src, work / "in" / src.name)
    (work / "PROMPT.md").write_text(a.prompt if a.prompt else Path(a.prompt_file).read_text(encoding="utf-8"), encoding="utf-8")

    deny = {k: "deny" for k in ("*", "bash", "execute", "edit", "write", "patch", "apply_patch", "multiedit", "webfetch", "websearch", "codesearch", "task", "question", "skill", "lsp", "todowrite", "todoread", "plan_enter", "plan_exit", "external_directory", "doom_loop")}
    cfg = {
        "$schema": "https://opencode.ai/config.json",
        "provider": {"lmstudio": {"name": "LM Studio", "npm": "@ai-sdk/openai-compatible", "options": {"baseURL": LM + "/v1"},
                                  "models": {model: {"name": model, "tool_call": True, "reasoning": True, "limit": {"context": ctx, "output": 8192}}}}},
        "model": "lmstudio/" + model,
        "permission": dict(deny, read="allow", glob="allow", grep="allow", list="allow"),
        "share": "disabled", "autoupdate": False, "snapshot": False,
    }
    (cfgdir / "opencode.jsonc").write_text(json.dumps(cfg, indent=1), encoding="utf-8")

    env = dict(os.environ, XDG_CONFIG_HOME=str(box / "xdg" / "c"), XDG_DATA_HOME=str(box / "xdg" / "d"), XDG_STATE_HOME=str(box / "xdg" / "s"),
               XDG_CACHE_HOME=str(box / "xdg" / "k"), OPENCODE_DISABLE_AUTOUPDATE="1", OPENCODE_DISABLE_MODELS_FETCH="1",
               OPENCODE_DISABLE_CLAUDE_CODE="1", OPENCODE_DISABLE_FILEWATCHER="1")
    msg = "Read PROMPT.md in the current folder and follow it exactly. The input files are in ./in. Reply with the final answer only. Never ask questions and never use the question tool: nobody can answer."
    cmd = [str(opencode_exe()), "run", "--standalone", "--archived", "--title", a.name, "--model", "lmstudio/" + model, msg]
    t0 = time.time()
    # stdin must be closed: `opencode run` appends piped stdin to the message and waits for EOF before it sends anything
    p = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    try:
        out, err = p.communicate(timeout=a.timeout)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)   # also stops the private server child
        out, err = p.communicate()
        rc, err = 124, (err or "") + "\ntimeout"
    (box / "answer.md").write_text(out, encoding="utf-8")
    (box / "log.txt").write_text(err, encoding="utf-8")
    print("%s | rc=%d | %.0fs | answer %d chars | model %s | %s" % (a.name, rc, time.time() - t0, len(out), model, box / "answer.md"))


if __name__ == "__main__":
    main()

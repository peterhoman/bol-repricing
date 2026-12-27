#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wrapper for the Windows Task Scheduler jobs (set up 17 August 2026).

Runs one step of the daily routine, captures everything it printed, and writes
the result to two places:

  logs/automation-YYYY-MM.log   locally, full output, for reading back
  automation_log.json           on GitHub, last 60 runs, compact

The GitHub copy is what matters: it is the only part a fresh chat session can
read without access to this machine, so that's where the morning check looks.

Why a wrapper instead of scheduling the scripts directly: a scheduled task that
fails silently is worse than no scheduled task at all. This records the exit
code and the last lines of output for every run, including crashes, so a failed
night is visible the next morning instead of showing up as "the numbers look
odd".

Usage (called by Task Scheduler, not by hand):
    python src/scheduled_run.py morning|probe_start|probe_check|sync|selftest
"""
import os
import sys
import json
import base64
import subprocess
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")

GITHUB_REPO = os.getenv("GITHUB_REPO")
LOG_DIR = BASE / "logs"
MAX_ENTRIES = 60

# Each task is (script, args). Kept here rather than in the scheduled task
# itself so the schedule never has to be re-registered when a command changes.
TASKS = {
    "morning":     ("match_prices.py", []),
    # Sinds 1/9 margeherstel op ECHTE concurrentprijzen i.p.v. de probe:
    # geen gokwerk, geen 90 minuten wachten, niets terugzetten.
    # Limiet 200 sinds 3/9 (was 40): optimize pakt de EERSTE n uit frozen.json,
    # ongesorteerd, dus met 40 werden elke dag dezelfde 40 van ~160 bekeken en
    # de rest nooit. 200 = alles. Duurt ~2,5 min in plaats van ~1.
    "probe_start": ("probe_recovery.py", ["optimize", "200"]),
    "probe_check": ("probe_recovery.py", ["check"]),
    "sync":        ("sync_buybox.py", []),
}

# Winkel dicht (Peter, 23 sept): beide accounts uit tot za 3 okt (vakantie + leverbelofte). Als ons aanbod
# niet op bol.com staat, ziet de sync bij ALLE bevroren artikelen "koopblok
# kwijt" en ontdooit hij ze allemaal in een keer - daarna zakken ze naar de
# bodem en zijn alle vastgehouden prijzen weg. Optimize zou intussen prijzen
# verhogen die na heropening als "verlies na verhoging" in het geheugen
# belanden. Daarom in dit venster: sync en optimize overslaan (met logregel),
# de snelstart mag draaien (verlaagt alleen, bevriest niets). Na de laatste
# dag gaat alles vanzelf weer aan. Datums aanpassen als Peter andere noemt.
#
# 21 dec 2026 (Peter: "pauzeer de sync maar tot ik aangeef dat we weer op 3-5
# dagen zitten"): levertijd NL en BE tijdelijk 4-8 dagen i.p.v. 3-5 (leverancier
# dicht met de feestdagen). Met een langere levertijd verliezen we koopblokken
# door de LEVERTIJD, niet door de prijs: de sync zou die winnaars ontdooien (dan
# zakken ze naar de bodem) en optimize zou verhogen en een verlies ten onrechte
# aan de prijs toeschrijven. Dus weer hetzelfde venster.
# 22 dec, laat op de avond: Peter heeft de levertijd teruggezet naar 3-5. TOT =
# 23 dec, dus een dag extra: bol verdeelt de koopblokken pas na ~een dag
# opnieuw. Vanaf 24 dec draaien optimize (10:00) en sync (13:30) weer vanzelf.
# De snelstart (08:15, alleen verlagen/bevriezen) en de cloudruns lopen door.
# 27 dec 2026 (Peter: "ja is goed"): opnieuw 4-8 dagen wegens oud en nieuw; Peter zet
# hem wo 30 dec terug op 3-5. TOT = 31 dec (weer een dag extra). Zet Peter hem later
# terug, schuif TOT dan mee naar de dag NA het terugzetten.
from datetime import date as _date
WINKEL_DICHT_VAN = _date(2026, 12, 28)
WINKEL_DICHT_TOT = _date(2026, 12, 31)   # t/m deze dag; de dag erna gaat alles weer aan
WINKEL_DICHT_REDEN = "levertijd tijdelijk 4-8 dagen (oud en nieuw), 30-12 terug naar 3-5; vanaf 01-01 weer normaal"
WINKEL_DICHT_TAKEN = ("probe_start", "sync")


def github_headers():
    return {"Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}",
            "Accept": "application/vnd.github+json"}


def push_log_entry(entry):
    """Append one entry to automation_log.json on GitHub, keeping the last MAX_ENTRIES."""
    api_url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/automation_log.json"
    headers = github_headers()
    try:
        r = requests.get(api_url, headers=headers, timeout=20)
        if r.status_code == 200:
            sha = r.json()["sha"]
            entries = json.loads(base64.b64decode(r.json()["content"]))
            if not isinstance(entries, list):
                entries = []
        else:
            sha, entries = None, []

        entries.append(entry)
        entries = entries[-MAX_ENTRIES:]

        payload = {
            "message": f"Automation log: {entry['task']} {entry['result']}",
            "content": base64.b64encode(
                json.dumps(entries, indent=2).encode("utf-8")).decode("utf-8"),
        }
        if sha:
            payload["sha"] = sha
        put = requests.put(api_url, headers=headers, json=payload, timeout=30)
        return put.status_code in (200, 201)
    except Exception as exc:
        # Never let logging failure mask the actual run - the local log still has it.
        print(f"[LOG] Could not push automation_log.json: {exc}")
        return False


def csv_freshness_note():
    """
    One line for the log saying whether bolcom_productinformatie.csv was
    uploaded today. The morning fast-start is only as good as the list it
    runs on; if Peter uploads after the task has fired (weekends especially),
    the run silently uses yesterday's list. This makes that visible in
    automation_log.json instead of leaving it to guesswork.
    """
    try:
        r = requests.get(
            f"https://api.github.com/repos/{GITHUB_REPO}/commits",
            params={"path": "bolcom_productinformatie.csv", "per_page": 1},
            headers=github_headers(), timeout=20)
        stamp = r.json()[0]["commit"]["committer"]["date"]   # UTC, bv. 2026-08-22T06:12:16Z
        upload_dag = stamp[:10]
        vandaag = datetime.utcnow().strftime("%Y-%m-%d")
        if upload_dag == vandaag:
            return f"[CSV] upload van vandaag ({stamp[11:16]} UTC) - verse lijst"
        return f"[LET OP] CSV is NIET van vandaag (laatste upload {stamp[:16]} UTC) - snelstart draait op de oude lijst"
    except Exception as exc:
        return f"[CSV] uploaddatum niet te bepalen ({exc})"


def run(task_name):
    if task_name == "selftest":
        entry = {
            "task": "selftest",
            "started": datetime.now().isoformat(timespec="seconds"),
            "duration_s": 0,
            "exit_code": 0,
            "result": "ok",
            "summary": ["selftest - scheduler reached the script"],
        }
        LOG_DIR.mkdir(exist_ok=True)
        with open(LOG_DIR / f"automation-{datetime.now():%Y-%m}.log", "a", encoding="utf-8") as fh:
            fh.write(f"\n{'='*70}\n{entry['started']}  SELFTEST ok\n")
        push_log_entry(entry)
        print("selftest ok")
        return 0

    if task_name not in TASKS:
        print(f"Unknown task: {task_name}. Choose from: {', '.join(TASKS)}, selftest")
        return 2

    script, args = TASKS[task_name]
    started = datetime.now()
    if task_name in WINKEL_DICHT_TAKEN and WINKEL_DICHT_VAN <= started.date() <= WINKEL_DICHT_TOT:
        regel = (f"[WINKEL DICHT] {task_name} overgeslagen sinds {WINKEL_DICHT_VAN:%d-%m}: {WINKEL_DICHT_REDEN}"
                 f" - sync zou bevroren winnaars ontdooien, optimize zou verhogen terwijl we zwakker staan."
                 f" Bevroren prijzen blijven staan.")
        entry = {"task": task_name, "started": started.isoformat(timespec="seconds"), "duration_s": 0,
                 "exit_code": 0, "result": "ok", "summary": [regel]}
        LOG_DIR.mkdir(exist_ok=True)
        with open(LOG_DIR / f"automation-{started:%Y-%m}.log", "a", encoding="utf-8") as fh:
            fh.write(f"{chr(10)}{'='*70}{chr(10)}{entry['started']}  {task_name}  exit=0  0s{chr(10)}{'='*70}{chr(10)}{regel}{chr(10)}")
        push_log_entry(entry)
        print(regel)
        return 0
    csv_note = csv_freshness_note() if task_name == "morning" else None
    cmd = [sys.executable, str(BASE / "src" / script)] + args

    try:
        # CREATE_NO_WINDOW: the child must not open a console either. The
        # scheduled task runs under pythonw.exe (no window), but a plain
        # subprocess.run would still pop one up for the child - and a human at
        # the PC closing that window kills the whole tree (0xC000013A,
        # STATUS_CONTROL_C_EXIT) before the log is pushed. BE lost its probe
        # round of 20 August exactly that way.
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.run(cmd, cwd=str(BASE), capture_output=True,
                              text=True, encoding="utf-8", errors="replace",
                              timeout=45 * 60, creationflags=flags)
        output = (proc.stdout or "") + (proc.stderr or "")
        if csv_note:
            output = csv_note + chr(10) + output
        exit_code = proc.returncode
    except subprocess.TimeoutExpired:
        output = "TIMEOUT: script ran longer than 45 minutes and was killed"
        exit_code = -1
    except Exception as exc:
        output = f"CRASH: {exc}"
        exit_code = -2

    duration = int((datetime.now() - started).total_seconds())

    # Keep the lines that actually say something - the [MATCH]/[DONE]/[PROBE]
    # style result lines - so a fresh session can read the outcome without the
    # progress noise.
    interesting = [ln.strip() for ln in output.splitlines()
                   if ln.strip().startswith(("[MATCH]", "[DONE]", "[PROBE]", "[KEPT]",
                                             "[REVERTED]", "[AUTO]", "[ERROR]", "[STOP]",
                                             "[GEWEIGERD]", "[LET OP]", "[AUDIT]",
                                             "[FLOOR]", "[WARN]", "[CSV]", "[OPTIMIZE]", "[VAKANTIE]", "[WINKEL DICHT]", "[FEED-CONTROLE]", "[FEED] B-Living", "TIMEOUT", "CRASH"))]

    entry = {
        "task": task_name,
        "started": started.isoformat(timespec="seconds"),
        "duration_s": duration,
        "exit_code": exit_code,
        "result": "ok" if exit_code == 0 else "FAILED",
        "summary": interesting[-25:],
    }

    LOG_DIR.mkdir(exist_ok=True)
    with open(LOG_DIR / f"automation-{started:%Y-%m}.log", "a", encoding="utf-8") as fh:
        fh.write(f"\n{'='*70}\n{entry['started']}  {task_name}  "
                 f"exit={exit_code}  {duration}s\n{'='*70}\n{output}\n")

    push_log_entry(entry)
    print(f"[{task_name}] exit={exit_code} in {duration}s")
    return exit_code


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(run(sys.argv[1]))

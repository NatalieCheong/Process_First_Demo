"""The showcase as one object: ask, repair, run."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .company import Company, truth
from .process import BASE_STEPS, FINDINGS, IDS, QUESTIONS, handle, repair

MINUTES_BY_HAND, SECONDS_AUTOMATED = 6, 3  # per invoice; stand-in figures, not measurements
LANES = [("By hand", None), ("Automated as it is", "An agent follows the process as written today"),
         ("Fixed, then automated", "An agent follows the process with your repairs")]


class StateError(Exception):
    pass


def _duration(minutes: float) -> str:
    return f"About {round(minutes / 60)} hours" if minutes >= 90 else f"About {max(1, round(minutes))} minutes"


class System:
    def __init__(self, data_dir: str | Path):
        self.dir = Path(data_dir)
        self.company = Company(self.dir)
        self.state_path = self.dir / "state.json"
        self.s = (json.loads(self.state_path.read_text()) if self.state_path.exists()
                  else {"asked": [False] * 3, "fixed": [], "away": False, "last": None})
        self.note: dict | None = None

    def _save(self):
        self.state_path.write_text(json.dumps(self.s))

    def _say(self, text, warn=False):
        self.note = {"text": text, "warn": warn}

    def status(self) -> dict:
        s = self.s
        return {
            "total": len(self.company.invoices()), "wrong": len(truth(self.company)), "away": s["away"],
            "questions": [{"ask": q["ask"], "shows": q["shows"], "answer": q["answer"] if s["asked"][i] else None}
                          for i, q in enumerate(QUESTIONS)],
            # A broken step is only listed once the clerk has been asked the question that reveals it.
            "findings": [{**{k: f[k] for k in ("id", "title", "work", "detail", "act", "done")}, "fixed": f["id"] in s["fixed"]}
                         for f in FINDINGS if s["asked"][f["q"]]],
            "hidden": sum(not s["asked"][f["q"]] for f in FINDINGS),
            "document": [{"text": t, "new": False} for t in BASE_STEPS]
                        + [{"text": f["rule"], "new": True} for f in FINDINGS if f["id"] in s["fixed"]],
            "lanes": [{"name": n, "how": h or ("A stand-in follows the written process" if s["away"]
                                                else "The clerk checks from memory")} for n, h in LANES],
            "last": s["last"], "note": self.note,
        }

    def _done(self) -> dict:
        self._save()
        return self.status()

    # ------------------------------------------------------------------- step 1
    def ask(self, i: int) -> dict:
        if i not in range(3):
            raise StateError("there is no such question")
        self.s["asked"][i] = True
        found = [f["title"].lower() for f in FINDINGS if f["q"] == i]
        self._say(f"The clerk's answer points to {'two broken steps' if len(found) > 1 else 'a broken step'}: "
                  + ", and ".join(found) + ".")
        return self._done()

    # ------------------------------------------------------------------- step 2
    def repair(self, finding: str) -> dict:
        f = next((x for x in FINDINGS if x["id"] == finding), None)
        if f is None or not self.s["asked"][f["q"]]:
            raise StateError("you cannot repair a step you have not found yet")
        if finding in self.s["fixed"]:
            raise StateError("that step is already repaired")
        repair(self.company, finding)
        self.s["fixed"].append(finding)
        self.s["last"] = None
        self._say(f["done"] + " It is now part of the written process.")
        return self._done()

    def set_away(self, away: bool) -> dict:
        self.s["away"], self.s["last"] = bool(away), None
        self._say("The clerk is away. A stand-in handles the invoices by following the written process, without "
                  "the clerk's memory." if away else "The clerk is back at work.")
        return self._done()

    # ------------------------------------------------------------------- step 3
    def run(self) -> dict:
        s, fixed = self.s, set(self.s["fixed"])
        answer, n = truth(self.company), len(self.company.invoices())
        runs = [handle(self.company, fixed, with_memory=not s["away"]),  # by hand
                handle(self.company, set(), with_memory=False),           # automated as it is: the four original steps
                handle(self.company, fixed, with_memory=False)]            # automated with the repairs so far
        lanes = []
        for lane, decisions in enumerate(runs):
            items = [{"wrong": d["id"] in answer, "caught": bool(d["held"])} for d in decisions]
            paid_wrong = [d for d in decisions if d["id"] in answer and not d["held"]]
            lanes.append({
                "handled": n, "held": sum(i["caught"] for i in items), "wrong_paid": len(paid_wrong),
                "wrong_value": round(sum(d["value"] for d in paid_wrong), 2),
                "held_in_error": sum(1 for d in decisions if d["held"] and d["id"] not in answer),
                "time": _duration(n * MINUTES_BY_HAND if lane == 0 else n * SECONDS_AUTOMATED / 60), "items": items})
        s["last"] = lanes
        a, b = lanes[1]["wrong_paid"], lanes[2]["wrong_paid"]
        if b == 0:
            self._say("With every repair made, the automated process is as fast as before and pays no wrong invoice. "
                      "Fix it first, then let it run.")
        elif b == a:
            self._say(f"Automated as it is, the process paid {a} wrong invoices. Nothing looked broken and the work moved "
                      "faster than ever. Your repaired lane is no better yet, because nothing has been repaired.", True)
        else:
            self._say(f"Automated as it is, the process paid {a} wrong invoices. With your repairs so far it paid {b}. "
                      "Each repair closes one gap.", True)
        return self._done()


def reset(data_dir: str | Path) -> System:
    shutil.rmtree(data_dir, ignore_errors=True)
    system = System(data_dir)
    system._say("Start by running the month, or by asking the clerk the three questions.")
    return system

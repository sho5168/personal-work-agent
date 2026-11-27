"""Collect the weekly report from the shared Markdown checklist."""
import argparse
from datetime import date, datetime, timedelta
import json
from pathlib import Path

from task_memory import snapshot


def collect(tasks, as_of, week_start, evidence):
    if week_start.weekday() != 0 or week_start > as_of:
        raise ValueError("集計開始日には集計日以前の月曜日を指定してください")
    next_week = week_start + timedelta(days=7)
    end = min(as_of, next_week - timedelta(days=1))
    report = {"period": [week_start.isoformat(), end.isoformat()], "as_of": as_of.isoformat(),
              "completed": [], "in_progress": [], "waiting": [], "next_week": [], "unconfirmed": []}
    for task in tasks:
        item = {field: task[field] for field in ("id", "title", "project", "source", "due")}
        if task["status"] == "done":
            proof = evidence.get(task["id"])
            dates = {line.removeprefix("完了日: ") for line in task.get("annotations", [])
                     if line.startswith("完了日: ")}
            if proof:
                if not proof["source"].strip():
                    raise ValueError("完了日の根拠を指定してください")
                dates.add(proof["date"])
            try:
                completed = date.fromisoformat(next(iter(dates))) if len(dates) == 1 else None
            except ValueError:
                completed = None
            if completed is None or completed > as_of:
                report["unconfirmed"].append(dict(item, reason="完了日が未確認または不一致"))
            elif week_start <= completed <= end:
                report["completed"].append(dict(item, completed_on=completed.isoformat(),
                                                completion_source=proof["source"] if proof else item["source"]))
        if task["status"] in ("doing", "waiting"):
            report["in_progress" if task["status"] == "doing" else "waiting"].append(item)
        if task["status"] in ("todo", "doing", "waiting"):
            try:
                due = date.fromisoformat(task["due"]) if task["due"] else None
            except ValueError:
                due = None
            if due is None:
                report["unconfirmed"].append(dict(item, reason="期限が未確認"))
            elif next_week <= due < next_week + timedelta(days=7):
                report["next_week"].append(item)
    report["counts"] = {name: len(rows) for name, rows in report.items() if isinstance(rows, list) and name != "period"}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--week-start", type=date.fromisoformat)
    parser.add_argument("--completion-evidence", type=Path)
    args = parser.parse_args()
    try:
        as_of = datetime.fromisoformat(args.as_of)
        if as_of.tzinfo is None:
            raise ValueError("集計時点にはタイムゾーンが必要です")
        today = as_of.date()
        start = args.week_start or today - timedelta(days=today.weekday())
        evidence = (json.loads(args.completion_evidence.read_text(encoding="utf-8-sig"))
                    if args.completion_evidence else {})
        _, state = snapshot(args.tasks)
        result = collect(state["tasks"], today, start, evidence)
        result["as_of"] = as_of.isoformat()
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()

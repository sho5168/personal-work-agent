"""Validate paginated watch results and save candidates with their checkpoints.

Source names come from the configured services (work_config.services(): chat / mail). With none configured the
commands stop with a message asking the user to choose them (work_config.ServicesNotSet). A chat source X also has the personal sources X-mentions and X-dm.
Messages from any chat service are normalised by the agent to the shape the Slack target used
(channel, channel_type = public_channel | im, recipient, sender).
"""
import argparse
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

from checked_storage import lock, write_checked
import work_config
from task_memory import snapshot as task_snapshot

MENTIONS, DM = "-mentions", "-dm"


def chat_sources():
    return work_config.watch_sources()["chat"]


def personal_sources():
    return tuple(name + suffix for name in chat_sources() for suffix in (MENTIONS, DM))


def is_chat(name):
    return name in chat_sources()


def base_source(name):
    """本人宛ての確認範囲（X-mentions・X-dm）から元のチャット名 X を得る。"""
    for suffix in (MENTIONS, DM):
        if name.endswith(suffix) and name[:-len(suffix)] in chat_sources():
            return name[:-len(suffix)]
    return name


def key(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def instant(value):
    if not isinstance(value, str):
        raise ValueError("日時にはタイムゾーン付きのISO 8601文字列が必要です")
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("日時にはタイムゾーンが必要です")
    return result.astimezone(timezone.utc)


def target_id(target):
    if (not isinstance(target, list) or len(target) not in (3, 4)
            or not all(isinstance(part, str) and part.strip() for part in target)
            or target[0] not in (*work_config.watch_sources()["all"], *personal_sources())
            or (len(target) == 4 and not is_chat(target[0]))):
        raise ValueError("対象にはサービス・アカウント・対象IDが必要です")
    return key(target)


def load_state(path):
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None, {"version": 1, "checkpoints": {}, "candidates": {}}
    state = json.loads(raw)
    if state["version"] != 1:
        raise ValueError("未対応の確認ログ形式です")
    return sha256(raw).hexdigest(), state


def plan(path, config, until):
    revision, state = load_state(path)
    upper = instant(until)
    if not config["targets"]:
        raise ValueError("確認対象を1件以上指定してください")
    targets = {}
    for item in config["targets"]:
        target = item["target"]
        identifier = target_id(target)
        if identifier in targets:
            raise ValueError("同じ確認対象が複数指定されています")
        targets[identifier] = (target, item["since"])
    for candidate in state["candidates"].values():
        parent = candidate.get("follow_thread")
        channel = candidate["target"]
        if parent and (target_id(channel) in targets or target_id(candidate.get("watch_target", channel)) in targets):
            thread = [*channel, parent]
            if thread not in config.get("closed_threads", []):
                targets.setdefault(target_id(thread), (thread, candidate["time"]))
    windows = []
    minutes = config.get("overlap_minutes", 10)
    if type(minutes) is not int or not 0 <= minutes <= 1440:
        raise ValueError("重複取得の分数は0〜1440の整数で指定してください")
    for identifier, (target, since) in targets.items():
        floor = instant(since)
        checkpoint = instant(state["checkpoints"].get(identifier, since))
        if max(floor, checkpoint) > upper:
            raise ValueError("確認開始時点が終了時点より後です")
        lower = max(floor, checkpoint - timedelta(minutes=minutes))
        windows.append({"target": target, "since": lower.isoformat(), "until": upper.isoformat()})
    return {"revision": revision, "windows": windows}


def message_candidate(target, message, known):
    identifier = message["id"]
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError("メッセージIDが必要です")
    watch_target = target
    if target[0] in personal_sources():
        channel = message["channel"]
        mentions = target[0].endswith(MENTIONS)
        if (not isinstance(channel, str) or not channel.strip()
                or message["recipient"] != target[2]
                or message["channel_type"] != ("public_channel" if mentions else "im")
                or (not mentions and message["sender"] == target[2])):
            raise ValueError("チャットの投稿が指定した本人向けの確認範囲と一致しません")
        target = [base_source(target[0]), target[1], channel]
    # メールのフォルダとチャットのスレッドの入口が違っても、同じ投稿は同じIDになる。
    scope = target[:3] if is_chat(target[0]) else target[:2]
    identity = sha256(key([*scope, identifier]).encode()).hexdigest()
    previous = known.get(identity)
    if message.get("candidate") is None:
        return identity, previous
    content = message["candidate"]
    kind, summary = content["kind"], content["summary"]
    if kind not in ("要返信", "新規依頼", "期限や担当の変更") or not isinstance(summary, str) or not summary.strip():
        raise ValueError("候補の区分と要約を確認してください")
    candidate = {"id": identity, "target": target, "message_id": identifier,
                 "time": instant(message["time"]).isoformat(), "kind": kind, "summary": summary}
    for field in ("link", "due", "task_id"):
        if content.get(field) is not None:
            if not isinstance(content[field], str):
                raise ValueError(f"{field} は文字列で指定してください")
            candidate[field] = content[field]
        elif previous and field in previous:
            candidate[field] = previous[field]
    if "signal" in content:
        if content["signal"] != "reply-received":
            raise ValueError("候補のsignalはreply-receivedを指定してください")
        candidate["signal"] = content["signal"]
    elif previous and "signal" in previous:
        candidate["signal"] = previous["signal"]
    if "task_exemption" in content:
        reason = content["task_exemption"]
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("タスク登録を省く承認済みの理由を指定してください")
        candidate["task_exemption"] = reason.strip()
    if watch_target[0] in personal_sources():
        candidate["watch_target"] = watch_target
    elif previous and "watch_target" in previous:
        candidate["watch_target"] = previous["watch_target"]
    if content.get("follow_thread") is True:
        if not is_chat(target[0]) or len(target) != 3:
            raise ValueError("継続対象はチャットの親投稿から登録してください")
        candidate["follow_thread"] = identifier
    elif previous and previous.get("follow_thread"):
        candidate["follow_thread"] = previous["follow_thread"]
        candidate["target"] = previous["target"]
    return identity, candidate


def seed(path, config, entries):
    """Import a reviewed subset of the old log into an unused JSON log."""
    with lock(path.with_suffix(".lock")):
        revision, state = load_state(path)
        if revision is not None:
            raise ValueError("移行先には未使用の確認ログを指定してください")
        targets = {target_id(item["target"]): instant(item["since"]) for item in config["targets"]}
        if not entries:
            raise ValueError("確認済みの移行対象を指定してください")
        for entry in entries:
            target = entry["target"]
            identifier = target_id(target)
            upper = instant(entry["checked_until"])
            if identifier not in targets or identifier in state["checkpoints"] or upper < targets[identifier]:
                raise ValueError("移行対象または確認済み時点が設定と一致しません")
            state["checkpoints"][identifier] = upper.isoformat()
            for message in entry["candidates"]:
                if instant(message["time"]) > upper or message.get("candidate") is None:
                    raise ValueError("候補の日時または内容が移行記録と一致しません")
                key_, candidate = message_candidate(target, message, state["candidates"])
                state["candidates"][key_] = candidate
        write_checked(path, state_bytes(state), None)
        return {"imported_targets": len(state["checkpoints"]),
                "imported_candidates": len(state["candidates"])}


def state_bytes(state):
    return (json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def apply_pages(window, pages, candidates, actionable):
    expected = None
    seen = set()
    lower, upper = instant(window["since"]), instant(window["until"])
    for index, page in enumerate(pages):
        if key(page["cursor"]) != key(expected):
            raise ValueError("取得ページの順序を確認できません")
        for message in page["messages"]:
            timestamp = instant(message["time"])
            if not lower <= timestamp <= upper:
                raise ValueError("取得結果に対象期間外のメッセージがあります")
            identity, candidate = message_candidate(window["target"], message, candidates)
            if candidate is not None:
                candidates[identity] = candidate
                if message.get("candidate") is not None:
                    actionable.add(identity)
        expected = page["next_cursor"]
        if expected is None:
            if index + 1 != len(pages):
                raise ValueError("最終ページの後に取得結果があります")
            return True
        if (type(expected) not in (str, int) or expected == ""
                or key(expected) in seen):
            raise ValueError("次ページの識別子が無効または重複しています")
        seen.add(key(expected))
    return False


def commit(path, config, until, revision, results, *, preview=False, task_source=None):
    with (nullcontext() if preview else lock(path.with_suffix(".lock"))):
        current = plan(path, config, until)
        if current["revision"] != revision:
            raise ValueError("確認ログが変更されました。取得計画からやり直してください")
        snapshot, state = load_state(path)
        if snapshot != revision:
            raise ValueError("確認ログが変更されました。取得計画からやり直してください")
        windows = {target_id(window["target"]): window for window in current["windows"]}
        pages_by_target = {}
        for result in results:
            identifier = target_id(result["target"])
            if identifier not in windows or identifier in pages_by_target:
                raise ValueError("未指定または重複した対象の取得結果です")
            window = windows[identifier]
            if any(instant(result[field]) != instant(window[field]) for field in ("since", "until")):
                raise ValueError("取得期間が計画と一致しません")
            pages_by_target[identifier] = result["pages"]
        candidates = state["candidates"]
        before = candidates.copy()
        task_ids = None
        if task_source is not None:
            _, task_data = task_snapshot(task_source)
            task_ids = {task["id"] for task in task_data["tasks"]}
        completed, incomplete = [], []
        pending = state.get("pending_tasks", {})
        for identifier, window in windows.items():
            actionable = set(pending.get(identifier, []))
            complete = apply_pages(window, pages_by_target.get(identifier, []), candidates, actionable)
            if task_ids is not None:
                unresolved = sorted(identity for identity in actionable
                                    if not candidates[identity].get("task_exemption")
                                    and candidates[identity].get("task_id") not in task_ids)
                if unresolved:
                    pending[identifier] = unresolved
                    complete = False
                else:
                    pending.pop(identifier, None)
            elif identifier in pending:
                complete = False
            if complete:
                state["checkpoints"][identifier] = window["until"]
                completed.append(window["target"])
            else:
                incomplete.append(window["target"])
        if pending:
            state["pending_tasks"] = pending
        else:
            state.pop("pending_tasks", None)
        content = state_bytes(state)
        if not preview and sha256(content).hexdigest() != revision:
            write_checked(path, content, revision)
        changed = [candidate for identity, candidate in candidates.items() if before.get(identity) != candidate]
        return {"completed": completed, "incomplete": incomplete, "changed_candidates": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("plan", "preview", "commit", "seed"))
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--task-source", type=Path, help="Require a saved task ID before advancing an automated watch")
    parser.add_argument("input", type=Path, help="Fixed upper timestamp and, for commit, page results in JSON")
    args = parser.parse_args()
    try:
        if not args.state.is_absolute() or args.state.suffix.lower() != ".json":
            raise ValueError("確認ログにはJSONファイルの絶対パスを指定してください")
        if args.task_source is not None and (args.operation != "commit" or not args.task_source.is_absolute()):
            raise ValueError("タスク正本の絶対パスは commit で指定してください")
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        request = json.loads(args.input.read_text(encoding="utf-8-sig"))
        if args.operation == "plan":
            result = plan(args.state, config, request["until"])
        elif args.operation == "seed":
            result = seed(args.state, config, request["entries"])
        else:
            result = commit(args.state, config, request["until"], request["revision"], request["results"],
                            preview=args.operation == "preview", task_source=args.task_source)
        print(json.dumps(result, ensure_ascii=False))
    except work_config.ServicesNotSet as error:
        print(str(error), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

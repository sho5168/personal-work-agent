"""Collect local configuration and maintain a review queue for agent improvements.

Host-specific locations (installed plugin, release ZIPs, automations) come from work_host.py (claude-code or codex).
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tomllib
from zipfile import ZipFile

# Run directly from the development tree as well as from the extracted ZIP.
if not Path(__file__).with_name("checked_storage.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from checked_storage import lock, write_checked
import work_host


KINDS = {"model", "retire-skill", "new-skill", "fix-skill"}
TRANSITIONS = {
    "pending": {"shown", "approved", "declined"},
    "shown": {"approved", "declined"},
    "approved": {"tested", "applied", "declined"},
    "tested": {"tested", "applied", "declined"},
    "declined": set(), "applied": set(),
}


def digest(path):
    with path.open("rb") as stream:
        return sha256(stream.read()).hexdigest()


MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json")


def manifest_name(files):
    """配布物のマニフェストの相対パス（直下の plugin.json か、.claude-plugin／.codex-plugin の中）。"""
    return next((path for path in MANIFESTS if path in files), None)


def bundle_files(archive):
    names = {member.split("/")[0] for member in archive.namelist()
             if member.count("/") >= 1 and member.split("/", 1)[1] in MANIFESTS}
    if len(names) != 1:
        raise ValueError("配布ファイルのマニフェストを1つだけ含む形にしてください")
    name, = names
    prefix = name + "/"
    files = {member[len(prefix):]: member for member in archive.namelist()
             if member.startswith(prefix) and not member.endswith("/")}
    manifest = json.loads(archive.read(files[manifest_name(files)]))
    if manifest["name"] != name:
        raise ValueError("配布ファイルとマニフェストの名前が一致しません")
    return manifest, files


def compare_install(bundle, installed):
    bundle_hash = digest(bundle)
    with ZipFile(bundle) as archive:
        manifest, files = bundle_files(archive)
        expected = {relative: sha256(archive.read(member)).hexdigest() for relative, member in files.items()}
    present = {}
    for path in installed.rglob("*"):
        relative = path.relative_to(installed)
        if path.is_file() and "__pycache__" not in relative.parts:
            present[relative.as_posix()] = digest(path)
    differences = sorted(key for key in expected.keys() | present.keys() if expected.get(key) != present.get(key))
    installed_version = None
    marker = manifest_name(present)
    if marker and marker not in differences:
        installed_version = manifest["version"]
    return {"version": manifest["version"], "installed_version": installed_version, "bundle_sha256": bundle_hash,
            "installed": str(installed), "files": len(expected), "differences": differences}


def inventory(home, reference_files, bundle, installed=None):
    context = [(str(p), p.read_text(encoding="utf-8-sig")) for p in reference_files]
    jobs, notes = [], []
    if not work_host.automation_files(home):
        notes.append("定期実行の定義ファイルは見つかりませんでした（%s ではローカルの一覧が無い場合があります）。"
                     "定期実行側の参照版は未確認です" % work_host.display())
    for path in work_host.automation_files(home):
        item = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        if item.get("status") != "ACTIVE":
            continue
        prompt = item.get("prompt", "")
        fields = ("name", "kind", "model", "reasoning_effort")
        versions = sorted(set(re.findall(r"(?:work-agent-|work-agent[/\\])([0-9]+\.[0-9]+\.[0-9]+)", prompt)))
        releases = work_host.releases_dir()
        archives = [releases / version / f"work-agent-{version}.zip" for version in versions] if releases else []
        jobs.append(dict(id=path.parent.name, **{field: item.get(field) for field in fields},
                         plugin_versions=versions,
                         release_sha256={p.name: digest(p) if p.is_file() else None for p in archives}))
        context.append((str(path), prompt))
    paths = {}
    with ZipFile(bundle) as archive:
        manifest, files = bundle_files(archive)
        for relative, member in files.items():
            parts = relative.split("/")
            if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
                source = f"{bundle}!/{member}"
                paths[parts[1]] = [(source, True)]
                context.append((source, archive.read(member).decode("utf-8-sig").partition("\n---")[2]))
    if installed is not None:
        for path in sorted((installed / "skills").glob("*/SKILL.md")):
            paths.setdefault(path.parent.name, []).append((str(path), True))
            context.append((str(path), path.read_text(encoding="utf-8-sig").partition("\n---")[2]))
    for path in sorted((Path(home) / "skills").glob("*/SKILL.md")):
        paths.setdefault(path.parent.name, []).append((str(path), False))
        context.append((str(path), path.read_text(encoding="utf-8-sig").partition("\n---")[2]))
    skills = []
    for name, sources in sorted(paths.items()):
        own = [source for source, _ in sources]
        pattern = re.compile(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])")
        references = [source for source, body in context if source not in own and pattern.search(body)]
        skills.append({"name": name, "path": own[-1], "sources": own,
                       "bundled": any(in_bundle for _, in_bundle in sources),
                       "references": references, "usage": "unverified"})
    return {"automations": jobs, "skills": skills, "bundle_version": manifest["version"],
            "bundle_sha256": digest(bundle),
            "installation": compare_install(bundle, installed) if installed is not None else None,
            "host": work_host.name(), "notes": notes,
            "covered_references": [source for source, _ in context]}


def load(path):
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None, {"version": 1, "items": {}}
    state = json.loads(raw)
    if state["version"] != 1:
        raise ValueError("未対応の改善一覧です")
    return sha256(raw).hexdigest(), state


def text(value, maximum=400):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or any(c in value for c in "\r\n"):
        raise ValueError("改善案には短い項目と参照先を指定してください")
    return value.strip()


def observe(items, request):
    kind = request["kind"]
    if kind not in KINDS:
        raise ValueError("未対応の改善種別です")
    target, evidence = text(request["target"]), text(request["evidence"], 1000)
    issue = text(request["issue"]) if "issue" in request else None
    identity = f"{kind}\n{target}" if issue is None else f"{kind}\n{target}\n{issue}"
    identifier = sha256(identity.encode()).hexdigest()[:16]
    item = items.get(identifier)
    observation = None
    if "observation" in request:
        observation = {field: text(request["observation"][field], 1000)
                       for field in ("version", "expected", "actual", "conditions", "chat")}
        for field in ("turn", "work"):
            if field in request["observation"]:
                observation[field] = text(request["observation"][field], 1000)
    duplicate = item is not None and evidence in item["evidence"]
    observations = item.get("observations", {}) if item else {}
    key = (sha256(json.dumps([observation.get(field) for field in ("version", "chat", "turn")]).encode()).hexdigest()
           if observation else None)
    matching = next((old for old in observations.values()
                     if observation and (old["version"], old["chat"], old.get("turn")) ==
                     (observation["version"], observation["chat"], observation.get("turn"))), None)
    repeated = duplicate if observation is None else matching is not None
    verified_version = observation["version"] if observation else None
    verified_here = item and item.get("verified") and item.get("verified_version") == verified_version
    if repeated and (request.get("verified") is not True or verified_here):
        return item
    if item and item["status"] in {"approved", "tested"}:
        raise ValueError("承認した案を確定してから、新しい根拠を記録してください")
    item = items.setdefault(identifier, {"id": identifier, "kind": kind, "target": target,
                                        "evidence": [], "status": "pending", "history": []})
    proposal = text(request["proposal"])
    if item.get("proposal") != proposal:
        item.pop("verified", None)
        item.pop("verified_version", None)
    item["status"] = "pending"
    if not duplicate:
        item["evidence"].append(evidence)
    if issue is not None:
        item["issue"] = issue
    if observation:
        item.setdefault("observations", {})[key] = {**observation, "evidence": evidence}
        item["current_version"] = observation["version"]
    item["proposal"] = proposal
    if request.get("verified") is True:
        item["verified"] = True
        item["verified_version"] = verified_version
    return item


def observations_by_version(item):
    groups = {}
    for observation in item.get("observations", {}).values():
        current = groups.setdefault(observation["version"], {"chats": set(), "works": set(), "turns": set()})
        current["chats"].add(observation["chat"])
        current["works"].add(observation.get("work") or observation.get("evidence") or observation["chat"])
        if observation.get("turn"):
            current["turns"].add((observation["chat"], observation["turn"]))
    return {version: {key: len(values) for key, values in counts.items()} for version, counts in groups.items()}


def ready(item):
    kind = item["kind"]
    if kind not in {"new-skill", "fix-skill"}:
        return item.get("verified", False)
    version = item.get("current_version")
    counts = observations_by_version(item).get(version, {})
    repeated = counts.get("chats", 0) >= 2 and counts.get("works", 0) >= 2
    verified = item.get("verified", False) and item.get("verified_version") == version
    return repeated or (kind == "fix-skill" and verified)


def change_status(items, request):
    item = items[request["id"]]
    status = request["status"]
    if status not in TRANSITIONS[item["status"]] or (status == "approved" and not ready(item)):
        raise ValueError("この状態では指定された変更を確定できません")
    skill_change = item["kind"] in {"new-skill", "fix-skill"}
    if status != "shown":
        entry = {"status": status, "evidence": text(request["evidence"], 1000)}
        if status == "tested":
            if not skill_change or request.get("test_verdict") != "pass":
                raise ValueError("スキルの試験合格記録が必要です")
            bundle = Path(request["bundle"])
            with ZipFile(bundle) as archive:
                manifest, files = bundle_files(archive)
                if f"skills/{item['target']}/SKILL.md" not in files:
                    raise ValueError("試験した配布ファイルに対象スキルがありません")
            evidence = Path(entry["evidence"])
            if not evidence.is_absolute() or not evidence.is_file():
                raise ValueError("合否の根拠ファイルの絶対パスを指定してください")
            entry.update(test_verdict="pass", case=text(request["case"]), version=manifest["version"],
                         evidence_sha256=digest(evidence),
                         bundle_sha256=digest(bundle))
        if status == "applied" and skill_change:
            if item["status"] != "tested":
                raise ValueError("先に試験の合格を記録してください")
            tested = item["history"][-1]
            installed = Path(request["installed"])
            home = Path(request.get("home") or request.get("codex_home") or work_host.home())
            runtime = work_host.plugin_root(home)
            configured = work_host.configured_install()
            from_setting = configured is not None and installed.resolve() == configured.resolve()
            if (not (from_setting or installed.resolve().is_relative_to(runtime.resolve())) or not installed.is_dir()
                    or installed.name != tested["version"]
                    or not (from_setting or installed.parent.name in work_host.plugin_names())):
                raise ValueError("実際の%sの導入先を指定してください（設定の plugin_install_dir でも指定できます）" % work_host.display())
            checked = compare_install(Path(request["bundle"]), installed)
            if (checked["differences"] or checked["version"] != tested["version"]
                    or checked["bundle_sha256"] != tested["bundle_sha256"]):
                raise ValueError("試験した配布ファイルと導入版が一致しません")
            entry.update(checked)
        item["history"].append(entry)
    item["status"] = status
    return item


def record_outcome(state, request):
    outcome = {key: text(request[key], 1000) for key in ("skill", "version", "check", "work", "evidence")}
    outcome["result"] = request["result"]
    corrections = request.get("corrections", 0)
    if outcome["result"] not in {"passed", "corrected", "unknown"}:
        raise ValueError("結果はpassed、corrected、unknownで指定してください")
    if type(corrections) is not int or corrections < 0 or (corrections != 0) != (outcome["result"] == "corrected"):
        raise ValueError("人が修正した回数が結果と一致しません")
    outcome["corrections"] = corrections
    identifier = sha256(json.dumps([outcome[k] for k in ("skill", "version", "check", "work")]).encode()).hexdigest()
    outcomes = state.setdefault("outcomes", {})
    previous = outcomes.get(identifier)
    if previous and previous != outcome and previous["result"] != "unknown":
        raise ValueError("この仕事の評価は既に確定されています")
    outcomes[identifier] = outcome
    return outcome


def outcome_metrics(state, skill, check, versions):
    totals = {}
    for version in versions:
        rows = [row for row in state.get("outcomes", {}).values()
                if (row["skill"], row["check"], row["version"]) == (skill, check, version)]
        assessed = sum(row["result"] != "unknown" for row in rows)
        corrected = sum(row["result"] == "corrected" for row in rows)
        totals[version] = {"assessed": assessed, "unknown": len(rows) - assessed, "corrected": corrected,
                           "corrections": sum(row["corrections"] for row in rows),
                           "correction_rate": corrected / assessed if assessed else None}
    return {"skill": skill, "check": check, "versions": totals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    scan = commands.add_parser("inventory")
    scan.add_argument("--home", "--codex-home", dest="home", type=Path, help="host の設定フォルダ（既定は host ごと）")
    scan.add_argument("--refs", type=Path, nargs="*", default=[])
    scan.add_argument("--bundle", type=Path, required=True)
    scan.add_argument("--installed", type=Path)
    check = commands.add_parser("check-install")
    check.add_argument("--bundle", type=Path, required=True)
    check.add_argument("--installed", type=Path, help="導入先のフォルダ。省略すると host の導入先から探す")
    commands.add_parser("find-install")
    migrate = commands.add_parser("migrate")
    migrate.add_argument("--ledger", type=Path, required=True)
    migrate.add_argument("--previous", type=Path, required=True)
    metrics = commands.add_parser("metrics")
    metrics.add_argument("--ledger", type=Path, required=True)
    metrics.add_argument("--skill", required=True)
    metrics.add_argument("--check", required=True)
    metrics.add_argument("--version", action="append", required=True)
    for operation in ("list", "observe", "status", "record-outcome"):
        sub = commands.add_parser(operation)
        sub.add_argument("--ledger", type=Path, required=True)
        if operation == "list":
            sub.add_argument("--all", action="store_true", help="Include pending items with insufficient evidence.")
        else:
            sub.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        if args.operation == "inventory":
            installed = args.installed or next(iter(work_host.find_installed()), None)
            print(json.dumps(inventory(args.home or work_host.home(), args.refs, args.bundle, installed), ensure_ascii=False))
            return
        if args.operation == "find-install":
            print(json.dumps({"host": work_host.name(), "root": str(work_host.plugin_root()),
                              "installed": [str(path) for path in work_host.find_installed()]}, ensure_ascii=False))
            return
        if args.operation == "check-install":
            installed = args.installed or next(iter(work_host.find_installed()), None)
            if installed is None:
                raise ValueError("導入先を見つけられません。--installed か設定の plugin_install_dir で指定してください")
            report = compare_install(args.bundle, installed)
            print(json.dumps(report, ensure_ascii=False))
            parser.exit(1 if report["differences"] else 0)
        if not args.ledger.is_absolute() or args.ledger.suffix.lower() != ".json":
            raise ValueError("改善一覧のJSONファイルの絶対パスを指定してください")
        if args.operation == "migrate":
            if args.ledger.resolve() == args.previous.resolve():
                raise ValueError("旧台帳と新台帳は別のファイルを指定してください")
            with lock(args.previous.with_suffix(".lock")), lock(args.ledger.with_suffix(".lock")):
                revision, _ = load(args.previous)
                if revision is None:
                    raise FileNotFoundError(args.previous)
                raw = args.previous.read_bytes()
                if sha256(raw).hexdigest() != revision:
                    raise ValueError("旧台帳が移行中に更新されました")
                if not args.ledger.exists():
                    write_checked(args.ledger, raw, None)
                if args.ledger.read_bytes() != raw:
                    raise ValueError("新台帳には別の内容が保存されています")
            result = {"migrated": True, "items": len(load(args.ledger)[1]["items"])}
        elif args.operation == "metrics":
            _, state = load(args.ledger)
            result = outcome_metrics(state, args.skill, args.check, args.version)
        elif args.operation == "list":
            _, state = load(args.ledger)
            items = state["items"].values()
            priority = {"model": 0, "fix-skill": 1, "new-skill": 2, "retire-skill": 3}
            pending = sorted((i for i in items if i["status"] == "pending" and (args.all or ready(i))),
                             key=lambda i: (priority[i["kind"]],
                                            -observations_by_version(i).get(i.get("current_version"), {}).get("works", 0),
                                            i["id"]))
            result = {"pending": [{**i, "observations_by_version": observations_by_version(i)}
                                  for i in (pending if args.all else pending[:3])],
                      "remaining": 0 if args.all else max(0, len(pending) - 3)}
            if args.all:
                result["tracked"] = [{**i, "observations_by_version": observations_by_version(i)}
                                     for i in items if i["status"] != "pending"]
        else:
            request = json.loads(args.input.read_text(encoding="utf-8-sig"))
            with lock(args.ledger.with_suffix(".lock")):
                revision, state = load(args.ledger)
                if args.operation == "record-outcome":
                    result = record_outcome(state, request)
                else:
                    result = (observe if args.operation == "observe" else change_status)(state["items"], request)
                raw = (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode()
                if sha256(raw).hexdigest() != revision:
                    write_checked(args.ledger, raw, revision)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, KeyError, TypeError, ValueError) as error:  # work_host.HostError は ValueError
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()

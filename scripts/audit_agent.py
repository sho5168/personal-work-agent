"""業務スキルの監査係（Codex のカスタムエージェント）を、~/.codex/agents/ へ写す。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/audit_agent.py status --host codex     # 入っているか・古いか・自分で直されているかを見る（書かない）
    python -X utf8 scripts/audit_agent.py install --host codex    # 無いとき、またはこのプラグインが前に写した古い版のままのときだけ写す

- 雛形は templates/codex/agents/pwa-auditor.toml。置き場は <CODEX_HOME か ~/.codex>/agents/pwa-auditor.toml。
- 写した版には、先頭の行を `# pwa-managed: pwa-auditor v<番号> sha256=<その下の中身の sha256>` にする。あとで、この印があり、かつ印の sha256 が
  いまの中身と合っていれば「このプラグインが写したままの古い版」とみなして、新しい版へ置き換える（置き換える前に <CODEX_HOME>/personal-work-agent/backups/ へ控えを取る）。
- 印が無い・印の sha256 が合わない（自分で直した）・同じ名前の別のファイルは、上書きしない（state が modified・foreign。何もしない）。
- model の行は、雛形の {{model}} を scripts/model_catalog.py の対応表（codex の軽い）で埋めて書く。対応表が変わると、写したままの版は outdated になり、
  セッション開始の upkeep（upkeep.py。codex のときだけ）が refresh() で、控えを取って置き換える（無い・自分で直したものには何もしない）。
- 出力は JSON（契約 audit_agent/1）: state（absent・current・outdated・modified・foreign）・path・action（install のとき。installed・updated・unchanged・skipped）・backup。
  終了コードは、成功・何もしない（skipped を含む）が 0、書き込みに失敗したときが 1、引数の誤りが 2。
- Claude Code・Antigravity の監査係は、プラグインの agents/ のファイル（claude-agents/・agents/）で、写さなくてよい。--host は codex だけ。
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import model_catalog

CONTRACT = 'audit_agent/1'
AGENT_FILE = 'pwa-auditor.toml'
MARK = re.compile(r'^# pwa-managed: pwa-auditor v(\d+)(?: sha256=([0-9a-f]{64}))?\s*$')
HOSTS = ('codex',)


def template_path():
    return Path(__file__).resolve().parent.parent / 'templates' / 'codex' / 'agents' / AGENT_FILE


def codex_home():
    return Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')


def target_path():
    return codex_home() / 'agents' / AGENT_FILE


def split_text(text):
    """(先頭の行, その下の中身)。改行は \\n にそろえる。"""
    text = text.replace('\r\n', '\n')
    head, _, body = text.partition('\n')
    return head, body


def digest(body):
    return hashlib.sha256(body.encode('utf-8')).hexdigest()


def fill(body):
    """雛形の {{model}}・{{effort}} を、モデルの対応表（model_catalog。codex の軽い）で埋める。"""
    model = model_catalog.get('codex', 'light')
    level = model_catalog.effort('codex', 'light')
    if not model or not level:
        raise ValueError('モデルの対応表に codex の軽いモデルがありません')
    return body.replace('{{model}}', model).replace('{{effort}}', level)


def read_template():
    """(版, 中身)。雛形の先頭の行が印でなければ ValueError。中身は対応表で埋めたもの（対応表が変われば、写したままの版は outdated になる）。"""
    head, body = split_text(template_path().read_text(encoding='utf-8-sig'))
    found = MARK.match(head)
    if not found:
        raise ValueError('雛形の先頭の行が印になっていません')
    return int(found.group(1)), fill(body)


def rendered(version, body):
    """写すファイルの全文（先頭の行に、下の中身の sha256 を付ける）。"""
    return '# pwa-managed: pwa-auditor v%d sha256=%s\n%s' % (version, digest(body), body)


def classify(path=None):
    """(state, 入っている版 or None)。state: absent・current・outdated・modified・foreign。"""
    path = Path(path or target_path())
    if not path.exists():
        return 'absent', None
    try:
        head, body = split_text(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return 'foreign', None
    found = MARK.match(head)
    if not found or not found.group(2):
        return 'foreign', None
    version = int(found.group(1))
    if found.group(2) != digest(body):
        return 'modified', version
    new_version, new_body = read_template()
    return ('current' if (version, body) == (new_version, new_body) else 'outdated'), version


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    with open(str(tmp), 'w', encoding='utf-8', newline='\n') as handle:   # Path.write_text の newline は 3.10 から
        handle.write(text)
    os.replace(str(tmp), str(path))


def status(path=None):
    path = Path(path or target_path())
    state, version = classify(path)
    return {'contract': CONTRACT, 'host': 'codex', 'state': state, 'path': str(path), 'installed_version': version, 'template_version': read_template()[0]}


def install(path=None, now=None):
    path = Path(path or target_path())
    state, version = classify(path)
    report = {'contract': CONTRACT, 'host': 'codex', 'state': state, 'path': str(path), 'installed_version': version}
    new_version, body = read_template()
    report['template_version'] = new_version
    if state in ('modified', 'foreign'):
        report.update(action='skipped', backup=None, reason='すでにあるファイルは、このプラグインが写したままではないので、上書きしません')
        return report
    if state == 'current':
        report.update(action='unchanged', backup=None)
        return report
    backup = None
    if state == 'outdated':
        stamp = (now or datetime.now()).strftime('%Y%m%d-%H%M%S')
        backup = codex_home() / 'personal-work-agent' / 'backups' / ('pwa-auditor-%s.toml' % stamp)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(path), str(backup))
    write_text(path, rendered(new_version, body))
    report.update(action='updated' if state == 'outdated' else 'installed', backup=str(backup) if backup else None, state='current')
    return report


def refresh(now=None):
    """セッション開始用。写したままの古い版（outdated）だけを、控えを取って新しい版へ置き換える。無い・自分で直した・別のファイルには触れない。
    例外は出さない（失敗しても会話を止めない）。置き換えたとき True。"""
    try:
        if classify()[0] != 'outdated':
            return False
        return install(now=now).get('action') == 'updated'
    except Exception:
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('status', 'install'))
    parser.add_argument('--host', required=True, choices=HOSTS)
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    try:
        report = status() if args.command == 'status' else install()
    except (OSError, ValueError) as error:
        sys.stdout.write(json.dumps({'contract': CONTRACT, 'host': args.host, 'ok': False, 'reason': '失敗しました: %s' % type(error).__name__}, ensure_ascii=False, indent=2) + '\n')
        return 1
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())

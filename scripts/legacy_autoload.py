"""0.2.0 より前の、Claude Code の「会話の始めの自動読み込み」の登録（土台）の、見つける・外す。

いまはプラグインのフック（hooks/hooks.json）が読み込むので、新しく登録する道具は持たない。以前の登録が残っている利用者のために、
見つける（autoload_status）・外す（disable_autoload）だけを残している。setup.py の `--claude-autoload off` と doctor.py の点検が使う。
- 設定ファイルが読めない・形が想定と違うときは、触らずに SetupError で止まる
- 書く前に、設定ファイルの控え（settings.json.bak）を1度だけ取る
"""
import json
import os
import shutil
from pathlib import Path

import plugin_identity
from starters import SetupError

AUTOLOAD_DIR_NAME = plugin_identity.name()                                  # 旧方式の登録先のフォルダ名（プラグインの名前）
OLD_AUTOLOAD_DIR_NAMES = plugin_identity.LEGACY.get(AUTOLOAD_DIR_NAME, ())   # 旧名（one-memory の agent-memory-dreaming）。既存の登録を見分けて新しい名前に置き換える
AUTOLOAD_FILE_NAME = 'boot.py'


def claude_config_dir():
    env = os.environ.get('CLAUDE_CONFIG_DIR')
    return Path(env) if env else Path.home() / '.claude'


def autoload_paths(config_dir=None):
    base = Path(config_dir) if config_dir else claude_config_dir()
    return base / 'settings.json', base / AUTOLOAD_DIR_NAME / AUTOLOAD_FILE_NAME


def is_autoload_command(command):
    text = str(command).replace('\\', '/')
    return any(d + '/' + AUTOLOAD_FILE_NAME in text for d in (AUTOLOAD_DIR_NAME,) + tuple(OLD_AUTOLOAD_DIR_NAMES))


def _remove_old_launcher(config_dir=None):
    base = Path(config_dir) if config_dir else claude_config_dir()
    for name in OLD_AUTOLOAD_DIR_NAMES:
        old = base / name / AUTOLOAD_FILE_NAME
        if old.is_file():
            try:
                old.unlink()
                old.parent.rmdir()
            except OSError:
                pass


def _read_settings(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as error:
        raise SetupError('Claude の設定ファイルを読めないので、触らずに止めました: %s（%s）' % (path, error))
    if not isinstance(data, dict):
        raise SetupError('Claude の設定ファイルの形が想定と違うので、触らずに止めました: %s' % path)
    return data


def _write_settings(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = path.with_name(path.name + '.bak')
    if path.exists() and not backup.exists():
        shutil.copy2(str(path), str(backup))
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(str(tmp), str(path))


def _our_hooks(groups):
    """SessionStart のグループの中の、このプラグインのフック [(グループ, フック)]。"""
    found = []
    for group in groups:
        if isinstance(group, dict) and isinstance(group.get('hooks'), list):
            for hook in group['hooks']:
                if isinstance(hook, dict) and is_autoload_command(hook.get('command', '')):
                    found.append((group, hook))
    return found


def autoload_status(config_dir=None):
    """登録されているか（True/False）。設定ファイルが読めないときは None。"""
    settings, _ = autoload_paths(config_dir)
    try:
        data = _read_settings(settings)
    except SetupError:
        return None
    hooks = data.get('hooks')
    groups = hooks.get('SessionStart') if isinstance(hooks, dict) else None
    return bool(isinstance(groups, list) and _our_hooks(groups))


def disable_autoload(config_dir=None, out=print):
    settings, script = autoload_paths(config_dir)
    removed = False
    if settings.exists():
        data = _read_settings(settings)
        hooks = data.get('hooks')
        groups = hooks.get('SessionStart') if isinstance(hooks, dict) else None
        if isinstance(groups, list):
            for group, hook in _our_hooks(groups):
                group['hooks'].remove(hook)
                removed = True
            groups[:] = [g for g in groups if not (isinstance(g, dict) and g.get('hooks') == [])]
            if not groups:
                del hooks['SessionStart']
            if not hooks:
                del data['hooks']
        if removed:
            _write_settings(settings, data)
    if script.is_file():
        script.unlink()
        try:
            script.parent.rmdir()
        except OSError:
            pass
    _remove_old_launcher(config_dir)
    out('自動読み込みの登録を外しました: %s' % settings if removed else '自動読み込みは登録されていませんでした')
    return removed

"""チャットの点検待ちの置き場の土台（どのチャット系の道具も使う共通の部品）。

- 設定ファイルの読み込み・対象の作業フォルダの判定・記憶フォルダの決定・点検待ちの置き場（.agent/chat-changes/）・応答回の記録ID。
- 記録の置き場は、記憶フォルダの裏方の置き場 .agent/chat-changes/（プラグインの既定 .agent/ に揃える）。
- 記憶フォルダは、プラグインの設定（work_config: 環境変数 WORK_AGENT_VAULT か設定ファイルの "vault"）を使う。
  work-followup-memory.json の "vault" は省略できる。書くときはプラグインの記憶フォルダと同じ場所にする（違えば止める）。
- 呼び出し側（チャットの記録 chat_events.py・点検 chat_review.py・週の点検 chat_weekly.py）から使う。入口の chat_memory.py は読み込まない。
"""
import json
import os
import re
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

import vault_names
import work_config

EVENTS = {"Stop", "Interrupt", "History"}
ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


def read(path):
    """JSON ファイルを読む（BOM つきも可）。"""
    return json.loads(path.read_text(encoding="utf-8-sig"))

def scope(config, cwd):
    """cwd が、設定の projects（対象の作業フォルダ）の中か。"""
    if not isinstance(cwd, str) or not cwd:
        return False
    path = project_path(cwd)
    if not path.is_absolute():
        return False
    projects = config.get("projects")
    if not isinstance(projects, list):
        return False
    return any(isinstance(root, str) and path.is_relative_to(project_path(root)) for root in projects)


def project_path(value):
    """作業フォルダの文字列を比べられる形のパスにする（Windows の長いパスの接頭辞を外す）。"""
    if os.name == "nt":
        if value.upper().startswith("\\\\?\\UNC\\"):
            value = "\\\\" + value[8:]
        elif value.startswith("\\\\?\\"):
            value = value[4:]
    path = Path(value)
    return path.resolve() if path.is_absolute() else path


def vault_of(config):
    """記憶フォルダ。プラグインの設定を正とし、この設定の "vault" は同じ場所のときだけ受け付ける。"""
    try:
        plugin = work_config.vault_path()
    except work_config.VaultNotConfigured:
        plugin = None
    configured = config.get("vault")
    if configured is not None and not (isinstance(configured, str) and configured.strip()):
        raise ValueError("設定の vault が無効です")
    vault = Path(configured).expanduser() if configured else plugin
    if vault is None or not vault.is_absolute() or not vault.is_dir():
        raise ValueError("エージェント記憶フォルダが見つかりません")
    if plugin is not None and configured and plugin.expanduser().resolve() != vault.resolve():
        raise ValueError("work-followup-memory.json の vault がプラグインの記憶フォルダと食い違っています")
    return vault


def queue(config):
    """点検待ちの置き場（記憶フォルダの .agent/chat-changes/）。"""
    root = vault_names.agent_path(vault_of(config), "chat-changes")
    if root is None:
        raise ValueError("記憶フォルダの裏方の置き場（.agent/）を使えません")
    return root

def turn_key(chat, turn):
    """応答回ごとの記録ID。どのイベント（Stop・Interrupt・履歴の走査）から来ても同じ応答回は同じID。"""
    return sha256(f"{chat}\n{turn}".encode()).hexdigest()


def encode(data):
    """点検待ちの記録を、書き込む形（UTF-8 の JSON）にする。"""
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()

def open_history(home):
    """Codex の履歴（sqlite）を読み取り専用で開く。"""
    history = (home / "thread_history_1.sqlite").resolve().as_uri() + "?mode=ro"
    threads = (home / "state_5.sqlite").resolve().as_uri() + "?mode=ro"
    database = sqlite3.connect(history, uri=True)
    try:
        database.execute("ATTACH DATABASE ? AS s", (threads,))
    except sqlite3.Error:
        database.close()
        raise
    return closing(database)

def event_path(root, key):
    """記録IDから点検待ちの記録のパス。IDの形が違えば ValueError。"""
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise ValueError("記録IDが無効です")
    return root / f"{key}.json"

"""あなた専用のスキル: 記憶フォルダの skills/ を、その入口の個人用スキルの置き場へ写す（personal-work-agent だけの機能）。

記憶の部分（memory_boot.py など、one-memory から写したもの）には入れず、memory_extension.py の context_sections から呼ぶ。
- 写し先は入口ごとに違う（skills_dir）: claude-code は ~/.claude/skills、antigravity は ~/.gemini/config/skills、codex は ~/.agents/skills、cursor は ~/.cursor/skills
- 記憶フォルダの skills/<名前>/SKILL.md が元。プラグインの標準のスキルと同じ名前のものは写さない（核の名前は skills/ から読む）
"""
import hashlib
import os
import re
import shutil
import time
from pathlib import Path

import memory_boot
import vault_names
import work_host

SKILLS_CAP = 800
SKILL_MARKER = '.from-vault'
FRONT = re.compile(r'\A\ufeff?---\s*\n(.*?)\n---', re.S)
read_text = memory_boot.read_text
clip = memory_boot.clip


def skills_dir(host=None):
    """あなた専用スキルの写し先（その入口が個人用スキルとして読む場所）。"""
    host = work_host._check(host)
    if host == 'antigravity':
        return Path.home() / '.gemini' / 'config' / 'skills'
    if host == 'codex':
        return Path.home() / '.agents' / 'skills'
    if host == 'cursor':
        return Path.home() / '.cursor' / 'skills'
    return work_host.home(host) / 'skills'


def core_skill_names():
    """このプラグインに入っている標準のスキルの名前（同じ名前の専用スキルは写さない）。"""
    root = Path(__file__).resolve().parent.parent / 'skills'
    try:
        return set(p.name for p in root.iterdir() if p.is_dir())
    except OSError:
        return set()


def front_matter(text):
    found = FRONT.match(text or '')
    fields = {}
    if found:
        for line in found.group(1).splitlines():
            key, sep, value = line.partition(':')
            if sep and key.strip() in ('name', 'description'):
                fields[key.strip()] = value.strip().strip('"\'')
    return fields


def vault_skills(vault, names=None):
    """記憶フォルダの skills/ 直下の 1 スキル 1 フォルダから [{dir, name, description, path}] を読む。"""
    names = names or vault_names.load(vault)
    root = vault / names['skills']
    found = []
    try:
        folders = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith('.'))
    except OSError:
        return found
    for folder in folders:
        text = read_text(folder / 'SKILL.md', 20000)
        if text is None:
            continue
        fields = front_matter(text)
        found.append({'dir': folder.name, 'name': fields.get('name') or folder.name,
                      'description': fields.get('description', ''), 'path': folder})
    return found


def skills_target(host=None):
    try:
        return skills_dir(host)
    except Exception:
        return skills_dir('claude-code')


def newest(folder):
    latest = 0.0
    for path in folder.rglob('*'):
        try:
            if path.is_file():
                latest = max(latest, path.stat().st_mtime)
        except OSError:
            continue
    return latest


MARKER_TEXT = '記憶フォルダから写したスキルです。記憶フォルダ側を直すと、次の会話で更新されます。\n'
TEMP_MARK = '.from-vault-tmp-'
OLD_MARK = '.from-vault-old-'
STALE_SECONDS = 600


def _skip_symlinks(directory, names):
    return [n for n in names if (Path(directory) / n).is_symlink()]


def _files_of(folder):
    """フォルダの中のファイルの (相対パス, Path) を、名前順で。印のファイルは含めない。"""
    found = []
    for path in sorted(Path(folder).rglob('*')):
        try:
            if path.is_symlink():
                continue  # symlink は辿らない（外のファイルを写し・指紋に入れない）
            if path.is_file() and path.name != SKILL_MARKER:
                found.append((path.relative_to(folder).as_posix(), path))
        except OSError:
            continue
    return found


def skill_hash(folder):
    """スキルのフォルダの中身の指紋（ファイル名と中身。印のファイルと更新日時は含めない）。"""
    digest = hashlib.sha256()
    for rel, path in _files_of(folder):
        digest.update(rel.encode('utf-8') + b'\0')
        digest.update(path.read_bytes())
        digest.update(b'\0')
    return digest.hexdigest()


def skill_signature(folder):
    """中身を読まずに分かる目印（ファイル名・大きさ・更新日時）。変わっていなければ指紋の計算を省く。"""
    digest = hashlib.sha256()
    for rel, path in _files_of(folder):
        stat = path.stat()
        digest.update(('%s|%d|%d\n' % (rel, stat.st_size, stat.st_mtime_ns)).encode('utf-8'))
    return digest.hexdigest()


def read_marker(destination):
    """印のファイルから {'hash': …, 'sig': …}。印が無ければ None。古い形の印（行が無い）は空の辞書。"""
    try:
        text = (destination / SKILL_MARKER).read_text(encoding='utf-8')
    except OSError:
        return None
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(':')
        if sep and key.strip() in ('hash', 'sig'):
            fields[key.strip()] = value.strip()
    return fields


def write_marker(destination, digest, signature):
    (destination / SKILL_MARKER).write_text('%shash: %s\nsig: %s\n' % (MARKER_TEXT, digest, signature), encoding='utf-8')


def is_partial_copy(destination, source):
    """印の無いフォルダが、途中で止まった写しか。中のファイルが全部、元と同じ場所に同じ中身で在るときだけ True（利用者の別のスキルではない）。"""
    mine = _files_of(destination)
    if not mine:
        return True
    for rel, path in mine:
        original = Path(source) / rel
        try:
            if not original.is_file() or original.read_bytes() != path.read_bytes():
                return False
        except OSError:
            return False
    return True


def clean_leftovers(target, now=None):
    """途中で止まった写しの一時フォルダを片づける。写し替え中に止まって本物が消えていたら、古い版を戻す。"""
    now = now if now is not None else time.time()
    try:
        entries = sorted(target.iterdir())
    except OSError:
        return
    for path in entries:
        name = path.name
        try:
            if OLD_MARK in name and name.startswith('.'):
                real = target / name[1:name.index(OLD_MARK)]
                if not real.exists():
                    path.rename(real)      # 写し替えの途中で止まった: 古い版を戻す
                    continue
            if (TEMP_MARK in name or OLD_MARK in name) and name.startswith('.') and path.is_dir() \
                    and now - path.stat().st_mtime > STALE_SECONDS:
                shutil.rmtree(str(path), ignore_errors=True)
        except OSError:
            continue


def copy_skill_atomically(source, destination, digest, signature, replace=False):
    """一時フォルダへ写し、印を付けてから、名前を付け替える（途中で止まっても、本物のフォルダは半端な形にならない）。"""
    token = '%d-%d' % (os.getpid(), int(time.time() * 1000))
    temp = destination.parent / ('.%s%s%s' % (destination.name, TEMP_MARK, token))
    old = None
    try:
        shutil.copytree(str(source), str(temp), ignore=_skip_symlinks)
        stray = temp / SKILL_MARKER
        if stray.exists():
            stray.unlink()
        write_marker(temp, digest, signature)
        if replace and destination.exists():
            old = destination.parent / ('.%s%s%s' % (destination.name, OLD_MARK, token))
            destination.rename(old)
        temp.rename(destination)
    except BaseException:
        if old is not None and old.exists() and not destination.exists():
            old.rename(destination)
            old = None
        shutil.rmtree(str(temp), ignore_errors=True)
        raise
    if old is not None:
        shutil.rmtree(str(old), ignore_errors=True)


def sync_skills(skills, target=None, host=None):
    """記憶フォルダのスキルを、その入口の個人用スキルの置き場へ写す。利用者のものは消さない・触らない。
    戻り値は (新しく写した名前, 更新した名前, 名前が重なって写さなかった名前)。
    - 写すときは一時フォルダへ写して印（中身の指紋つき）を付けてから名前を付け替える。途中で止まっても印の無い半端なフォルダは残らない
    - 変わったかは中身の指紋で比べる（同期で更新日時が古いまま届いても見逃さない）
    - 途中で止まった昔の写し（印が無く、中身が元の一部と同じ）は、完成させて印を付ける。利用者の別のスキルには触らない"""
    target = target or skills_target(host)
    core = core_skill_names()
    added, updated, clashed = [], [], []
    clean_leftovers(target)
    for skill in skills:
        if skill['dir'] in core or skill['name'] in core:
            continue
        destination = target / skill['dir']
        try:
            source = skill['path']
            if not destination.exists():
                digest = skill_hash(source)
                copy_skill_atomically(source, destination, digest, skill_signature(source))
                added.append(skill['dir'])
                continue
            marker = read_marker(destination)
            if marker is None:
                if is_partial_copy(destination, source):
                    digest = skill_hash(source)
                    copy_skill_atomically(source, destination, digest, skill_signature(source), replace=True)
                    added.append(skill['dir'])
                else:
                    clashed.append(skill['dir'])
                continue
            signature = skill_signature(source)
            if marker.get('sig') == signature and marker.get('hash'):
                continue                                   # 元が変わっていない
            digest = skill_hash(source)
            if marker.get('hash'):
                changed = digest != marker['hash']
            else:                                          # 古い形の印: 中身が同じなら印だけ直す。違えば元が新しいときだけ更新する
                changed = digest != skill_hash(destination) and newest(source) > (destination / SKILL_MARKER).stat().st_mtime
            if changed:
                copy_skill_atomically(source, destination, digest, signature, replace=True)
                updated.append(skill['dir'])
            else:
                write_marker(destination, marker.get('hash') or digest, signature)
        except (OSError, shutil.Error):
            continue
    return added, updated, clashed


def skills_summary(vault, names=None, sync=True, host=None):
    names = names or vault_names.load(vault)
    skills = vault_skills(vault, names)
    if not skills:
        return ''
    added = updated = clashed = []
    if sync and (os.environ.get('WORK_AGENT_SKILL_SYNC') or '').strip() != '0':
        try:
            added, updated, clashed = sync_skills(skills, host=host)
        except Exception:
            pass
    items = ' / '.join('%s — %s' % (s['name'], clip(s['description'], 90)) if s['description'] else s['name'] for s in skills)
    lines = ['あなた専用のスキル（記憶フォルダ %s/）: ' % names['skills'] + clip(items, SKILLS_CAP)]
    if added:
        lines.append('新しく使えるようにしたスキル: %s（次の会話から自動で候補に出る。今の会話では、記憶フォルダの %s/<名前>/SKILL.md を読んで使う）' % ('、'.join(added), names['skills']))
    if updated:
        lines.append('内容を更新したスキル: %s（次の会話から反映される）' % '、'.join(updated))
    if clashed:
        lines.append('同じ名前の別のスキルが PC にあるため写さなかったスキル: %s（利用者に名前を変えるか確かめる）' % '、'.join(clashed))
    return '\n'.join(lines)

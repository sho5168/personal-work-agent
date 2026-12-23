"""常に読み込まれる文の予算: スキルの説明文（description）の長さと SKILL.md の行数を数えて、多すぎれば警告する。読み取り専用。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/skill_budget.py                  # プラグインのスキル＋記憶フォルダのスキル
    python -X utf8 scripts/skill_budget.py --json
    python -X utf8 scripts/skill_budget.py --vault <記憶フォルダ>

どの入口も、会話のたびにスキルの名前と説明文を読み込む。ただし front matter に `disable-model-invocation: true` があるスキル（人が呼ぶだけ）は
モデルに渡す一覧に入らないので、合計に数えず、別に報告する。説明文が長い・多いほど、毎回の文脈を使う（Harness² は常時読む文に上限を置く）。
SKILL.md の行数（front matter 込みのファイル全体）は、呼ばれたときに本文が読まれるので、人が呼ぶだけのスキルも含めて目安と比べる。
数えるだけで、直さない。上限を超えても終了コードは 0（警告として出す）。
"""
import argparse
import json
import sys
from pathlib import Path

import vault_tools
import work_config
import work_skills

ROOT = Path(__file__).resolve().parent.parent
PER_SKILL = 450      # 1スキルの説明文の上限（文字数）。今のプラグインの最長は 431
TOTAL = 5000         # 全スキルの説明文の合計の上限。今のプラグインは約 3500（記憶フォルダのスキルの余地を残す）
MAX_LINES = 200      # SKILL.md の行数の目安。いまのプラグインの最長は 174行


def line_count(path):
    try:
        return len(path.read_bytes().decode('utf-8', 'replace').splitlines())     # 全体を数える（途中で切らない）
    except OSError:
        return 0


def plugin_skills(skills_dir=None):
    found = []
    for path in sorted(Path(skills_dir or ROOT / 'skills').glob('*/SKILL.md')):
        text = work_skills.read_text(path, 20000)
        if text is not None:
            found.append({'name': path.parent.name, 'where': 'plugin',
                          'chars': len(work_skills.front_matter(text).get('description', '')),
                          'manual': work_skills.is_manual_only(text),
                          'lines': line_count(path)})
    return found


def build(vault=None, skills_dir=None):
    items = plugin_skills(skills_dir)
    if vault:
        items += [{'name': s['dir'], 'where': 'vault', 'chars': len(s['description']), 'manual': bool(s.get('manual')),
                   'lines': line_count(s['path'] / 'SKILL.md')}
                  for s in work_skills.vault_skills(vault)]
    manual = [i for i in items if i.get('manual')]
    counted = [i for i in items if not i.get('manual')]     # 常に読み込まれるのは、モデルが呼べるスキルだけ
    total = sum(i['chars'] for i in counted)
    return {'skills': items, 'total': total, 'per_skill_limit': PER_SKILL, 'total_limit': TOTAL,
            'plugin_total': sum(i['chars'] for i in counted if i['where'] == 'plugin'),
            'manual_only': [i['name'] for i in manual], 'manual_total': sum(i['chars'] for i in manual),
            'too_long': [i for i in counted if i['chars'] > PER_SKILL],
            'over_total': total > TOTAL,
            'line_limit': MAX_LINES, 'too_many_lines': [i for i in items if i['lines'] > MAX_LINES]}


def render(report):
    lines = ['スキルの説明文の合計: %d文字（上限の目安 %d）。1スキルの目安は %d文字まで。' % (report['total'], report['total_limit'], report['per_skill_limit'])]
    if report.get('manual_only'):
        lines.append('人が呼ぶだけのスキル（disable-model-invocation）%d件（%s。説明文 %d文字）は、毎回の文脈に入らないので合計に数えない。' % (
            len(report['manual_only']), '・'.join(report['manual_only']), report['manual_total']))
    for i in report['too_long']:
        lines.append('警告: %s（%s）の説明文が %d文字で長い。「いつ使うか」だけに絞って %d文字以内にする。' % (
            i['name'], '記憶フォルダ' if i['where'] == 'vault' else 'プラグイン', i['chars'], report['per_skill_limit']))
    for i in report['too_many_lines']:
        lines.append('警告: %s（%s）の SKILL.md が %d行で長い。まず削り、次に詳細を別ファイルに出し、それでも質が落ちるなら役割ごとのスキルに分けて、%d行以内を目安にする。' % (
            i['name'], '記憶フォルダ' if i['where'] == 'vault' else 'プラグイン', i['lines'], report['line_limit']))
    if report['over_total']:
        lines.append('警告: 説明文の合計が %d文字で、目安の %d文字を超えている。毎回読む文が増えるので、使っていないスキルを外すか、説明文を短くする。' % (
            report['total'], report['total_limit']))
    if not report['too_long'] and not report['too_many_lines'] and not report['over_total']:
        lines.append('すべて目安の内。')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から。決まらなければプラグインのスキルだけ）')
    parser.add_argument('--json', action='store_true', help='JSON で出す')
    args = parser.parse_args(argv)
    work_config.utf8_stdio()
    root, _ = vault_tools.resolve_vault(args.vault)
    report = build(root)
    print(json.dumps(dict(ok=True, **report), ensure_ascii=False, indent=2) if args.json else render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())

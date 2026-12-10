"""常に読み込まれる文の予算: スキルの説明文（description）の長さを数えて、多すぎれば警告する。読み取り専用。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/skill_budget.py                  # プラグインのスキル＋記憶フォルダのスキル
    python -X utf8 scripts/skill_budget.py --json
    python -X utf8 scripts/skill_budget.py --vault <記憶フォルダ>

どの入口も、会話のたびにスキルの名前と説明文を読み込む。説明文が長い・多いほど、毎回の文脈を使う（Harness² は常時読む文に上限を置く）。
数えるだけで、直さない。上限を超えても終了コードは 0（警告として出す）。
"""
import argparse
import json
import sys
from pathlib import Path

import vault_tools
import work_skills

ROOT = Path(__file__).resolve().parent.parent
PER_SKILL = 450      # 1スキルの説明文の上限（文字数）。今のプラグインの最長は 431
TOTAL = 5000         # 全スキルの説明文の合計の上限。今のプラグインは約 3500（記憶フォルダのスキルの余地を残す）


def plugin_skills(skills_dir=None):
    found = []
    for path in sorted(Path(skills_dir or ROOT / 'skills').glob('*/SKILL.md')):
        text = work_skills.read_text(path, 20000)
        if text is not None:
            found.append({'name': path.parent.name, 'where': 'plugin',
                          'chars': len(work_skills.front_matter(text).get('description', ''))})
    return found


def build(vault=None, skills_dir=None):
    items = plugin_skills(skills_dir)
    if vault:
        items += [{'name': s['dir'], 'where': 'vault', 'chars': len(s['description'])} for s in work_skills.vault_skills(vault)]
    total = sum(i['chars'] for i in items)
    return {'skills': items, 'total': total, 'per_skill_limit': PER_SKILL, 'total_limit': TOTAL,
            'plugin_total': sum(i['chars'] for i in items if i['where'] == 'plugin'),
            'too_long': [i for i in items if i['chars'] > PER_SKILL],
            'over_total': total > TOTAL}


def render(report):
    lines = ['スキルの説明文の合計: %d文字（上限の目安 %d）。1スキルの目安は %d文字まで。' % (report['total'], report['total_limit'], report['per_skill_limit'])]
    for i in report['too_long']:
        lines.append('警告: %s（%s）の説明文が %d文字で長い。「いつ使うか」だけに絞って %d文字以内にする。' % (
            i['name'], '記憶フォルダ' if i['where'] == 'vault' else 'プラグイン', i['chars'], report['per_skill_limit']))
    if report['over_total']:
        lines.append('警告: 説明文の合計が %d文字で、目安の %d文字を超えている。毎回読む文が増えるので、使っていないスキルを外すか、説明文を短くする。' % (
            report['total'], report['total_limit']))
    if not report['too_long'] and not report['over_total']:
        lines.append('どちらも目安の内。')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から。決まらなければプラグインのスキルだけ）')
    parser.add_argument('--json', action='store_true', help='JSON で出す')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    root, _ = vault_tools.resolve_vault(args.vault)
    report = build(root)
    print(json.dumps(dict(ok=True, **report), ensure_ascii=False, indent=2) if args.json else render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())

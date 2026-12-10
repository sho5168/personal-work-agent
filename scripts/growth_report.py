"""成長の数字: 日記と決定ログから、週ごとの件数を数えて、増えた・減ったを平易な日本語で出す。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/growth_report.py                 # 今日までの直近4週（7日区切り。新しい週が先）
    python -X utf8 scripts/growth_report.py --weeks 6 --json
    python -X utf8 scripts/growth_report.py --vault <記憶フォルダ> --today 2026-11-30

数えるもの（数えるだけ。判断や文章は呼び出し側）:
- 訂正・不満の印: 日記の「ログ」節で「[訂正]」「[不満]」が付いた行（少ないほどよい）
- 決定ログに足した行: 「- YYYY-MM-DD」で始まる行の日付が、その週のもの（月別ファイルへ移された行も数える）
- 新しい専用スキル: 決定ログの「自己改善:」の行のうち「スキル」を含み、「効果」を含まない行
- 「効いた」の判定: 決定ログの「自己改善の効果:」の行のうち、「効いた」「変わらない」「まだ使われていない」「混ざっていて分からない」（自己改善の手順が書く）
- 繰り返された依頼: 日記のログの話題（「—」より前）が、同じ週に2回以上あるもの
- 台帳モード（記憶フォルダに ledger/ がある）では、決定ログ・日記へまだ合流していない台帳の件も、同じに数える

読み取り専用。記憶フォルダがローカルでないときは ok を false にして理由を出し、終了コード 1。
"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import ledger
import vault_names
import vault_settings
import vault_tools

MARKS = ('訂正', '不満')
LOG_BODY = re.compile(r'^\s*[-*]\s+(?:\d{1,2}:\d{2}(?:\s*[〜~～]\s*\d{1,2}:\d{2})?)\s*(?:（[^）]*）)?\s*(?:\[(?:訂正|不満)\]\s*)?(.*)$')
JUDGMENTS = ('効いた', '変わらない', 'まだ使われていない', '混ざっていて分からない')
EFFECT = '自己改善の効果'


def week_ranges(today, weeks):
    """[(始まり, 終わり)]。新しい週が先。終わりは today。"""
    return [(today - timedelta(days=7 * (i + 1) - 1), today - timedelta(days=7 * i)) for i in range(weeks)]


def topic_of(line):
    found = LOG_BODY.match(line)
    if not found:
        return ''
    body = re.sub(r'（拾い直し[^）]*）', '', found.group(1))
    topic = re.split(r'\s*—\s*|\s+-\s+', body, maxsplit=1)[0].strip()
    return topic if len(topic) >= 3 else ''


def read_lines(path):
    try:
        return vault_tools.read_doc(path)[0].split('\n')
    except OSError:
        return []


def decision_lines(root, names):
    """決定ログ（と月別ファイル）の「- YYYY-MM-DD …」の行 [(日付, 行)]。"""
    path = root / names['decisions']
    files = [path]
    month_dir = path.parent / path.stem
    if month_dir.is_dir():
        files.extend(sorted(p for p in month_dir.glob('*.md') if p.is_file()))
    found = []
    for file in files:
        for line in read_lines(file):
            match = vault_tools.DATED.match(line)
            if match:
                try:
                    found.append((vault_tools.parse_date(match.group(1)), line))
                except ValueError:
                    continue
    return found


def count_week(start, end, diary_by_day, decisions):
    result = {'start': start.isoformat(), 'end': end.isoformat(), 'corrections': 0, 'complaints': 0, 'decisions': 0,
              'new_skills': 0, 'effect': {name: 0 for name in JUDGMENTS}, 'repeated': []}
    topics = {}
    for day, lines in diary_by_day.items():
        if not (start <= day <= end):
            continue
        for line in lines:
            if '[訂正]' in line:
                result['corrections'] += 1
            if '[不満]' in line:
                result['complaints'] += 1
            topic = topic_of(line)
            if topic:
                topics[topic] = topics.get(topic, 0) + 1
    result['repeated'] = [{'topic': t, 'times': n} for t, n in sorted(topics.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2]
    for day, line in decisions:
        if not (start <= day <= end):
            continue
        result['decisions'] += 1
        if EFFECT in line:
            for name in JUDGMENTS:
                if name in line:
                    result['effect'][name] += 1
                    break
        elif '自己改善:' in line and 'スキル' in line:
            result['new_skills'] += 1
    return result


def build(root, today, weeks=4):
    names = vault_names.load(root)
    first = today - timedelta(days=7 * weeks - 1)
    diary_by_day = {}
    folder = root / names['diary']
    try:
        files = sorted(folder.glob('*.md'))
    except OSError:
        files = []
    for path in files:
        try:
            day = vault_tools.parse_date(path.stem)
        except ValueError:
            continue
        if first <= day <= today:
            try:
                diary_by_day[day] = vault_tools.log_lines(vault_tools.read_doc(path)[0])
            except OSError:
                continue
    decisions = decision_lines(root, names)
    if ledger.enabled(root, names):
        # 台帳モード: 決定ログ・日記へまだ合流していない件も数える（置き換えられた件は除く）
        gone = ledger.superseded(ledger.read_atoms(root, names))
        for atom in ledger.unfolded(root, names, since=first.isoformat()):
            if atom['id'] in gone:
                continue
            try:
                day = vault_tools.parse_date(atom['date'])
            except ValueError:
                continue
            if atom['kind'] == 'decision':
                decisions.append((day, ledger.view_line(atom)))
            elif first <= day <= today:
                diary_by_day.setdefault(day, []).append(ledger.view_line(atom))
    rows = [count_week(a, b, diary_by_day, decisions) for a, b in week_ranges(today, weeks)]
    banned = vault_settings.load(root)['banned']
    if banned:      # 禁止語は、繰り返された依頼の話題にも出さない
        for row in rows:
            for item in row['repeated']:
                item['topic'] = vault_settings.mask(item['topic'], banned)
    return {'ok': True, 'today': today.isoformat(), 'weeks': rows, 'diary_days': len(diary_by_day)}


def trend(now, before, less_is_better):
    if now == before:
        return '変わりません'
    better = (now < before) == less_is_better
    return '%s（%s）' % ('減りました' if now < before else '増えました', 'よい動きです' if better else '気をつけて見てください')


def render(report):
    weeks = report['weeks']
    this, last = weeks[0], (weeks[1] if len(weeks) > 1 else None)
    out = ['成長の数字（直近%d週。%s〜%s）' % (len(weeks), weeks[-1]['start'], this['end'])]
    if report['diary_days'] == 0:
        out.append('この期間の日記がまだありません。日記のログが貯まると、数字が出ます。')

    def line(label, key, less_is_better, unit='件'):
        text = '- %s: 今週 %d%s' % (label, this[key], unit)
        if last is not None:
            text += '、先週 %d%s → %s' % (last[key], unit, trend(this[key], last[key], less_is_better))
        return text
    out.append(line('「訂正」の印', 'corrections', True))
    out.append(line('「不満」の印', 'complaints', True))
    out.append(line('決定ログに足した行', 'decisions', False))
    out.append(line('新しく入れた専用スキル', 'new_skills', False))
    effect = {n: sum(w['effect'][n] for w in weeks) for n in JUDGMENTS}
    if any(effect.values()):
        out.append('- 入れたスキルの「効いた」判定（直近%d週）: 効いた %d・変わらない %d・まだ使われていない %d・混ざっていて分からない %d'
                   % (len(weeks), effect['効いた'], effect['変わらない'], effect['まだ使われていない'], effect['混ざっていて分からない']))
    else:
        out.append('- 入れたスキルの「効いた」判定: まだありません')
    repeated = this['repeated']
    if repeated:
        out.append('- 今週、同じ依頼の繰り返し: %d 種類（%s）。手順書やスキルにできるかもしれません'
                   % (len(repeated), '、'.join('%s %d回' % (r['topic'], r['times']) for r in repeated[:3])))
    else:
        out.append('- 今週、同じ依頼の繰り返し: ありません')
    out.append('')
    out.append('週ごとの推移（新しい週が先）: ' + ' / '.join('%s〜 訂正%d・不満%d・決定%d' % (w['start'][5:], w['corrections'], w['complaints'], w['decisions']) for w in weeks))
    return '\n'.join(out)


CONTRACT = 'growth_report/1'   # --json の名札（docs/contracts.md）


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    parser.add_argument('--weeks', type=int, default=4, help='何週間分か（既定 4。最大 26）')
    parser.add_argument('--today', help='今日の日付 YYYY-MM-DD（試験用。既定はローカル時刻の今日）')
    parser.add_argument('--json', action='store_true', help='JSON で出す（既定は平易な日本語）')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    root, reason = vault_tools.resolve_vault(args.vault)
    if root is None:
        print(json.dumps(dict(contract=CONTRACT, **vault_tools.fail(reason)), ensure_ascii=False) if args.json else '成長の数字を出せません: ' + reason)
        return 1
    try:
        today = vault_tools.parse_date(args.today) if args.today else vault_tools.today_local()
        report = build(root, today, max(1, min(26, args.weeks)))
    except (OSError, ValueError) as error:
        print(json.dumps(dict(contract=CONTRACT, **vault_tools.fail(str(error))), ensure_ascii=False) if args.json
              else '成長の数字を出せません: %s' % error)
        return 1
    print(json.dumps(dict(contract=CONTRACT, **report), ensure_ascii=False, indent=2) if args.json else render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())

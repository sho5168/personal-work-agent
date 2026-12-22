"""成長の数字: 日記と決定ログから、週ごとの件数を数えて、増えた・減ったを平易な日本語で出す。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/growth_report.py                 # 今日までの直近4週（7日区切り。新しい週が先）
    python -X utf8 scripts/growth_report.py --weeks 6 --json
    python -X utf8 scripts/growth_report.py --vault <記憶フォルダ> --today 2026-11-30

数えるもの（数えるだけ。判断や文章は呼び出し側）:
- 訂正・不満の印: 日記の「ログ」節で「[訂正]」「[不満]」が付いた行（少ないほどよい）
- 決定ログに足した行: 「- YYYY-MM-DD」で始まる行の日付が、その週のもの（月別ファイルへ移された行も数える）
- 新しい専用スキル: 決定ログの「自己改善:」の行のうち「スキル」を含み、「効果」を含まない行
- 「効いた」の判定: 決定ログの「自己改善の効果:」の行のうち、「効いた」「変わらない」「まだ使われていない」「混ざっていて分からない」（自己改善の手順が書く）
- 繰り返された依頼: 日記のログの話題（「—」より前）が、同じ週に2回以上あるもの（`weeks[].repeated`）
- 直近3か月の繰り返し: 今日を含む91日（13週）で2回以上の話題（`repeated_requests`。--weeks に関わらない）。月次の仕事も拾えるように、題の日付・期間の語（「10月の」「第3週の」「12/5」「先月」など）を除いて同じ仕事にまとめる（それ以外の数字は区別する）。点検（[監査…]）の行と、定期実行の記録の行は数えない
- 業務スキルの点検（audit-skill-run）の当たり外れ: 日記のログの「[監査] スキル名 — … 指摘N件」「[監査の当たり] スキル名」「[監査の外れ] スキル名」を、スキルごとに数える（直近の全期間。`audit`）。指摘が3件以上で、外れが過半数のスキルは `lighten` が真（点検を軽くする提案の候補。決めるのは Agent自己改善）
- 台帳モード（記憶フォルダに ledger/ がある）では、決定ログ・日記へまだ合流していない台帳の件も、同じに数える

読み取り専用。記憶フォルダがローカルでないときは ok を false にして理由を出し、終了コード 1。
"""
import argparse
import json
import re
import sys
import unicodedata
from datetime import timedelta

import ledger
import usage_categories
import vault_names
import vault_settings
import vault_tools
import work_config

LOG_BODY = re.compile(r'^\s*[-*]\s+(?:\d{1,2}:\d{2}(?:\s*[〜~～]\s*\d{1,2}:\d{2})?)\s*(?:（[^）]*）)?\s*(?:\[(?:訂正|不満|監査[^\]]*)\]\s*)?(.*)$')
JUDGMENTS = ('効いた', '変わらない', 'まだ使われていない', '混ざっていて分からない')
EFFECT = '自己改善の効果'
AUDIT_RUN = re.compile(r'\[監査\]\s*([^\s—]+)')
AUDIT_MARK = re.compile(r'\[監査の(当たり|外れ)\]\s*([^\s—]+)')
AUDIT_FINDINGS = re.compile(r'指摘\s*(\d+)\s*件')
AUDIT_MIN_FINDINGS = 3
REPEAT_DAYS = 91        # 直近3か月の繰り返しを見る日数（13週。今日を含む）
REPEAT_SHOWN = 5        # 文章で名前を出す数

# 題から除く日付・期間の語（NFKC のあとの文に、上から順に当てる）。ここに無い数字（案件A1・3社比較）は残す
_PART = r'(?:分(?![析類割担野])|度)?'                                  # 「11月分」「12月度」の後ろ（「分析」は残す）
_WEEKDAY = r'(?:\s*\([月火水木金土日](?:曜日?)?\))?'
_DATE = (r'(?:(?<!\d)\d{4}[-/.](?:1[0-2]|0?[1-9])(?:[-/.](?:3[01]|[12]\d|0?[1-9]))?(?!\d)'
         r'|(?<![A-Za-z\d/.])(?:1[0-2]|0?[1-9])/(?:3[01]|[12]\d|0?[1-9])(?![A-Za-z\d/.]))' + _WEEKDAY)
PERIODS = [re.compile(pattern) for pattern in (
    _DATE + r'(?:\s*[〜~-]\s*' + _DATE + r')?' + _PART,
    r'(?:(?:(?<!\d)\d{4}|令和\d{1,2})年\s*の?\s*)?(?<!\d)(?:1[0-2]|0?[1-9])月(?:(?:3[01]|[12]\d|0?[1-9])日)?' + _WEEKDAY + r'(?:号|' + _PART[3:],
    r'(?:(?<!\d)\d{4}|令和\d{1,2})年(?!間)(?:度)?' + _PART,
    r'(?<!\d)(?:3[01]|[12]\d|0?[1-9])日(?=分|付)(?:分|付け?)',
    r'第\s*\d{1,2}\s*(?:週|回|四半期)' + _PART,
    r'(?<![A-Za-z\d])(?:[Qq][1-4]|[1-4][Qq])(?![A-Za-z\d])' + _PART,
    r'(?:先月|今月|来月|前月|当月|翌月|先週|今週|来週|前週|本日|今日|昨日|明日|今年度|昨年度|来年度|今年|昨年|去年|来年|上半期|下半期|上期|下期)' + _PART,
)]
EMPTY_BRACKETS = re.compile(r'[(\[【〔「][\sの分、,・~〜\-]*[)\]】〕」]')
KEY_EDGES = '・、,:-_~〜/'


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


def topic_key(topic):
    """同じ仕事をまとめるための題の鍵。日付・期間の語、空になった括弧、空白、残った先頭の「の」を除く。2文字未満になったら元の題（NFKC）。"""
    plain = unicodedata.normalize('NFKC', topic)
    key = plain
    for pattern in PERIODS:
        key = pattern.sub('', key)
    while EMPTY_BRACKETS.search(key):
        key = EMPTY_BRACKETS.sub('', key)
    key = re.sub(r'の{2,}', 'の', re.sub(r'\s+', '', key))
    key = key.strip(KEY_EDGES).lstrip('の').strip(KEY_EDGES)
    return key if len(key) >= 2 else plain   # 「週報」「日報」のような2文字の仕事の名前は残す


def is_run_record_line(line):
    found = usage_categories.diary_lines('## ログ\n' + line)
    return bool(found) and usage_categories.is_run_record(found[0])


def repeated_requests(diary_by_day, start, end):
    """期間に2回以上あった依頼 [{topic, times, days, first, last}]（回数の多い順・新しい順・題の順）。topic はいちばん新しい書き方。"""
    groups = {}
    for day in sorted(d for d in diary_by_day if start <= d <= end):
        for line in diary_by_day[day]:
            if '[監査' in line or is_run_record_line(line):
                continue
            topic = topic_of(ledger.split_id(line)[0])   # 台帳の行の ^ID は題に含めない
            if not topic:
                continue
            group = groups.setdefault(topic_key(topic), {'topic': topic, 'times': 0, 'days': set()})
            group['topic'] = topic
            group['times'] += 1
            group['days'].add(day)
    rows = [{'topic': g['topic'], 'times': g['times'], 'days': len(g['days']),
             'first': min(g['days']).isoformat(), 'last': max(g['days']).isoformat()} for g in groups.values() if g['times'] >= 2]
    rows.sort(key=lambda r: r['topic'])
    rows.sort(key=lambda r: (r['times'], r['last']), reverse=True)
    return rows


def read_lines(path):
    try:
        return vault_tools.read_doc(path)[0].split('\n')
    except OSError:
        return []


def decision_lines(root, names):
    """決定ログ（と月別ファイル）の「- YYYY-MM-DD …」の行 [(日付, 行)]。"""
    files = ledger.decision_files(root, names)   # 記憶フォルダの外を指すリンクは読まない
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
            topic = '' if '[監査' in line else topic_of(line)   # 点検の記録は、同じ依頼の繰り返しに数えない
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


def audit_tally(diary_by_day, start, end):
    """日記のログの [監査]・[監査の当たり]・[監査の外れ] を、スキルごとに数える。[{skill, runs, findings, hits, misses, lighten}]（スキル名順）。"""
    rows = {}
    for day, lines in diary_by_day.items():
        if not (start <= day <= end):
            continue
        for line in lines:
            mark = AUDIT_MARK.search(line)
            if mark:
                row = rows.setdefault(mark.group(2), {'runs': 0, 'findings': 0, 'hits': 0, 'misses': 0})
                row['hits' if mark.group(1) == '当たり' else 'misses'] += 1
                continue
            run = AUDIT_RUN.search(line)
            if run:
                row = rows.setdefault(run.group(1), {'runs': 0, 'findings': 0, 'hits': 0, 'misses': 0})
                row['runs'] += 1
                found = AUDIT_FINDINGS.search(line[run.end():])
                row['findings'] += int(found.group(1)) if found else 0
    return [dict(skill=name, lighten=row['findings'] >= AUDIT_MIN_FINDINGS and row['misses'] * 2 > row['findings'], **row)
            for name, row in sorted(rows.items())]


def build(root, today, weeks=4):
    names = vault_names.load(root)
    first = today - timedelta(days=7 * weeks - 1)
    repeat_first = today - timedelta(days=REPEAT_DAYS - 1)
    oldest = min(first, repeat_first)   # 日記は、週の数えと3か月の繰り返しの、両方に足りる所まで読む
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
        if oldest <= day <= today:
            try:
                diary_by_day[day] = vault_tools.log_lines(vault_tools.read_doc(path)[0])
            except OSError:
                continue
    decisions = decision_lines(root, names)
    if ledger.enabled(root, names):
        # 台帳モード: 決定ログ・日記へまだ合流していない件も数える（置き換えられた件は除く）
        every = ledger.read_atoms(root, names)
        gone = ledger.superseded(every)
        for atom in ledger.unfolded(root, names, since=oldest.isoformat(), atoms=every):
            if atom['id'] in gone:
                continue
            try:
                day = vault_tools.parse_date(atom['date'])
            except ValueError:
                continue
            if atom['kind'] == 'decision':
                decisions.append((day, ledger.view_line(atom)))
            elif oldest <= day <= today:
                diary_by_day.setdefault(day, []).append(ledger.view_line(atom))
    rows = [count_week(a, b, diary_by_day, decisions) for a, b in week_ranges(today, weeks)]
    banned = vault_settings.load(root)['banned']
    if banned:      # 禁止語は、繰り返された依頼の話題にも出さない
        for row in rows:
            for item in row['repeated']:
                item['topic'] = vault_settings.mask(item['topic'], banned)
    repeated = repeated_requests(diary_by_day, repeat_first, today)
    if banned:
        for item in repeated:
            item['topic'] = vault_settings.mask(item['topic'], banned)
    audit = audit_tally(diary_by_day, first, today)
    if banned:
        for item in audit:
            item['skill'] = vault_settings.mask(item['skill'], banned)
    return {'ok': True, 'today': today.isoformat(), 'weeks': rows, 'diary_days': sum(1 for day in diary_by_day if day >= first), 'audit': audit,
            'repeated_requests': repeated}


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
    repeated = report['repeated_requests']
    if repeated:
        names = ['%s %d回・最後は %s' % (r['topic'], r['times'], r['last'][5:]) for r in repeated[:REPEAT_SHOWN]]
        if len(repeated) > REPEAT_SHOWN:
            names.append('ほか %d 種類' % (len(repeated) - REPEAT_SHOWN))
        out.append('- 直近3か月、同じ依頼の繰り返し: %d 種類（%s）。手順書やスキルにできるかもしれません' % (len(repeated), '、'.join(names)))
    else:
        out.append('- 直近3か月、同じ依頼の繰り返し: ありません')
    lighten = [a['skill'] for a in report.get('audit', []) if a['lighten']]
    if lighten:
        out.append('- 業務スキルの点検で、指摘の過半数が外れだったスキル（直近%d週）: %s。点検を軽くする提案の候補です' % (len(weeks), '、'.join(lighten)))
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
    work_config.utf8_stdio()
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

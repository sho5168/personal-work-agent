"""週次活動レポート: 1週間にAIを使った時間を、予定表の形（左）と分類ごとの円グラフ（右）で、1枚のHTMLにする。

    python scripts/ai_usage.py --out ai-usage.html                 # 今日までの7日間
    python scripts/ai_usage.py --week 2026-11-25 --out x.html      # その日を含む週（月曜〜日曜）
    python scripts/ai_usage.py --start 2026-11-23 --json           # その日からの7日間。要約を JSON で出す
    python scripts/ai_usage.py --month this --if-last-weekday --json   # 今月ぶん。今日が最後の平日でなければ何もしない（旧い定期実行向け）
    python scripts/ai_usage.py --if-first-weekday --json               # 先月ぶん。今日が今月の最初の平日でなければ何もしない（月初に出す定期実行）
    python scripts/ai_usage.py --if-missing --json                     # 先月ぶん。そのHTMLがもうあれば何もしない（月次の定期実行。祝日・不在でも次の平日に作る）
    python scripts/ai_usage.py --week last --if-missing --json         # 先週ぶん。そのHTMLがもうあれば何もしない（週次の定期実行。月曜が抜けても、追いつき実行が先週を作る）
    python scripts/ai_usage.py --week yesterday --out x.html           # 月曜の朝に、きのう＝日曜を含む週（先週）を出す

- --month（YYYY-MM・this・last）は暦の1か月ぶん。左は日ごとの棒、右は同じ分類の円グラフ。書き出し先は ai-usage-month-YYYY-MM.html。
- --if-missing は、書き出し先（--out・--vault を含め、ふだんの実行と同じ場所）にそのHTMLがもうあれば、何も書かず {"skipped": true, …} を出して終わる
  （--week・--start・--month が無ければ月次の last。--week last と使えば、先週ぶんの週次）。--week last は、今日を含む週のひとつ前の月曜〜日曜。
  最初の平日が祝日・PCの停止で抜けても、次の平日の実行が作る。--if-first-weekday は旧い登録のために残してある。
- --if-last-weekday は、今日（ローカルの日付）が今月の最後の平日（月〜金）でなければ、何も書かず {"skipped": true, …} を出して終わる（月の最後の平日を
  指せない定期実行の機能のための番人。--month を省くと this）。

- 元の記録は日記だけ（時間の数えには会話ログを読まない。会話ログの分は、夜の拾い直し（diary_backfill.py）が日記に写す）。
  例外として、HTML の「トークンの使用量」の節だけは、会話ログから数える（token_usage.py。数えられた入口が無ければ節ごと省く）。
  日記の「ログ」節の「- HH:MM〜HH:MM（分類）話題 — 内容」の行を、1行1本の帯にする。終わりの時刻が無い古い形「- HH:MM 内容」は15分の帯、分類はキーワード。
- 数えるのは、仕事と学びだけ。「プライベート」（ランニング・睡眠・食事・家族など。内蔵の語に、設定の「- 除外: 語, 語」を足せる）に当たる行、
  定期実行の行（メールの確認・ブリーフィング・記憶整理・自己改善・活動レポート、または分類が「自動」）、
  分類が設定の「- 数えない: 分類名, …」にある行は数えない。古い形の行で分類できないものは、AIを使ったとは限らないので数えない。
- 行の（分類）が既知（既定・設定で足した分類）ならそれを使う。無い・未知なら、キーワードで決める（Python。毎回同じ答え）。
  設定ファイルの「## ログの分類（log-categories）」（旧い見出し「AI利用の分類」は新しい節が無いときだけ）の行（「- 経理: 請求書, 仕訳」）が先、次に既定。上から順に最初に合った分類になる。
- 図には、会話の中身を入れない。題は20字までに切る。ファイルは手元にだけ書く（外へは出さない）。
- 重なった時間は、先に始まったほうに数える（同じ分を2回数えない）。
- 標準ライブラリだけ。時刻は日記に書かれたとおり。
- 中身は2つに分かれている: 数える ai_usage_count.py（素のデータ・`--json`）と、描く ai_usage_chart.py。このファイルはその2つをつなぐ入口で、
  これまでの名前（ai_usage.collect・build_html など）もそのまま使える。
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import checked_storage
import vault_format
import work_config

# 数える側（ai_usage_count.py）と描く側（ai_usage_chart.py）の名前を、これまでどおり ai_usage.* で使えるように出し直す
from ai_usage_count import (AUTOMATED_PHRASES, DIARY_BLOCK_MINUTES, DIARY_LINE, SKIP_REASON, SKIP_REASON_FIRST, SKIP_REASON_HAVE, SKIP_REASON_HAVE_WEEK, TAG, add_period_arguments,  # noqa: F401
                            build_diary_blocks, clock, collect, counts, day_start, diary_lines, duration_text, is_automated,
                            first_weekday_of_month, is_first_weekday, is_last_weekday, last_weekday_of_month, month_days, parse_day, parse_month, period_from_args,
                            skipped_summary, start_from_args, summarize, totals, week_start)
from ai_usage_chart import (CSS, EXTRA_COLORS, FIXED_COLORS, MIN_END_HOUR, MIN_START_HOUR, WEEKDAYS, _arc_path, _lanes,  # noqa: F401
                            build_html, build_month_html, build_month_svg, build_svg, color_map, day_segments, esc, fit, hour_range, md, summary_text, text_width)
from ai_usage_categories import AUTOMATED, DEFAULT_ORDER, known_categories  # noqa: F401
from usage_categories import (DEFAULT_RULES, GAP_MINUTES, LABEL_LIMIT, MIN_BLOCK_MINUTES, OPEN_TURN_MINUTES,  # noqa: F401
                              OTHER, PRIVATE, PRIVATE_WORDS, SETTING_PRIVATE, SETTING_UNCOUNTED, SETTINGS_HEADING, _hit, classify,
                              clean_label, folder_name, is_private, load_settings, parse_options, parse_rules)


def default_out(start_day, vault=None, month=False):
    name = ('ai-usage-month-%s.html' % start_day.strftime('%Y-%m')) if month else 'ai-usage-%s.html' % start_day.isoformat()
    try:
        root = Path(vault) if vault else work_config.vault_path()
    except work_config.VaultNotConfigured:
        root = None
    if root is not None:
        configured = (work_config.load().get('paths') or {}).get('reports')
        folder = root / configured if isinstance(configured, str) and configured.strip() else root / 'reports'
        if folder.is_dir():
            return folder / name
    return Path.home() / '.work-agent' / 'reports' / name


def previous_summary_path(path, start_day, days, month=False):
    """前の期間の要約（JSON）の場所。週は7日前、月は前の月。"""
    if month:
        before = (start_day - timedelta(days=1)).replace(day=1)
        return path.parent / ('ai-usage-month-%s.json' % before.strftime('%Y-%m'))
    return path.parent / ('ai-usage-%s.json' % (start_day - timedelta(days=days)).isoformat())


def run(start_day, out=None, days=7, vault=None, month=False):
    blocks, notes, sources = collect(start_day, days, vault=vault)
    path = Path(out) if out else default_out(start_day, vault, month)
    checked_storage.ensure_writable(path)   # 新しい形式の記憶フォルダには書かない（FormatTooNew は ValueError）
    path.parent.mkdir(parents=True, exist_ok=True)
    html = build_month_html(blocks, start_day, days, notes) if month else build_html(blocks, start_day, days, notes)
    summary = summarize(start_day, days, blocks, notes, sources)
    try:   # トークンの使用量（会話ログから数える。時間の数えとは別。読み込みはここだけ＝import しただけでは会話ログの部品を読み込まない）。数えられたときだけ節と要約を足す。失敗してもレポートは作る
        import token_usage
        usage = token_usage.collect(start_day, start_day + timedelta(days=days - 1))
        section = token_usage.html_section(usage)
        if section:
            foot = html.rfind('<p class="foot">')
            html = html[:foot] + section + '\n' + html[foot:] if foot >= 0 else html + section
            summary['tokens'] = {name: host['tokens']['total'] for name, host in usage['hosts'].items() if host.get('available')}
    except Exception:
        pass
    path.write_text(html, encoding='utf-8')
    if month:
        summary['month'] = start_day.strftime('%Y-%m')
    summary['out'] = str(path)
    previous = previous_summary_path(path, start_day, days, month)
    try:
        if previous.is_file():
            summary['previous_total_minutes'] = int(json.loads(previous.read_text(encoding='utf-8'))['total_minutes'])
        path.with_suffix('.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return summary


CONTRACT = 'ai_usage/1'   # --json の名札（docs/contracts.md）


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_period_arguments(parser)
    parser.add_argument('--out', help='書き出すHTMLのパス（省略時は記憶フォルダの reports/、無ければ ~/.work-agent/reports/）')
    parser.add_argument('--json', action='store_true', help='結果を JSON で出す（省略すると短い文）')
    args = parser.parse_args(argv)
    if args.month is None and args.if_last_weekday:
        args.month = 'this'
    if args.month is None and (args.if_first_weekday or (args.if_missing and not (args.week or args.start))):
        args.month = 'last'
    if (args.week and args.start) or (args.month and (args.week or args.start)):
        sys.stderr.write('--week・--start・--month は同時に使えません\n')
        return 2
    try:
        start, days = period_from_args(args.week, args.start, args.month)
    except ValueError:
        sys.stderr.write('日付は YYYY-MM-DD・today・yesterday、月は YYYY-MM・this・last で指定してください\n')
        return 2
    if args.if_last_weekday and not is_last_weekday(date.today()):
        if args.json:
            sys.stdout.write(json.dumps(skipped_summary(CONTRACT), ensure_ascii=False, indent=2) + '\n')
        else:
            sys.stdout.write(SKIP_REASON + '\n')
        return 0
    if args.if_first_weekday and not is_first_weekday(date.today()):
        if args.json:
            sys.stdout.write(json.dumps(skipped_summary(CONTRACT, SKIP_REASON_FIRST), ensure_ascii=False, indent=2) + '\n')
        else:
            sys.stdout.write(SKIP_REASON_FIRST + '\n')
        return 0
    if args.if_missing:
        try:
            have = Path(args.out) if args.out else default_out(start, args.vault, bool(args.month))
            have = have.is_file()
        except OSError:
            have = False
        if have:
            reason = SKIP_REASON_HAVE if args.month else SKIP_REASON_HAVE_WEEK
            if args.json:
                sys.stdout.write(json.dumps(skipped_summary(CONTRACT, reason), ensure_ascii=False, indent=2) + '\n')
            else:
                sys.stdout.write(reason + '\n')
            return 0
    try:
        summary = run(start, args.out, days=days, vault=args.vault, month=bool(args.month))
    except vault_format.FormatTooNew as error:
        sys.stderr.write(str(error) + '\n')
        return 1
    except OSError as error:
        sys.stderr.write('HTML を書けませんでした: %s\n' % error)
        return 1
    if args.json:
        sys.stdout.write(json.dumps(dict(contract=CONTRACT, **summary), ensure_ascii=False, indent=2) + '\n')
    else:
        rows = ' / '.join('%s %s' % (n, duration_text(m)) for n, m in summary['by_category'].items())
        sys.stdout.write('合計 %s（%s）\n書き出し先: %s\n' % (duration_text(summary['total_minutes']), rows or '記録なし', summary['out']))
        for note in summary['notes']:
            sys.stdout.write('注記: %s\n' % note)
    return 0


if __name__ == '__main__':
    sys.exit(main())

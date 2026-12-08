"""週次のAI利用の図: 1週間にAIを使った時間を、予定表の形（左）と分類ごとの円グラフ（右）で、1枚のHTMLにする。

    python scripts/ai_usage.py --out ai-usage.html                 # 今日までの7日間
    python scripts/ai_usage.py --week 2026-11-25 --out x.html      # その日を含む週（月曜〜日曜）
    python scripts/ai_usage.py --start 2026-11-23 --json           # その日からの7日間。要約を JSON で出す

- 元の記録は日記だけ（会話ログは読まない。会話ログの分は、夜の拾い直し（diary_backfill.py）が日記に写す）。
  日記の「ログ」節の「- HH:MM〜HH:MM（分類）話題 — 内容」の行を、1行1本の帯にする。終わりの時刻が無い古い形「- HH:MM 内容」は15分の帯、分類はキーワード。
- 数えるのは、仕事と学びだけ。「プライベート」（ランニング・睡眠・食事・家族など。内蔵の語に、設定の「- 除外: 語, 語」を足せる）に当たる行、
  定期実行の行（メールの確認・ブリーフィング・夜間の整理・自己改善・AI利用の図、または分類が「自動」）、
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
from ai_usage_count import (AUTOMATED_PHRASES, DIARY_BLOCK_MINUTES, DIARY_LINE, TAG, add_period_arguments,  # noqa: F401
                            build_diary_blocks, clock, collect, counts, day_start, diary_lines, duration_text, is_automated,
                            parse_day, start_from_args, summarize, totals, week_start)
from ai_usage_chart import (CSS, EXTRA_COLORS, FIXED_COLORS, MIN_END_HOUR, MIN_START_HOUR, WEEKDAYS, _arc_path, _lanes,  # noqa: F401
                            build_html, build_svg, color_map, day_segments, esc, fit, hour_range, md, summary_text, text_width)
from ai_usage_categories import AUTOMATED, DEFAULT_ORDER, known_categories  # noqa: F401
from usage_categories import (DEFAULT_RULES, GAP_MINUTES, LABEL_LIMIT, MIN_BLOCK_MINUTES, OPEN_TURN_MINUTES,  # noqa: F401
                              OTHER, PRIVATE, PRIVATE_WORDS, SETTING_PRIVATE, SETTING_UNCOUNTED, SETTINGS_HEADING, _hit, classify,
                              clean_label, folder_name, is_private, load_settings, parse_options, parse_rules)


def default_out(start_day, vault=None):
    name = 'ai-usage-%s.html' % start_day.isoformat()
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


def run(start_day, out=None, days=7, vault=None):
    blocks, notes, sources = collect(start_day, days, vault=vault)
    path = Path(out) if out else default_out(start_day, vault)
    checked_storage.ensure_writable(path)   # 新しい形式の記憶フォルダには書かない（FormatTooNew は ValueError）
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_html(blocks, start_day, days, notes), encoding='utf-8')
    summary = summarize(start_day, days, blocks, notes, sources)
    summary['out'] = str(path)
    previous = path.parent / ('ai-usage-%s.json' % (start_day - timedelta(days=days)).isoformat())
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
    parser.add_argument('--week', help='この日を含む週（月曜〜日曜）。YYYY-MM-DD・today・yesterday')
    parser.add_argument('--start', help='この日からの7日間。YYYY-MM-DD・today・yesterday（--week と同時には使えない）')
    parser.add_argument('--out', help='書き出すHTMLのパス（省略時は記憶フォルダの reports/、無ければ ~/.work-agent/reports/）')
    parser.add_argument('--vault', help='記憶フォルダ（省略すると設定から）')
    parser.add_argument('--json', action='store_true', help='結果を JSON で出す（省略すると短い文）')
    args = parser.parse_args(argv)
    if args.week and args.start:
        sys.stderr.write('--week と --start は同時に使えません\n')
        return 2
    try:
        if args.week:
            start = week_start(parse_day(args.week))
        elif args.start:
            start = parse_day(args.start)
        else:
            start = date.today() - timedelta(days=6)
    except ValueError:
        sys.stderr.write('日付は YYYY-MM-DD・today・yesterday で指定してください\n')
        return 2
    try:
        summary = run(start, args.out, vault=args.vault)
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

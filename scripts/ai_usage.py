"""週次活動レポート: 1週間にAIを使った時間を、予定表の形（左）と分類ごとの円グラフ（右）で、1枚のHTMLにする。

    python scripts/ai_usage.py --out ai-usage.html                 # 今日までの7日間
    python scripts/ai_usage.py --week 2026-11-25 --out x.html      # その日を含む週（月曜〜日曜）
    python scripts/ai_usage.py --start 2026-11-23 --json           # その日からの7日間。要約を JSON で出す
    python scripts/ai_usage.py --week friday --if-missing --json       # 前の金曜17時から直前の金曜17時まで。そのHTMLがもうあれば何もしない（週次の定期実行）
    python scripts/ai_usage.py --week last --if-missing --json         # 先週（月曜〜日曜）ぶん（0.80.0 までの週次の定期実行）
    python scripts/ai_usage.py --week yesterday --out x.html           # 月曜の朝に、きのう＝日曜を含む週（先週）を出す

- --if-missing は、書き出し先（--out・--vault を含め、ふだんの実行と同じ場所）にそのHTMLがもうあれば、何も書かず {"skipped": true, …} を出して終わる
  （--week・--start が無ければ先週ぶん）。--week last は、今日を含む週のひとつ前の月曜〜日曜。
- --week friday は、前の金曜17時から直前の金曜17時までの帯を数える（始まりの時刻で分ける）。金曜17時より後と土日の分は、次の週に入る。
  金曜の正午より前と土曜以降に走っても（追いつき実行）、直前の金曜を指す。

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
from datetime import date, timedelta  # noqa: F401（date は、テストが差し替える）
from pathlib import Path

import checked_storage
import vault_format
import work_config

# 数える側（ai_usage_count.py）と描く側（ai_usage_chart.py）の名前を、これまでどおり ai_usage.* で使えるように出し直す
from ai_usage_count import (AUTOMATED, AUTOMATED_PHRASES, DEFAULT_ORDER, known_categories, DIARY_BLOCK_MINUTES, DIARY_LINE, SKIP_REASON_HAVE_WEEK, TAG, add_period_arguments,  # noqa: F401
                            build_diary_blocks, clock, collect, counts, cut_hour_for, day_start, diary_lines, duration_text, is_automated,
                            parse_day, resolve_period, skipped_summary, start_from_args, summarize, totals, week_start)
from ai_usage_chart import (CSS, EXTRA_COLORS, FIXED_COLORS, MIN_END_HOUR, MIN_START_HOUR, WEEKDAYS, _arc_path, _lanes,  # noqa: F401
                            build_html, build_svg, color_map, day_segments, esc, fit, hour_range, md, summary_text, text_width)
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


def previous_summary_path(path, start_day, days):
    """前の期間の要約（JSON）の場所（days 日前に始まった期間）。"""
    return path.parent / ('ai-usage-%s.json' % (start_day - timedelta(days=days)).isoformat())


def run(start_day, out=None, days=7, vault=None, cut_hour=None):
    blocks, notes, sources = collect(start_day, days, vault=vault, cut_hour=cut_hour)
    path = Path(out) if out else default_out(start_day, vault)
    checked_storage.ensure_writable(path)   # 新しい形式の記憶フォルダには書かない（FormatTooNew は ValueError）
    path.parent.mkdir(parents=True, exist_ok=True)
    html = build_html(blocks, start_day, days, notes)
    summary = summarize(start_day, days, blocks, notes, sources)
    try:   # トークンの使用量（会話ログから数える。時間の数えとは別。読み込みはここだけ＝import しただけでは会話ログの部品を読み込まない）。数えられたときだけ節と要約を足す。失敗してもレポートは作る
        import token_usage
        # 金曜区切りは日ごとに分けられないので、トークンは土曜〜金曜の7日を数える（前の週と重ねない）
        usage = token_usage.collect(start_day + timedelta(days=0 if cut_hour is None else 1), start_day + timedelta(days=days - 1))
        section = token_usage.html_section(usage)
        if section:
            foot = html.rfind('<p class="foot">')
            html = html[:foot] + section + '\n' + html[foot:] if foot >= 0 else html + section
            summary['tokens'] = {name: host['tokens']['total'] for name, host in usage['hosts'].items() if host.get('available')}
    except Exception:
        pass
    path.write_text(html, encoding='utf-8')
    summary['out'] = str(path)
    previous = previous_summary_path(path, start_day, days if cut_hour is None else 7)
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
    start, days, code = resolve_period(args)
    if code is not None:
        return code
    if args.if_missing:
        try:
            have = Path(args.out) if args.out else default_out(start, args.vault)
            have = have.is_file()
        except OSError:
            have = False
        if have:
            reason = SKIP_REASON_HAVE_WEEK
            if args.json:
                sys.stdout.write(json.dumps(skipped_summary(CONTRACT, reason), ensure_ascii=False, indent=2) + '\n')
            else:
                sys.stdout.write(reason + '\n')
            return 0
    try:
        summary = run(start, args.out, days=days, vault=args.vault, cut_hour=cut_hour_for(args.week))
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

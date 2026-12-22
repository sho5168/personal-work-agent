"""入口ごとの「軽い／標準」に当てるモデルの対応表（1か所だけ）。標準ライブラリだけ（Python 3.9 互換）。

    python -X utf8 scripts/model_catalog.py show [--host codex]        # 対応表を JSON で出す（書かない）
    python -X utf8 scripts/model_catalog.py check-docs [--strict]      # 保守者・CI 用。公式のモデル一覧と照らす（利用者の PC では動かさない）

- どのモデルを使うかはプラグインが決める（利用者には尋ねない）。新しいモデルが出たら、この表の値と KNOWN を直す。
- Claude Code・Antigravity は、新しい版へ自動でついていく別名（haiku・sonnet・flash・pro）を書く。Codex は名前を書く。
- 値を直したら、claude-agents/pwa-auditor.md・agents/pwa-auditor.md の model も揃える（tests/test_model_catalog.py が点検する）。
  Codex の監査係の雛形は、写すとき audit_agent.py がこの表から埋める（更新のとき、写したままの古い版は控えを取って置き換わる）。
- check-docs は、公式の一覧に出ているが KNOWN に無い名前（新しいモデル）と、表の値なのに一覧から消えた名前（外されたモデル）を報告する。
  終了コードは、既定ではどの場合も 0。--strict のときだけ、新しい・外されたものがあれば 1。通信できないときは、--strict でも 0（報告だけ）。
"""
import argparse
import json
import re
import sys
import urllib.request

import work_config

TIERS = ('light', 'standard')

# host -> {tiers: {tier: {model, effort}}, checked: 点検した日, source: 根拠の URL, note}
TABLE = {
    'claude-code': {
        'tiers': {'light': {'model': 'haiku', 'effort': None}, 'standard': {'model': 'sonnet', 'effort': None}},
        'checked': '2026-12-18',
        'source': 'https://code.claude.com/docs/en/model-config',
        'note': '別名（最新の版に自動でついていく）',
    },
    'antigravity': {
        'tiers': {'light': {'model': 'flash', 'effort': None}, 'standard': {'model': 'pro', 'effort': None}},
        'checked': '2026-12-18',
        'source': 'https://antigravity.google/docs',  # aliases flash/pro per subagent docs
        'note': '別名（subagent の model は inherit・flash・pro）',
    },
    'codex': {
        'tiers': {'light': {'model': 'gpt-6-luna', 'effort': 'low'}, 'standard': {'model': 'gpt-6.2-sol', 'effort': None}},
        'checked': '2026-12-18',
        'source': 'https://learn.chatgpt.com/docs/models.md',
        'note': '名前（新しいモデルが出たら check-docs が知らせる）',
    },
    'cursor': {
        'tiers': {},
        'checked': '2026-12-18',
        'source': '',
        'note': '定期実行・監査係のモデルは指定しない',
    },
}

# 表示用の入口の名前（おすすめのモデルの行に出る順）
LABELS = (('codex', 'Codex'), ('claude-code', 'Claude'), ('antigravity', 'Antigravity'))

# check-docs 用: 公式の一覧で確認済みの Codex のモデルの名前（2026-12-18）。新しい名前が出たら、見直したうえでここへ足す。
KNOWN_CODEX = (
    'gpt-6.3-astra', 'gpt-6.2-astra', 'gpt-6-astra',
    'gpt-6.2-sol', 'gpt-6.1-sol',
    'gpt-6.1-terra',
    'gpt-6-luna',
    # 一覧に残っている以前の名前（新しいモデルとして知らせない）
    'gpt-6-sol',
    'gpt-5.6-luna', 'gpt-5.5', 'gpt-5.4', 'gpt-5.4-mini',
    'gpt-5.3-codex', 'gpt-5.3-codex-spark', 'gpt-5.2',
)

SLUG = re.compile(r'\bgpt-\d+(?:\.\d+)*(?:-[a-z][a-z0-9]*)*')


def get(host, tier):
    """host の tier（light・standard）に当てるモデルの値。決めていなければ None。"""
    return (TABLE.get(host, {}).get('tiers', {}).get(tier) or {}).get('model')


def effort(host, tier):
    """推論の深さ（決めていなければ None）。"""
    return (TABLE.get(host, {}).get('tiers', {}).get(tier) or {}).get('effort')


def models_for(tier):
    """{入口の表示名: モデルの値}（決めている入口だけ。LABELS の順）。"""
    return {label: get(host, tier) for host, label in LABELS if get(host, tier)}


def recommended_text(tier, tier_ja):
    """「軽い（Codex: gpt-6-luna／Claude: haiku／Antigravity: flash）」の形。"""
    found = models_for(tier)
    if not found:
        return tier_ja
    return '%s（%s）' % (tier_ja, '／'.join('%s: %s' % pair for pair in found.items()))


# モデルの名前ではないもの: リンク先・画像の場所・URL・タグの属性（見出しの印や画像の名前にも gpt- が入る）
NOT_PROSE = re.compile(r'\]\([^)\s]*\)|\b(?:src|href|id)="[^"]*"|https?://\S+|\{#[^}]*\}')


# 公式の一覧に混じる素材の名前（画像など）の末尾
ASSET_ENDINGS = ('-block', '-texture')


def extract_slugs(text):
    """文章の中の gpt-… の名前（重複なし・出てきた順）。"""
    seen = []
    for found in SLUG.findall(NOT_PROSE.sub(' ', text or '')):
        if found not in seen and not found.endswith(ASSET_ENDINGS):
            seen.append(found)
    return seen


def diff(listed, known=KNOWN_CODEX, used=None):
    """(新しい名前, 外された名前)。listed: 公式の一覧に出た名前。used: 表が使っている名前（既定は codex の表の値）。"""
    if used is None:
        used = [get('codex', t) for t in TIERS if get('codex', t)]
    new = [s for s in listed if s not in known]
    gone = [s for s in used if s not in listed]
    return new, gone


def fetch(url, timeout=20):
    request = urllib.request.Request(url, headers={'User-Agent': 'model-catalog-check'})
    with urllib.request.urlopen(request, timeout=timeout) as response:   # nosec: 公式の文書の URL だけ
        return response.read().decode('utf-8', errors='replace')


def check_docs(strict=False, text=None, out=print):
    """終了コード。text を渡すと通信しない（試験用）。"""
    if text is None:
        url = TABLE['codex']['source']
        try:
            text = fetch(url)
        except Exception as error:   # 通信の失敗でジョブを落とさない
            out('公式の一覧を読めませんでした（%s）。今回は照らさず終わります。' % type(error).__name__)
            return 0
    listed = extract_slugs(text)
    if not listed:
        out('公式の一覧から gpt-… の名前を見つけられませんでした。ページの形が変わった可能性があります。今回は照らさず終わります。')
        return 0
    new, gone = diff(listed)
    for slug in new:
        out('新しいモデル: %s（KNOWN_CODEX に無い）' % slug)
    for slug in gone:
        out('表の値が一覧から消えました: %s' % slug)
    if not (new or gone):
        out('表と公式の一覧は合っています（%d 件）。' % len(listed))
    return 1 if (strict and (new or gone)) else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    show = sub.add_parser('show')
    show.add_argument('--host', choices=sorted(TABLE))
    check = sub.add_parser('check-docs')
    check.add_argument('--strict', action='store_true')
    args = parser.parse_args(argv)
    work_config.utf8_stdio()
    if args.command == 'show':
        data = TABLE if not args.host else {args.host: TABLE[args.host]}
        sys.stdout.write(json.dumps({'hosts': data}, ensure_ascii=False, indent=2) + '\n')
        return 0
    return check_docs(strict=args.strict)


if __name__ == '__main__':
    sys.exit(main())

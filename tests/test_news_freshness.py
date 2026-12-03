"""ニュースの鮮度判定（scripts/news_freshness.py）の点検（標準ライブラリだけ・ネットワークなし）。"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import news_freshness as nf  # noqa: E402

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 11, 29, 0, 30, tzinfo=UTC)


def D(*a):
    return dt.datetime(*a, tzinfo=UTC)


def page(ts):
    return '<meta property="article:published_time" content="%s">' % ts


def judge_at(ts, title='x'):
    return nf.judge({'title': title, 'url': 'u', 'feed_date': 'f'}, page(ts), NOW)


class ReadScheme(unittest.TestCase):
    def test_non_http_schemes_are_refused_without_opening(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'secret.txt'
            f.write_text('x')
            with mock.patch.object(nf, '_open') as opened:
                self.assertIsNone(nf._read(f.as_uri()))
                self.assertIsNone(nf._read('ftp://example.com/a'))
                self.assertIsNone(nf._read('/etc/passwd'))
                opened.assert_not_called()

    def test_private_hosts_are_refused_without_opening(self):
        from unittest import mock
        with mock.patch.object(nf, '_open') as opened:
            for url in ('http://127.0.0.1/', 'http://localhost/', 'http://169.254.169.254/',
                        'http://10.0.0.1/', 'http://[::1]/', 'http://0.0.0.0/', 'http://224.0.0.1/'):
                with self.subTest(url=url):
                    self.assertFalse(nf._public_host(url))
                    self.assertIsNone(nf._read(url))
            opened.assert_not_called()

    def test_host_resolving_to_a_private_address_is_refused(self):
        from unittest import mock
        fake = [(2, 1, 6, '', ('10.1.2.3', 80))]
        with mock.patch.object(nf.socket, 'getaddrinfo', return_value=fake):
            self.assertFalse(nf._public_host('http://example.com/'))
        mixed = [(2, 1, 6, '', ('93.184.216.34', 80)), (2, 1, 6, '', ('127.0.0.1', 80))]
        with mock.patch.object(nf.socket, 'getaddrinfo', return_value=mixed):
            self.assertFalse(nf._public_host('http://example.com/'))

    def test_public_host_is_allowed(self):
        from unittest import mock
        fake = [(2, 1, 6, '', ('93.184.216.34', 443))]
        with mock.patch.object(nf.socket, 'getaddrinfo', return_value=fake):
            self.assertTrue(nf._public_host('https://example.com/a'))

    def test_redirect_to_a_private_address_is_refused(self):
        import urllib.request
        from unittest import mock
        handler = nf._PublicRedirect()
        req = urllib.request.Request('http://example.com/a')
        fake = [(2, 1, 6, '', ('93.184.216.34', 80))]
        # IPアドレスの直書きはそのまま判定される（名前解決のモックは使わない）
        self.assertIsNone(handler.redirect_request(req, None, 302, 'Found', {}, 'http://127.0.0.1/admin'))
        self.assertIsNone(handler.redirect_request(req, None, 302, 'Found', {}, 'http://169.254.169.254/'))
        self.assertIsNone(handler.redirect_request(req, None, 302, 'Found', {}, 'file:///etc/passwd'))
        with mock.patch.object(nf.socket, 'getaddrinfo', return_value=fake):
            ok = handler.redirect_request(req, None, 302, 'Found', {}, 'http://example.com/b')
        self.assertEqual(ok.full_url, 'http://example.com/b')

    def test_http_and_https_are_still_read(self):
        from unittest import mock
        resp = mock.MagicMock()
        resp.__enter__.return_value = resp
        resp.read.return_value = b'ok'
        resp.headers.get_content_charset.return_value = 'utf-8'
        with mock.patch.object(nf, '_public_host', return_value=True), \
                mock.patch.object(nf, '_open', return_value=resp) as opened:
            self.assertEqual(nf._read('https://example.com/a'), (b'ok', 'utf-8'))
            self.assertEqual(nf._read('HTTP://example.com/a'), (b'ok', 'utf-8'))
            self.assertEqual(opened.call_count, 2)


class ExtractPublished(unittest.TestCase):
    def test_meta_article_published(self):
        h = '<head><meta property="article:published_time" content="2025-11-24T17:00:00Z"></head>'
        self.assertEqual(nf.extract_published(h), D(2025, 11, 24, 17))

    def test_meta_itemprop_and_name(self):
        self.assertEqual(nf.extract_published('<meta itemprop="datePublished" content="2026-01-02T03:04:05.123+00:00">'),
                         dt.datetime(2026, 1, 2, 3, 4, 5, 123000, tzinfo=UTC))
        self.assertEqual(nf.extract_published('<meta name="parsely-pub-date" content="2026-01-02T03:04:05Z">'),
                         D(2026, 1, 2, 3, 4, 5))

    def test_jsonld_graph_and_list(self):
        h = ('<script type="application/ld+json">{"@graph":[{"@type":"WebSite"},'
             '{"@type":"Article","datePublished":"2026-11-28T10:00:00Z"}]}</script>')
        self.assertEqual(nf.extract_published(h), D(2026, 11, 28, 10))
        h = '<script type="application/ld+json">[{"@type":"Article","datePublished":"2026-11-28T10:00:00Z"}]</script>'
        self.assertEqual(nf.extract_published(h), D(2026, 11, 28, 10))

    def test_time_tag_with_offset(self):
        self.assertEqual(nf.extract_published('<time datetime="2026-11-28T20:00:00+09:00">x</time>'), D(2026, 11, 28, 11))

    def test_modified_is_ignored(self):
        self.assertIsNone(nf.extract_published('<meta property="article:modified_time" content="2026-11-28T08:00:00Z">'))
        h = '<script type="application/ld+json">{"dateModified":"2026-11-28T08:00:00Z","datePublished":"2025-01-01"}</script>'
        self.assertEqual(nf.extract_published(h), D(2025, 1, 1))

    def test_earliest_published_is_preferred(self):
        h = ('<script type="application/ld+json">{"datePublished":"2026-11-20T00:00:00Z"}</script>'
             '<script type="application/ld+json">{"datePublished":"2026-11-10T00:00:00Z"}</script>')
        self.assertEqual(nf.extract_published(h), D(2026, 11, 10))

    def test_date_only_naive_and_rfc2822(self):
        self.assertEqual(nf.extract_published('<meta name="date" content="2026-11-28">'), D(2026, 11, 28))
        self.assertEqual(nf.extract_published('<meta name="pubdate" content="2026-11-28 10:00">'), D(2026, 11, 28, 10))
        self.assertEqual(nf.extract_published('<meta name="pubdate" content="Sat, 28 Nov 2026 10:00:00 +0900">'),
                         D(2026, 11, 28, 1))
        self.assertIsNone(nf.extract_published('<p>none</p>'))
        self.assertIsNone(nf.extract_published(''))

    def test_visible_japanese_date_class(self):
        h = '<html><body><div class="pubdate">2026年11月27日</div><p>本文</p></body></html>'
        self.assertEqual(nf.extract_published(h), D(2026, 11, 26, 15))

    def test_japanese_date_outside_date_class_is_ignored(self):
        self.assertIsNone(nf.extract_published('<html><body><p>2025年11月24日に発表された</p></body></html>'))


class LaunchTitle(unittest.TestCase):
    def test_launch_titles(self):
        for t in ['Anthropic launches Claude Opus 4.5', 'Apple unveils M5', 'Foo now available',
                  'OpenAI rolls out X', 'Bar introduces Baz', '新型チップを発表', 'サービス提供開始', '新製品が登場']:
            with self.subTest(t):
                self.assertTrue(nf.is_launch_title(t))
        for t in ['Datacenter power demand keeps climbing', 'データベース移行のメモ', '']:
            with self.subTest(t):
                self.assertFalse(nf.is_launch_title(t))


class Judge(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(judge_at('2026-11-27T00:30:00Z')['reason'], 'fresh')       # ちょうど48時間
        self.assertEqual(judge_at('2026-11-26T23:30:00Z')['reason'], 'too_old')     # 49時間
        self.assertEqual(judge_at('2026-11-30T00:30:00Z')['status'], 'keep')        # 24時間先まで許容
        r = judge_at('2026-11-30T01:30:00Z')
        self.assertEqual((r['status'], r['reason']), ('reject', 'future_date'))

    def test_no_date_fetch_failed_and_feed_date_unused(self):
        item = {'title': 't', 'url': 'u', 'feed_date': 'Sat, 28 Nov 2026 09:00:00 GMT'}
        r = nf.judge(item, '<p>x</p>', NOW)
        self.assertEqual((r['reason'], r['published'], r['feed_date']), ('no_date', None, item['feed_date']))
        self.assertEqual(nf.judge(item, None, NOW)['reason'], 'fetch_failed')

    def test_generation_check_flag(self):
        self.assertTrue(judge_at('2026-11-28T00:00:00Z', title='X unveils chip')['needs_generation_check'])
        self.assertFalse(judge_at('2026-11-28T00:00:00Z', title='Power demand')['needs_generation_check'])


class Feeds(unittest.TestCase):
    def test_parse_atom(self):
        x = (b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>A</title><link href="https://a/1"/>'
             b'<updated>2026-01-01T00:00:00Z</updated></entry></feed>')
        self.assertEqual(nf.parse_feed(x), [{'title': 'A', 'url': 'https://a/1', 'feed_date': '2026-01-01T00:00:00Z'}])

    def test_no_default_feeds_and_env(self):
        self.assertEqual(nf.DEFAULT_FEEDS, [])
        self.assertEqual(nf.feeds_from_env({nf.FEEDS_ENV: ' https://a/x , ,https://b/y'}), ['https://a/x', 'https://b/y'])
        self.assertEqual(nf.feeds_from_env({}), [])


FEED = ('<?xml version="1.0"?><rss version="2.0"><channel>'
        '<item><title>Anthropic launches Claude Opus 4.5</title><link>https://example.com/opus</link>'
        '<pubDate>Sat, 28 Nov 2026 09:00:00 GMT</pubDate></item>'
        '<item><title>Datacenter power demand keeps climbing</title><link>https://example.com/power</link></item>'
        '<item><title>Notes on a database migration</title><link>https://example.com/nodate</link></item>'
        '<item><title>Example Corp unveils new chip</title><link>https://example.com/chip</link></item>'
        '</channel></rss>')
PAGES = {
    'opus': '<meta property="article:published_time" content="2025-11-24T17:00:00Z">'
            '<meta property="article:modified_time" content="2026-11-28T08:00:00Z">',
    'power': '<script type="application/ld+json">{"datePublished":"2026-11-28T10:00:00Z"}</script>',
    'nodate': '<p>No date here.</p>',
    'chip': '<time datetime="2026-11-28T20:00:00+09:00">Nov 28</time>',
}


class Fixtures(unittest.TestCase):
    def make(self, root):
        (root / 'pages').mkdir()
        (root / 'feed.xml').write_text(FEED, encoding='utf-8')
        mapping = {}
        for name, text in PAGES.items():
            (root / 'pages' / (name + '.html')).write_text(text, encoding='utf-8')
            mapping['https://example.com/' + name] = name + '.html'
        (root / 'pages.json').write_text(json.dumps(mapping), encoding='utf-8')

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make(Path(tmp))
            res = nf.run([], 2, 15, NOW, fixtures=tmp)
        rejected = {r['url']: r for r in res['rejected']}
        self.assertTrue(res['ok'])
        self.assertEqual(rejected['https://example.com/opus']['reason'], 'too_old')
        self.assertTrue(rejected['https://example.com/opus']['feed_date'])
        self.assertEqual(rejected['https://example.com/nodate']['reason'], 'no_date')
        kept = [r['url'] for r in res['kept']]
        self.assertEqual(kept, ['https://example.com/chip', 'https://example.com/power'])  # 新しい順
        self.assertTrue(res['kept'][0]['needs_generation_check'])


class Cli(unittest.TestCase):
    def run_main(self, argv, env=None):
        old = os.environ.get(nf.FEEDS_ENV)
        os.environ.pop(nf.FEEDS_ENV, None)
        if env:
            os.environ[nf.FEEDS_ENV] = env
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                code = nf.main(argv)
        finally:
            os.environ.pop(nf.FEEDS_ENV, None)
            if old is not None:
                os.environ[nf.FEEDS_ENV] = old
        return code, json.loads(out.getvalue())

    def test_no_feeds_reports_reason_and_exits_zero(self):
        code, res = self.run_main([])
        self.assertEqual(code, 0)
        self.assertFalse(res['ok'])
        self.assertEqual(res['reason'], 'no_feeds')
        self.assertEqual(res['kept'], [])

    def test_fixtures_run_without_feeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            Fixtures().make(Path(tmp))
            code, res = self.run_main(['--fixtures', tmp, '--now', '2026-11-29T00:30:00Z'])
        self.assertEqual(code, 0)
        self.assertEqual(len(res['kept']), 2)


if __name__ == '__main__':
    unittest.main()

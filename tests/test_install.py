"""インストーラ・doctor・スタートコマンドの点検（標準ライブラリだけ）。"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import doctor  # noqa: E402

KEYS = ['python', 'claude', 'plugin', 'config', 'vault', 'starters', 'entry', 'format', 'skill_xml', 'storage', 'hooks', 'skills']


def run_doctor(env_extra, *args):
    env = dict(os.environ)
    env['PYTHONUTF8'] = '1'
    env.pop('WORK_AGENT_VAULT', None)
    env.update(env_extra)
    return subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / 'doctor.py')] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=str(ROOT), timeout=120)


def by_key(result):
    return {i['key']: i for i in result['items']}


class InstallScripts(unittest.TestCase):
    def setUp(self):
        self.sh = (ROOT / 'install.sh').read_text(encoding='utf-8')

    def test_install_sh_is_safe_and_parses(self):
        self.assertTrue(self.sh.startswith('#!/usr/bin/env bash'))
        self.assertRegex(self.sh, r'(?m)^set -euo pipefail$')
        self.assertNotRegex(self.sh, r'(?m)^\s*sudo\b')
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash が無い')
        done = subprocess.run([bash, '-n', str(ROOT / 'install.sh')], stderr=subprocess.PIPE)
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))

    def test_install_sh_uses_only_real_plugin_commands(self):
        for command in ('plugin marketplace add', 'plugin marketplace update', 'plugin install', 'plugin update', 'plugin list --json'):
            self.assertIn('claude ' + command, self.sh)
        for option in ('--local', '--vault', '--yes', '--connector', '/dev/tty', '--host', 'agy plugin install', 'codex plugin marketplace add',
                       'codex plugin add', '.gemini/config/plugins', '.cursor/plugins/local', '.cursor-plugin/plugin.json', 'git -C "$PLUGIN_DIR" pull --ff-only'):
            self.assertIn(option, self.sh)

    def test_install_sh_help_and_missing_claude(self):
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash が無い')
        done = subprocess.run([bash, str(ROOT / 'install.sh'), '--help'], stdout=subprocess.PIPE)
        self.assertEqual(done.returncode, 0)
        self.assertIn('--local', done.stdout.decode('utf-8'))
        # claude が PATH に無ければ、案内を出して 0 以外で終わる
        cat = shutil.which('cat')
        with tempfile.TemporaryDirectory() as folder:
            if cat:
                os.symlink(cat, os.path.join(folder, 'cat'))
            env = {'PATH': folder, 'HOME': folder}
            done = subprocess.run([bash, str(ROOT / 'install.sh'), '--yes', '--vault', str(Path(folder) / 'v')], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('Claude Code', done.stderr.decode('utf-8'))

    def test_install_sh_cursor_links_local_plugin_without_claude_settings(self):
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash が無い')
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, HOME=folder, USERPROFILE=folder, WORK_AGENT_CONFIG=str(Path(folder) / 'c.json'))
            for key in ('WORK_AGENT_VAULT', 'WORK_AGENT_HOST', 'CLAUDE_CONFIG_DIR'):
                env.pop(key, None)
            done = subprocess.run([bash, str(ROOT / 'install.sh'), '--local', '--host', 'cursor', '--vault', str(Path(folder) / 'v'),
                                   '--yes', '--no-doctor'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=120)
            self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
            target = Path(folder) / '.cursor' / 'plugins' / 'local' / 'personal-work-agent'
            self.assertTrue((target / '.cursor-plugin' / 'plugin.json').is_file())
            self.assertFalse((Path(folder) / '.claude').exists())

    @unittest.skipIf(os.name == 'nt', 'install.sh は Mac・Linux 用。Windows は install.ps1')
    def test_install_sh_picks_latest_version_numerically(self):
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash が無い')
        match = re.search(r'# latest_dir begin\n(.*?)# latest_dir end', self.sh, re.S)
        self.assertIsNotNone(match)
        self.assertNotIn('| sort', self.sh)
        with tempfile.TemporaryDirectory() as folder:
            for name in ('0.9.0', '0.14.2', '0.10.1'):
                (Path(folder) / name).mkdir()
            script = 'PY=%s\n%s\nlatest_dir "$1"/*/' % (shlex.quote(sys.executable), match.group(1))
            done = subprocess.run([bash, '-c', script, 'x', folder], stdout=subprocess.PIPE, timeout=60)
        self.assertEqual(Path(done.stdout.decode('utf-8').strip()).name, '0.14.2')

    def test_install_sh_installs_latest_release_tag_by_default(self):
        self.assertIn('git ls-remote --tags --refs', self.sh)
        self.assertIn('--branch "$tag" --depth 1', self.sh)
        self.assertIn('--channel', self.sh)
        self.assertIn('CHANNEL="latest"', self.sh)
        text = (ROOT / 'install.ps1').read_text(encoding='utf-8-sig')
        for token in ("[string]$Channel = 'latest'", 'ls-remote --tags --refs', '--branch $tag --depth 1'):
            self.assertIn(token, text)

    def test_install_sh_rejects_unknown_channel(self):
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash が無い')
        done = subprocess.run([bash, str(ROOT / 'install.sh'), '--channel', 'beta', '--host', 'cursor', '--vault', 'x', '--yes'],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('--channel', done.stderr.decode('utf-8'))

    @unittest.skipIf(os.name == 'nt', 'install.sh は Mac・Linux 用。Windows は install.ps1')
    def test_install_sh_picks_latest_tag_numerically(self):
        bash = shutil.which('bash')
        if not bash:
            self.skipTest('bash が無い')
        match = re.search(r'# latest_tag begin\n(.*?)# latest_tag end', self.sh, re.S)
        self.assertIsNotNone(match)
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder) / 'git'
            fake.write_text('#!/bin/sh\nprintf "a\\trefs/tags/v0.9.0\\nb\\trefs/tags/v0.14.2\\nc\\trefs/tags/v0.10.1\\nd\\trefs/tags/v0.14.2-rc1\\ne\\trefs/tags/other\\n"\n', encoding='utf-8')
            fake.chmod(0o755)
            script = 'PY=%s\nREPO=x/y\n%s\nlatest_tag' % (shlex.quote(sys.executable), match.group(1))
            env = dict(os.environ, PATH=folder + os.pathsep + os.environ.get('PATH', ''))
            done = subprocess.run([bash, '-c', script], stdout=subprocess.PIPE, env=env, timeout=60)
        self.assertEqual(done.stdout.decode('utf-8').strip(), 'v0.14.2')

    def test_install_ps1_is_hardened(self):
        text = (ROOT / 'install.ps1').read_text(encoding='utf-8-sig')
        self.assertNotIn('Sort-Object Name', text)
        self.assertIn('PadLeft', text)  # 版を数値で比べる
        # Stop のまま標準エラーを捨てると 5.1 で例外になる。素の `2>$null` / `*> $null` は Invoke-Quiet の中だけ
        for line in text.splitlines():
            if line.lstrip().startswith('#'):
                continue
            if '2>$null' in line or '*> $null' in line:
                with self.subTest(line=line.strip()):
                    self.assertIn('Invoke-Quiet', line)
        # codex で見つからないとき PluginDir が空のまま Join-Path に届かない
        self.assertIn("if (-not $PluginDir -or -not (Test-Path (Join-Path $PluginDir 'scripts/setup.py')))", text)

    def test_install_ps1_exists_with_same_options(self):
        text = (ROOT / 'install.ps1').read_text(encoding='utf-8-sig')
        for token in ('param(', '$Local', '$Vault', '$Connector', '$Yes', 'claude plugin marketplace add', 'claude plugin install',
                      'claude plugin update', 'doctor.py', 'setup.py', '設定を始める', '$Entrance', 'agy plugin install',
                      'codex plugin marketplace add', 'codex plugin add', 'pull --ff-only', '.cursor/plugins/local', 'cursor'):
            self.assertIn(token, text)
        self.assertNotIn('RunAs', text)

    def test_installers_print_next_step(self):
        for name in ('install.sh', 'install.ps1'):
            text = (ROOT / name).read_text(encoding='utf-8-sig')
            for phrase in ('設定を始める', '覚えて', '記憶フォルダ'):
                with self.subTest(name=name, phrase=phrase):
                    self.assertIn(phrase, text)


class Doctor(unittest.TestCase):
    def test_unconfigured_reports_missing_and_exits_1(self):
        with tempfile.TemporaryDirectory() as folder:
            done = run_doctor({'WORK_AGENT_CONFIG': str(Path(folder) / 'none.json')}, '--json')
        self.assertEqual(done.returncode, 1)
        result = json.loads(done.stdout.decode('utf-8'))
        self.assertEqual(sorted(result), ['failed', 'items', 'ok'])
        self.assertFalse(result['ok'])
        items = by_key(result)
        self.assertEqual(list(items), KEYS)
        for key in ('config', 'vault', 'starters'):
            self.assertFalse(items[key]['ok'], key)
            self.assertTrue(items[key]['hint'], key)
            self.assertIn(key, result['failed'])
        for item in items.values():
            self.assertEqual(sorted(item), ['detail', 'hint', 'key', 'label', 'ok', 'required'])
        self.assertNotIn('gemini', items)
        self.assertTrue(items['python']['ok'])
        self.assertTrue(items['hooks']['ok'])

    def test_configured_local_vault_passes_vault_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            vault = base / 'v'
            env = {'WORK_AGENT_CONFIG': str(base / 'cfg' / 'config.json')}
            done = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / 'setup.py'), '--vault', str(vault), '--yes'],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=str(ROOT), timeout=120,
                                  env=dict(os.environ, PYTHONUTF8='1', **env))
            self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
            items = by_key(json.loads(run_doctor(env, '--json').stdout.decode('utf-8')))
            for key in ('config', 'vault', 'starters', 'hooks'):
                self.assertTrue(items[key]['ok'], (key, items[key]))
            (vault / 'index.md').unlink()
            items = by_key(json.loads(run_doctor(env, '--json').stdout.decode('utf-8')))
            self.assertFalse(items['starters']['ok'])
            self.assertIn('index.md', items['starters']['detail'])
            shutil.rmtree(str(vault))
            items = by_key(json.loads(run_doctor(env, '--json').stdout.decode('utf-8')))
            self.assertFalse(items['vault']['ok'])

    def test_connector_mode_is_ok(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / 'config.json'
            config.write_text(json.dumps({'vault_access': 'connector', 'vault_hint': 'テストのドライブ'}), encoding='utf-8')
            items = by_key(json.loads(run_doctor({'WORK_AGENT_CONFIG': str(config)}, '--json').stdout.decode('utf-8')))
        for key in ('config', 'vault', 'starters'):
            self.assertTrue(items[key]['ok'], key)
        self.assertIn('テストのドライブ', items['vault']['detail'])

    def test_text_output_has_marks(self):
        with tempfile.TemporaryDirectory() as folder:
            text = run_doctor({'WORK_AGENT_CONFIG': str(Path(folder) / 'none.json')}).stdout.decode('utf-8')
        self.assertIn('✗ 設定ファイル', text)
        self.assertIn('✓ Python', text)
        self.assertIn('→', text)

    def test_summarize_ignores_optional(self):
        items = [doctor.item('a', 'A', True), doctor.item('b', 'B', False, required=False)]
        self.assertTrue(doctor.summarize(items)['ok'])
        items.append(doctor.item('c', 'C', False, hint='直す'))
        self.assertEqual(doctor.summarize(items)['failed'], ['c'])


class StartCommand(unittest.TestCase):
    def test_start_command_has_description(self):
        text = (ROOT / 'commands' / 'start.md').read_text(encoding='utf-8')
        match = re.match(r'---\n(.*?)\n---\n', text, re.S)
        self.assertIsNotNone(match)
        self.assertRegex(match.group(1), r'(?m)^description: \S')
        self.assertIn('setup', text)

    def test_setup_skill_triggers_on_casual_phrases(self):
        text = (ROOT / 'skills' / 'setup' / 'SKILL.md').read_text(encoding='utf-8')
        head = text.split('---', 2)[1]
        for phrase in ('設定を始める', '使い始めたい', '初期設定', 'セットアップ'):
            self.assertIn(phrase, head)
        self.assertIn('最初の5分', text)
        # 仕事のエージェント向けの追加の設定は work-setup（setup のあとに続けて行う）
        extra = (ROOT / 'skills' / 'work-setup' / 'SKILL.md').read_text(encoding='utf-8').split('---', 2)[1]
        for phrase in ('自分専用にして', '`setup` のあとに続けて行う'):
            self.assertIn(phrase, extra)


class ReadmeAndDocs(unittest.TestCase):
    def test_readme_quickstart_comes_first(self):
        text = (ROOT / 'README.ja.md').read_text(encoding='utf-8')
        details = (ROOT / 'docs' / 'details.ja.md').read_text(encoding='utf-8')
        # README は、仕事での価値（4つの柱）→ 定期実行 → すぐ使い始める の順。入れ方の細かい説明は docs/details.ja.md
        self.assertLess(text.index('## 仕事で役に立つ4つの柱'), text.index('## すぐ使い始める（3分）'))
        self.assertLess(text.index('## すぐ使い始める（3分）'), text.index('## スマホ・ほかのAIアプリでも使う'))
        for phrase in ('/plugin marketplace add', '/plugin install', '設定を始める', 'codex plugin add'):
            self.assertIn(phrase, text)
        for phrase in ('install.sh', 'install.ps1', 'doctor.py', 'claude plugin uninstall', 'docs/cloud.md'):
            self.assertIn(phrase, details)
        # 端末なしの方法が、端末の方法より先
        self.assertLess(text.index('/plugin marketplace add'), details.index('curl -fsSL'))

    def test_readme_state_section_has_no_real_device_notes(self):
        readme = (ROOT / 'README.ja.md').read_text(encoding='utf-8')
        text = (ROOT / 'docs' / 'details.ja.md').read_text(encoding='utf-8')
        state = text[text.index('## 状態'):]
        for phrase in ('動くもの', '初回設定'):
            self.assertIn(phrase, state)
        # 実機確認の状況は公開の文書に書かない（SPEC.md）
        for doc in (readme, state):
            self.assertNotIn('実機', doc)
        self.assertNotIn('2026-11-21', state)
        self.assertIn('## 記憶フォルダの中身', readme)

    def test_architecture_diagram_is_an_image_not_html(self):
        self.assertFalse((ROOT / 'docs' / 'architecture.html').exists())
        self.assertTrue((ROOT / 'docs' / 'images' / 'architecture.png').is_file())

    def test_cloud_doc_has_examples(self):
        text = (ROOT / 'docs' / 'cloud.md').read_text(encoding='utf-8')
        for phrase in ('extraKnownMarketplaces', 'enabledPlugins', '--connector', '--yes', 'marketplace add'):
            self.assertIn(phrase, text)


class InstallerIsolatedPython(unittest.TestCase):
    """python -c は作業ディレクトリのモジュールを読まないよう -I を付ける（0.15.1）。"""

    def test_every_python_c_call_has_isolated_flag(self):
        for name in ('install.sh', 'install.ps1'):
            for n, line in enumerate((ROOT / name).read_text(encoding='utf-8').splitlines(), 1):
                if re.search(r'(?<![\w-])-c(?=\s|$)', line) and re.search(r'\$PY\b|\bPy\b|\$candidate|@extra', line):
                    self.assertRegex(line, r'-I\b[^|]*-c(\s|$)', '%s:%d に -I が無い: %s' % (name, n, line))


if __name__ == '__main__':
    unittest.main()

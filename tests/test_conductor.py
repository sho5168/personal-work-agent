"""指揮の1枚（rules/AGENTS.md）が、入口ごとに正しい形で渡ること。仮の HOME で動かし、実際の ~ には触れない。"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import conductor  # noqa: E402
import output_format  # noqa: E402

MARK = '[指揮（'


def run_hook(args, stdin, env):
    full = dict(os.environ)
    full.update(env)
    return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'hook.py')] + args, input=stdin.encode('utf-8'),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=full, cwd=str(ROOT))


class Conductor(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        base = Path(self.folder.name)
        self.env = {'WORK_AGENT_CONFIG': str(base / 'none.json'), 'HOME': str(base), 'USERPROFILE': str(base)}

    def tearDown(self):
        self.folder.cleanup()

    def context(self, args, payload):
        done = run_hook(args, json.dumps(payload) if payload is not None else '', self.env)
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace'))
        return done.stdout.decode('utf-8')

    def test_mdc_is_in_sync_and_always_applied(self):
        self.assertTrue(conductor.is_current(), '`python -X utf8 scripts/conductor.py --write` で作り直す')
        text = (ROOT / 'rules' / 'personal-work-agent.mdc').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('---\ndescription: '))
        head = text.split('---')[1]
        self.assertIn('alwaysApply: true', head)
        self.assertEqual(len(head.strip().splitlines()), 2)
        self.assertIn(conductor.source_text().strip(), text)
        done = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'conductor.py'), '--check'], cwd=str(ROOT))
        self.assertEqual(done.returncode, 0)

    def test_skill_is_in_sync_with_skill_text(self):
        self.assertTrue(conductor.skill_is_current(), '`python -X utf8 scripts/conductor.py --write` で作り直す')
        path = ROOT / 'skills' / 'using-personal-work-agent' / 'SKILL.md'
        text = path.read_text(encoding='utf-8')
        self.assertEqual(text, conductor.skill_text())
        self.assertNotIn('\r', text)
        match = re.match(r'---\n(.*?)\n---\n', text, re.S)
        self.assertIsNotNone(match)
        lines = match.group(1).splitlines()
        self.assertIn('name: using-personal-work-agent', lines)
        self.assertEqual(path.parent.name, 'using-personal-work-agent')
        desc = [line for line in lines if line.startswith('description:')]
        self.assertEqual(len(desc), 1)
        self.assertNotIn('<', desc[0])
        self.assertNotIn('>', desc[0])
        self.assertIn('[指揮（personal-work-agent）]', desc[0])
        after = text[match.end():].lstrip('\n')
        self.assertIn('conductor.py --write', after.splitlines()[0])
        self.assertIn(conductor.source_text().strip(), text)

    def test_every_skill_is_named_in_conductor_and_hook_text(self):
        names = sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md'))
        self.assertIn('using-personal-work-agent', names)
        hook = conductor.hook_text('cursor')
        for name in names:
            self.assertIn('`%s`' % name, conductor.source_text())
            self.assertIn(name, hook)

    def test_audit_rule_survives_each_entrance_once(self):
        entrypoints = [conductor.hook_text(host) for host in ('claude-code', 'codex')]
        entrypoints.extend([conductor.mdc_text(), conductor.source_text(), conductor.skill_text()])
        for text in entrypoints:
            self.assertEqual(text.count('同梱の `audit-skill-run` で、その実行の漏れを1回だけ点検する。'), 1)
            self.assertIn('次の業務スキルに進む前、または利用者へ完了を報告する前に', text)

    def test_audit_procedure_lives_in_audit_skill_run(self):
        text = (ROOT / 'skills' / 'audit-skill-run' / 'SKILL.md').read_text(encoding='utf-8')
        for needle in ('点検そのものは点検しない（再点検しない）', 'audit_skills.py classify', 'audit_skills.py set',
                       '1回だけ「このスキルを業務スキルとして', 'pwa-auditor', 'pwa_auditor', '[監査] <スキル名> — ok・指摘0件',
                       '[監査の当たり]', '[監査の外れ]', 'audit_gate.py begin', 'audit_gate.py submit',
                       '複数の業務をまとめて始めない', '自動の管理が止まっている', '次の業務スキルに進む前、または利用者へ完了を報告する前に'):
            self.assertIn(needle, text)

    def test_cursor_manifest_loads_rules(self):
        data = json.loads((ROOT / '.cursor-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(data.get('rules'), './rules/')

    def test_hook_text_is_compact_and_has_no_duplicated_sections(self):
        text = conductor.hook_text()
        self.assertTrue(text.startswith(MARK))
        self.assertLessEqual(len(text), 3500)
        self.assertNotIn(output_format.INSTRUCTION, text)
        self.assertNotIn('会話の最初に', text)
        for word in ('守ること', '手順書', '記憶フォルダ', 'setup'):
            self.assertIn(word, text)

    def test_claude_code_and_codex_get_conductor_and_output_rule_once(self):
        for host, payload in (('claude-code', {'hook_event_name': 'SessionStart'}), ('codex', {'hookEventName': 'SessionStart'})):
            with self.subTest(host=host):
                out = json.loads(self.context(['session-start', '--host', host], payload))
                text = out['hookSpecificOutput']['additionalContext']
                self.assertIn(MARK, text)
                self.assertEqual(text.count(output_format.INSTRUCTION), 1)

    def test_other_entrances_and_print_do_not_get_it(self):
        for host, fmt in (('antigravity', 'antigravity'), ('cursor', 'cursor')):
            with self.subTest(host=host):
                out = self.context(['session-start', '--host', host, '--format', fmt], {})
                self.assertNotIn(MARK, out)
                self.assertIn('出力形式の規則', out)
        for host in ('claude-code', 'codex', 'antigravity', 'cursor'):
            with self.subTest(print=host):
                self.assertNotIn(MARK, self.context(['session-start', '--host', host, '--print'], None))

    def test_every_skill_is_listed_in_source_and_hook(self):
        names = sorted(p.name for p in (ROOT / 'skills').iterdir() if (p / 'SKILL.md').is_file())
        self.assertGreaterEqual(len(names), 22)
        listed = conductor.sections(conductor.source_text())['手順書（スキル）の使い所']
        hooked = conductor.hook_text('cursor')   # 一覧を省くのは claude-code・codex だけ
        for name in names:
            with self.subTest(skill=name):
                self.assertIn('`%s`:' % name, listed)
                self.assertIn('`%s`:' % name, hooked)

    def test_skill_list_is_left_out_of_claude_code_and_codex_hook_text_only(self):
        names = sorted(p.name for p in (ROOT / 'skills').iterdir() if (p / 'SKILL.md').is_file())
        for host in ('claude-code', 'codex'):
            text = conductor.hook_text(host)
            with self.subTest(host=host):
                self.assertIn('話題に合う手順書があれば、その手順書に従う。', text)
                self.assertIn('`setup.py` は入口の名前', text)   # スクリプトの場所の段落は残る
                self.assertNotIn('**設定**', text)
                for name in names:
                    self.assertNotIn('`%s`:' % name, text)
        self.assertEqual(conductor.hook_text(), conductor.hook_text('claude-code'))
        self.assertIn('**設定**', conductor.hook_text('cursor'))
        # 一覧は、Cursor の .mdc・スキル・Antigravity が読む正本には残る
        mdc = (ROOT / 'rules' / 'personal-work-agent.mdc').read_text(encoding='utf-8')
        skill = (ROOT / 'skills' / 'using-personal-work-agent' / 'SKILL.md').read_text(encoding='utf-8')
        for text in (conductor.source_text(), mdc, skill):
            for name in names:
                self.assertIn('`%s`:' % name, text)

    def test_hook_text_drops_lines_the_memory_rules_already_say(self):
        source = conductor.source_text()
        for mark in conductor.HOOK_DUPLICATE_LINES:
            self.assertEqual(sum(1 for line in source.split('\n') if line.lstrip('- ').startswith(mark)), 1, mark)
        for host in ('claude-code', 'codex', 'cursor'):
            text = conductor.hook_text(host)
            for mark in conductor.HOOK_DUPLICATE_LINES:
                self.assertNotIn(mark, text, host)
            for kept in ('予定は読む・登録するだけ', '取り消せない操作は', '口調は簡潔で丁寧に', '設定の禁止語', 'キー・トークンの値'):
                self.assertIn(kept, text, host)
        for mark in conductor.HOOK_DUPLICATE_LINES:   # 常時ルール（Cursor・Antigravity）とスキルには残る
            self.assertIn(mark, source)
            self.assertIn(mark, (ROOT / 'rules' / 'personal-work-agent.mdc').read_text(encoding='utf-8'))

    def test_claude_code_hook_output_has_no_duplicated_rule_lines(self):
        import tempfile as _t
        with _t.TemporaryDirectory() as folder:
            vault = Path(folder) / 'vault'
            vault.mkdir()
            (vault / 'settings.md').write_text('# 設定\n- 呼び方: テスト\n', encoding='utf-8')
            env = dict(self.env, WORK_AGENT_VAULT=str(vault), WORK_AGENT_MEMORY_BOOT='1')
            for host in ('claude-code', 'codex'):
                out = run_hook(['session-start', '--host', host], json.dumps({'hook_event_name': 'SessionStart', 'source': 'startup'}), env)
                text = json.loads(out.stdout.decode('utf-8'))['hookSpecificOutput']['additionalContext']
                with self.subTest(host=host):
                    self.assertIn('[記憶のルール（personal-work-agent）]', text)
                    self.assertIn(MARK, text)
                    for mark in conductor.HOOK_DUPLICATE_LINES:
                        self.assertNotIn(mark, text)
                    self.assertNotIn('**設定**', text)
                    self.assertNotIn('案件が特定できたら', text)   # 案件が無い記憶フォルダ

    def test_source_has_memory_section_and_output_rule_once(self):
        text = conductor.source_text()
        self.assertIn('## 記憶フォルダ', text)
        self.assertIn('config.json', text)
        self.assertEqual(text.count(output_format.INSTRUCTION), 1)
        self.assertLessEqual(len(text), 7000)

    def test_hook_text_shows_configured_vault_or_not_set(self):
        saved = {k: os.environ.get(k) for k in ('WORK_AGENT_VAULT', 'WORK_AGENT_CONFIG', 'HOME', 'USERPROFILE')}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                os.environ['HOME'] = os.environ['USERPROFILE'] = str(base)
                os.environ['WORK_AGENT_CONFIG'] = str(base / 'config.json')
                os.environ.pop('WORK_AGENT_VAULT', None)
                self.assertIn('記憶フォルダ: まだ決まっていません', conductor.hook_text())
                vault = base / 'my-vault'
                (base / 'config.json').write_text(json.dumps({'vault': str(vault)}), encoding='utf-8')
                self.assertIn('記憶フォルダ: %s' % vault, conductor.hook_text())
                (base / 'config.json').write_text('{broken', encoding='utf-8')
                self.assertIn('まだ決まっていません', conductor.hook_text())
                other = base / 'env-vault'
                os.environ['WORK_AGENT_VAULT'] = str(other)
                self.assertIn('記憶フォルダ: %s' % other, conductor.hook_text())
                self.assertEqual(conductor.hook_text().count(output_format.INSTRUCTION), 0)
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == '__main__':
    unittest.main()

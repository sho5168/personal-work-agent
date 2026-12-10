"""プラグインの構成の点検（標準ライブラリだけ）。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'scripts'
SKILL = ROOT / 'skills' / 'dream' / 'SKILL.md'


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding='utf-8'))


def local_imports(path):
    """scripts/ の中のモジュールを指す import（関数の中のものも含む）。"""
    names = {p.stem for p in SCRIPTS.glob('*.py')}
    found = set()
    for line in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'\s*(?:import|from)\s+(\w+)', line)
        if m and m.group(1) in names:
            found.add(m.group(1))
    return found


class PluginLayout(unittest.TestCase):
    def test_versions_agree_everywhere(self):
        for relative in ('.claude-plugin/plugin.json', '.codex-plugin/plugin.json', '.cursor-plugin/plugin.json',
                         '.antigravity-plugin/plugin.json'):
            self.assertEqual(load(relative)['version'], '1.5.0', relative)
        self.assertEqual(load('.claude-plugin/marketplace.json')['plugins'][0]['version'], '1.5.0')

    def test_manifests_are_valid_and_named(self):
        data = load('.claude-plugin/plugin.json')
        self.assertEqual(data['name'], 'memory-dreaming')
        self.assertEqual(data['version'], '1.5.0')
        market = load('.claude-plugin/marketplace.json')
        self.assertEqual(market['name'], 'memory-dreaming')
        self.assertEqual([p['name'] for p in market['plugins']], ['memory-dreaming'])
        for relative in ('.codex-plugin/plugin.json', '.cursor-plugin/plugin.json', '.antigravity-plugin/plugin.json'):
            with self.subTest(relative=relative):
                self.assertEqual(load(relative)['name'], 'memory-dreaming')
                self.assertEqual(load(relative)['version'], data['version'])
        self.assertEqual(load('.agents/plugins/marketplace.json')['plugins'][0]['name'], 'memory-dreaming')

    def test_no_commands_or_mcp(self):
        for relative in ('commands', '.mcp.json', 'hooks.json'):
            self.assertFalse((ROOT / relative).exists(), relative)

    def test_hooks_json_points_to_existing_script(self):
        data = load('hooks/hooks.json')
        self.assertEqual(set(data['hooks']), {'SessionStart', 'SessionEnd'})
        for event, groups in data['hooks'].items():
            for group in groups:
                for hook in group['hooks']:
                    with self.subTest(event=event):
                        self.assertEqual(hook['type'], 'command')
                        self.assertTrue(hook['command'].endswith('|| true'))
                        self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/memory_hook.py', hook['command'])
                        self.assertIn('2>/dev/null', hook['command'])
                        self.assertLessEqual(hook['timeout'], 10)
        self.assertTrue((SCRIPTS / 'memory_hook.py').is_file())

    def test_skill_has_frontmatter(self):
        self.assertTrue(SKILL.is_file())
        text = SKILL.read_text(encoding='utf-8')
        m = re.match(r'---\n(.*?)\n---\n', text, re.S)
        self.assertIsNotNone(m)
        self.assertIn('name: dream', m.group(1).splitlines())
        self.assertIn('description:', m.group(1))

    def test_skill_description_has_no_angle_brackets_and_no_icon_key(self):
        for path in sorted(ROOT.glob('skills/*/SKILL.md')):
            with self.subTest(skill=path.parent.name):
                m = re.match(r'---\n(.*?)\n---\n', path.read_text(encoding='utf-8'), re.S)
                self.assertIsNotNone(m)
                for line in m.group(1).splitlines():
                    if line.startswith('description:'):
                        self.assertNotIn('<', line)
                        self.assertNotIn('>', line)
        self.assertNotIn('icon', load('.claude-plugin/plugin.json'))

    def test_scripts_named_in_skill_exist(self):
        text = SKILL.read_text(encoding='utf-8')
        named = set(re.findall(r'scripts>?/(\w+)\.py', text))
        self.assertEqual(named, {'claude_memory', 'memory_check', 'memory_backup', 'memory_apply'})
        for name in sorted(named):
            self.assertTrue((SCRIPTS / (name + '.py')).is_file(), name)

    def test_local_imports_resolve_within_scripts(self):
        names = {p.stem for p in SCRIPTS.glob('*.py')}
        for path in sorted(SCRIPTS.glob('*.py')):
            with self.subTest(script=path.name):
                for module in local_imports(path):
                    self.assertIn(module, names)
        # 標準ライブラリでも scripts/ の中でもない import が無いこと（任意の import は try の中だけ）
        stdlib = getattr(sys, 'stdlib_module_names', None)
        if stdlib is None:
            return
        for path in sorted(SCRIPTS.glob('*.py')):
            with self.subTest(script=path.name, kind='third-party'):
                for line in path.read_text(encoding='utf-8').splitlines():
                    m = re.match(r'(?:import|from)\s+(\w+)', line)
                    if m:
                        top = m.group(1)
                        self.assertTrue(top in stdlib or top in names or top == '__future__', '%s: %s' % (path.name, line))


if __name__ == '__main__':
    unittest.main()

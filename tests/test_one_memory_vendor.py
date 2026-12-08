"""同梱した記憶の部分（one-memory から写したスクリプト・手順書・雛形）が、写したまま変わっていないことを確かめる。

直すときは one-memory で直し、tools/sync_one_memory.py で写す（ここで直接直さない）。
このプラグイン自身のファイル（scripts/memory_extension.py など）は、写したものの一覧に載らず、ここでは見ない。
環境変数 ONE_MEMORY_DIR に one-memory のチェックアウトを指すと、正本との一致も確かめる。
"""
import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / 'tools' / 'ONE_MEMORY_UPSTREAM.json'


class OneMemoryVendor(unittest.TestCase):
    def test_manifest_and_files(self):
        data = json.loads(MANIFEST.read_text(encoding='utf-8'))
        self.assertEqual(data['source'], 'sho5168/one-memory')
        self.assertTrue(data['version'])
        files = data['files']
        self.assertIn('skills/memory-core/SKILL.md', files)
        self.assertIn('skills/dreaming/SKILL.md', files)
        self.assertIn('skills/dream/SKILL.md', files)  # memory-dreaming（one-memory 経由）
        self.assertIn('scripts/memory_hook.py', files)
        self.assertNotIn('skills/dreaming/UPSTREAM.json', files)
        self.assertTrue(any(f.startswith('scripts/') for f in files))
        self.assertTrue(any(f.startswith('templates/') for f in files))
        for rel, digest in files.items():
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel + ' が無い')
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(actual, digest, rel + ' が写したものと違う。one-memory で直して tools/sync_one_memory.py で写す')

    def test_no_unlisted_files_in_vendored_skills(self):
        data = json.loads(MANIFEST.read_text(encoding='utf-8'))
        listed = set(data['files'])
        for name in sorted({f.split('/')[1] for f in listed if f.startswith('skills/')}):
            for path in (ROOT / 'skills' / name).rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts:
                    self.assertIn(path.relative_to(ROOT).as_posix(), listed)

    def test_no_third_level_manifest(self):
        self.assertFalse((ROOT / 'skills' / 'dreaming' / 'UPSTREAM.json').exists())

    def test_own_files_are_not_vendored(self):
        listed = set(json.loads(MANIFEST.read_text(encoding='utf-8'))['files'])
        for rel in ('scripts/memory_extension.py', 'scripts/agent_config.py', 'scripts/agent_paths.py', 'scripts/agent_services.py', 'scripts/work_skills.py',
                    'scripts/ai_usage_categories.py', 'skills/work-setup/SKILL.md', 'skills/agent-core/SKILL.md',
                    'templates/settings-work.md'):
            self.assertNotIn(rel, listed)
            self.assertTrue((ROOT / rel).is_file(), rel)

    @unittest.skipUnless(os.environ.get('ONE_MEMORY_DIR'), 'ONE_MEMORY_DIR 未設定')
    def test_matches_upstream(self):
        result = subprocess.run([sys.executable, str(ROOT / 'tools' / 'sync_one_memory.py'),
                                 '--from', os.environ['ONE_MEMORY_DIR'], '--check'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()

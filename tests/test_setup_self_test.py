"""初回設定（setup.run）の通し点検。一時フォルダと仮の設定だけを使う（旧 setup.py self-test）。"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import setup  # noqa: E402
import work_config  # noqa: E402


class SetupSelfTest(unittest.TestCase):
    def test_setup_end_to_end(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            saved = {k: os.environ.get(k) for k in ('WORK_AGENT_CONFIG', 'WORK_AGENT_VAULT')}
            os.environ['WORK_AGENT_CONFIG'] = str(base / 'cfg' / 'config.json')
            os.environ.pop('WORK_AGENT_VAULT', None)
            lines = []
            try:
                try:
                    work_config.vault_path()
                    raise AssertionError('未設定なのに記憶フォルダが決まった')
                except work_config.VaultNotConfigured:
                    pass
                vault = base / 'my vault'
                setup.run(str(vault), 'claude-code', assume_yes=True, out=lines.append)
                assert work_config.vault_path() == vault, work_config.vault_path()
                for name in ('index.md', 'decisions.md', 'review-notes.md', 'GOAL.md', 'settings.md'):
                    assert (vault / name).is_file(), name
                for name in setup.STARTER_FOLDERS:
                    readme = (vault / name / 'README.md').read_text(encoding='utf-8')
                    assert '| パス | 何のファイルか |' in readme, name
                assert (vault / 'ledger' / 'README.md').is_file()   # 新しい記憶フォルダには台帳フォルダを作る
                assert '## ログ' in next((vault / 'diary').glob('2*.md')).read_text(encoding='utf-8')
                assert list((vault / 'diary').glob('*.md'))
                # 2回目: 既存のファイルは上書きしない
                (vault / 'decisions.md').write_text('利用者が書いた内容\n', encoding='utf-8')
                before = (base / 'cfg' / 'config.json').read_text(encoding='utf-8')
                setup.run(str(vault), 'claude-code', assume_yes=True, out=lines.append)
                assert (vault / 'decisions.md').read_text(encoding='utf-8') == '利用者が書いた内容\n'
                assert (base / 'cfg' / 'config.json').read_text(encoding='utf-8') == before
                # 別の記憶フォルダを --yes だけでは、既存の設定を書き換えない
                other = base / 'other'
                setup.run(str(other), 'claude-code', assume_yes=True, out=lines.append)
                assert work_config.vault_path() == vault
                setup.run(str(other), 'claude-code', assume_yes=True, overwrite_config=True, out=lines.append)
                assert work_config.vault_path() == other
                # 設定.md が既にあるときは settings.md を作らない
                third = base / 'third'
                third.mkdir()
                (third / '設定.md').write_text('x', encoding='utf-8')
                setup.copy_starters(third)
                assert not (third / 'settings.md').exists()
                # 候補の検出（偽の HOME で）。おすすめは出さず、見つかったものを並べる
                fake = base / 'home'
                (fake / 'Documents').mkdir(parents=True)
                assert [p for _, p in setup.vault_candidates(fake, [])] == [fake / 'Documents' / setup.VAULT_FOLDER_NAME]
                (fake / 'Dropbox').mkdir()
                (fake / 'OneDrive - 会社').mkdir()
                found = [p for _, p in setup.vault_candidates(fake, [])]
                assert fake / 'OneDrive - 会社' / setup.VAULT_FOLDER_NAME in found and fake / 'Dropbox' / setup.VAULT_FOLDER_NAME in found
                assert found[-1] == fake / 'Documents' / setup.VAULT_FOLDER_NAME
                # 対話（入力を差し込む）
                answers = iter([str(base / 'ask'), 'y'])
                os.environ['WORK_AGENT_CONFIG'] = str(base / 'cfg2' / 'config.json')
                setup.run(input_fn=lambda _q: next(answers), out=lines.append)
                assert work_config.vault_path() == base / 'ask'
                try:
                    setup.run(str(base / 'x'), 'gemini', assume_yes=True, out=lines.append)
                    raise AssertionError('不正な host が通った')
                except setup.SetupError:
                    pass
            finally:
                for key, value in saved.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value

if __name__ == '__main__':
    unittest.main()

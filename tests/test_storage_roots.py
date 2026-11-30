"""storage_roots.py と setup.py の記憶フォルダ候補（会社の保存先を先に、会社のPCでは個人のクラウドを出さない）の確認。"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import setup as setup_module  # noqa: E402
import storage_roots  # noqa: E402


class Roots(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = Path(self.folder.name) / '山田 太郎'
        self.home.mkdir()

    def tearDown(self):
        self.folder.cleanup()

    def mk(self, *parts):
        path = self.home.joinpath(*parts)
        path.mkdir(parents=True)
        return path

    def labels(self, work_pc=None):
        return [(label, p) for label, p in setup_module.vault_candidates(self.home, [], work_pc)]

    def test_personal_clouds_are_never_candidates(self):
        self.mk('OneDrive')
        self.mk('Dropbox')
        self.mk('Library', 'Mobile Documents', 'com~apple~CloudDocs')
        self.mk('Library', 'CloudStorage', 'GoogleDrive-x', 'My Drive')
        items = self.labels()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0][1], self.home / 'PersonalAgent')
        self.assertIn('このPCの中だけ', items[0][0])
        self.assertIn('共有されません', items[0][0])
        self.assertEqual(setup_module.recommended_vault(self.home, []), self.home / 'PersonalAgent')

    def test_company_onedrive_first_then_local(self):
        self.mk('OneDrive')
        company = self.mk('OneDrive - 株式会社 サンプル')
        items = self.labels()
        self.assertEqual(items[0], ('会社の OneDrive（株式会社 サンプル）', company / 'PersonalAgent'))
        self.assertEqual(len(items), 2)
        self.assertIn('このPCの中だけ', items[1][0])

    def test_mac_cloudstorage_names(self):
        company = self.mk('Library', 'CloudStorage', 'OneDrive-Contoso')
        self.mk('Library', 'CloudStorage', 'OneDrive-Personal')
        self.mk('Library', 'CloudStorage', 'OneDrive-SharedLibraries-Contoso')
        items = self.labels()
        self.assertEqual(items[0][1], company / 'PersonalAgent')
        self.assertEqual(items[0][0], '会社の OneDrive（Contoso）')
        self.assertEqual(len([1 for label, _ in items if 'OneDrive' in label]), 1)

    def test_sharepoint_synced_folder_is_listed_but_not_recommended(self):
        onedrive = self.mk('OneDrive - Contoso')
        library = self.mk('Contoso', '営業部 - 共有ドキュメント')
        items = self.labels()
        self.assertEqual(items[0][1], onedrive / 'PersonalAgent')
        self.assertTrue(any(p == library / 'PersonalAgent' and label.startswith('会社の SharePoint') for label, p in items))
        # 会社の OneDrive が無いときは、SharePoint の同期フォルダを探さない（名前だけでは判別できない）

    def test_dropbox_business(self):
        company = self.mk('Dropbox (サンプル社)')
        self.mk('Dropbox')
        items = self.labels()
        self.assertEqual(items[0], ('会社の Dropbox（サンプル社）', company / 'PersonalAgent'))

    def test_documents_under_onedrive_is_labeled(self):
        onedrive = self.mk('OneDrive - Contoso')
        (onedrive / 'Documents').mkdir()
        try:
            (self.home / 'Documents').symlink_to(onedrive / 'Documents', target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('シンボリックリンクを作れない環境')
        kind, label = storage_roots.classify_path(self.home / 'Documents' / 'PersonalAgent', self.home, [])
        self.assertEqual(kind, storage_roots.COMPANY)
        self.assertIn('会社の OneDrive', label)
        # 候補の重複は出さない
        paths = [p for _, p in self.labels()]
        self.assertEqual(len(paths), len(set(map(str, paths))))

    def test_interactive_lists_only_company_and_local(self):
        self.mk('OneDrive')
        company = self.mk('OneDrive - Contoso')
        lines = []
        chosen = setup_module.choose_vault_text(lambda _q: '', lines.append, self.home)
        self.assertEqual(chosen, str(company / 'PersonalAgent'))
        self.assertFalse(any('個人' in l for l in lines))
        self.assertEqual(setup_module.choose_vault_text(lambda _q: '/some/where', lambda _l: None, self.home), '/some/where')

    def test_classify_path(self):
        company = self.mk('OneDrive - Contoso')
        personal = self.mk('OneDrive')
        self.assertEqual(storage_roots.classify_path(company / 'PersonalAgent', self.home, [])[0], storage_roots.COMPANY)
        self.assertEqual(storage_roots.classify_path(personal / 'x' / 'PersonalAgent', self.home, [])[0], storage_roots.PERSONAL)
        self.assertEqual(storage_roots.classify_path(self.home / 'PersonalAgent', self.home, [])[0], storage_roots.LOCAL)


if __name__ == '__main__':
    unittest.main()

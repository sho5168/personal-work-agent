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

    def test_company_onedrive_comes_before_personal_and_is_labeled(self):
        self.mk('OneDrive')
        company = self.mk('OneDrive - 株式会社 サンプル')
        self.mk('Library', 'Mobile Documents', 'com~apple~CloudDocs')
        items = self.labels()
        self.assertEqual(items[0], ('会社の OneDrive（株式会社 サンプル）', company / 'PersonalAgent'))
        self.assertIn('個人の OneDrive', [label for label, _ in items])
        self.assertIn('個人の iCloud Drive', [label for label, _ in items])
        self.assertEqual(setup_module.recommended_vault(self.home, []), company / 'PersonalAgent')

    def test_mac_cloudstorage_names(self):
        company = self.mk('Library', 'CloudStorage', 'OneDrive-Contoso')
        self.mk('Library', 'CloudStorage', 'OneDrive-Personal')
        self.mk('Library', 'CloudStorage', 'OneDrive-SharedLibraries-Contoso')
        items = self.labels()
        self.assertEqual(items[0][1], company / 'PersonalAgent')
        self.assertEqual(items[0][0], '会社の OneDrive（Contoso）')
        self.assertEqual(len([1 for label, _ in items if 'OneDrive' in label]), 2)

    def test_work_pc_hides_personal_clouds(self):
        self.mk('OneDrive')
        self.mk('Dropbox')
        self.mk('Library', 'Mobile Documents', 'com~apple~CloudDocs')
        items = self.labels(work_pc=True)
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0][0].startswith('このPCだけ'))
        self.assertEqual(items[0][1], self.home / 'PersonalAgent')
        # 自分のPCなら出る
        self.assertEqual(len(self.labels(work_pc=False)), 4)

    def test_google_drive_by_mail_domain(self):
        corp = self.mk('Library', 'CloudStorage', 'GoogleDrive-taro@example.jp', 'マイドライブ')
        self.mk('Library', 'CloudStorage', 'GoogleDrive-taro@' + 'gmail.com', 'My Drive')
        items = self.labels(work_pc=True)
        self.assertEqual(items[0][1], corp / 'PersonalAgent')
        self.assertTrue(items[0][0].startswith('Google ドライブ（会社のアカウントらしい'))
        self.assertFalse(any('gmail' in label for label, _ in items))

    def test_sharepoint_synced_folder_is_listed_but_not_recommended(self):
        onedrive = self.mk('OneDrive - Contoso')
        library = self.mk('Contoso', '営業部 - 共有ドキュメント')
        items = self.labels()
        self.assertEqual(items[0][1], onedrive / 'PersonalAgent')
        self.assertTrue(any(p == library / 'PersonalAgent' and label.startswith('会社の SharePoint') for label, p in items))
        # 会社の OneDrive が無いときは、SharePoint の同期フォルダを探さない（名前だけでは判別できない）
        self.assertEqual(storage_roots.find_roots(self.home, [])[0]['kind'], storage_roots.COMPANY)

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

    def test_classify_path(self):
        company = self.mk('OneDrive - Contoso')
        personal = self.mk('OneDrive')
        self.assertEqual(storage_roots.classify_path(company / 'PersonalAgent', self.home, [])[0], storage_roots.COMPANY)
        self.assertEqual(storage_roots.classify_path(personal / 'x' / 'PersonalAgent', self.home, [])[0], storage_roots.PERSONAL)
        self.assertEqual(storage_roots.classify_path(self.home / 'PersonalAgent', self.home, [])[0], storage_roots.LOCAL)

    def test_interactive_asks_company_pc_once(self):
        self.mk('OneDrive')
        company = self.mk('OneDrive - Contoso')
        answers = iter(['y', ''])
        lines = []
        chosen = setup_module.choose_vault_text(lambda _q: next(answers), lines.append, self.home)
        self.assertEqual(chosen, str(company / 'PersonalAgent'))
        self.assertTrue(any('個人のクラウド' in l and '出していません' in l for l in lines))
        self.assertFalse(any('個人の OneDrive' in l for l in lines if l.startswith('  1.') or l.startswith('  2.')))


if __name__ == '__main__':
    unittest.main()

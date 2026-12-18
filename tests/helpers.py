"""テスト用の仮の HOME と Claude Code のメモリを作る（標準ライブラリだけ）。"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

# 索引（SQLite）の置き場は仮のフォルダへ。背景の作り直しの起動は止める（試験が本物の ~/.work-agent に書かない・勝手に作り物が増えない）。
# 個々の試験で上書きしてよい。discover は全部の試験を先に読み込むので、ここで1回決めれば全体に効く
os.environ.setdefault('WORK_AGENT_INDEX_DIR', tempfile.mkdtemp(prefix='wa-index-'))
os.environ.setdefault('WORK_AGENT_INDEX_SPAWN', '0')

OLD = 1_000_000_000  # 2001年。「しばらく触っていない」ファイルの mtime


class HomeCase(unittest.TestCase):
    """仮の HOME の下に ~/.claude/projects/demo/memory/ を作る。"""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.home), True)
        env = {'HOME': str(self.home), 'USERPROFILE': str(self.home)}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop('CLAUDE_CONFIG_DIR', None)
        self.config = self.home / '.claude'
        self.memory = self.config / 'projects' / 'demo' / 'memory'
        self.memory.mkdir(parents=True)

    def write(self, rel, text, old=True):
        p = self.memory / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(str(p), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        if old:
            os.utime(str(p), (OLD, OLD))
        return p


def topic(name='n', desc='d', kind='user', body='body'):
    return '---\nname: %s\ndescription: %s\ntype: %s\n---\n%s\n' % (name, desc, kind, body)


def approved_run(plan, **kw):
    """dry-run で承認の印を取ってから、その印つきで適用する（propose モードの正しい手順）。"""
    import memory_apply as ma
    dry = {k: v for k, v in kw.items() if k in ('memory_dir', 'now')}
    token = ma.run(plan, **dry)['approval']
    return ma.run(plan, apply=True, approval=token, **kw)

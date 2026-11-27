"""旧名（obsidian_memory.py）の互換用。実体は vault_memory.py。新しい呼び出しは vault_memory を使う。"""
import runpy
import sys
from pathlib import Path

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).resolve().with_name('vault_memory.py')), run_name='__main__')
    sys.exit(0)
from vault_memory import *  # noqa: F401,F403

# -*- coding: utf-8 -*-
"""
启动脚本 - 解决 PyInstaller 打包中的模块导入路径问题
"""
import sys
import os
from pathlib import Path

# 处理 PyInstaller 打包环境
if getattr(sys, 'frozen', False):
    # 运行在 PyInstaller 的 .exe 中
    base_dir = sys._MEIPASS
else:
    # 在开发环境中运行
    base_dir = Path(__file__).parent

# 添加 core 目录到 Python 路径
core_dir = Path(base_dir) / 'core'
sys.path.insert(0, str(core_dir))
sys.path.insert(0, str(base_dir))

# 导入并运行 GUI
if __name__ == '__main__':
    try:
        from core.gui_app_v3 import main
        main()
    except ImportError as e:
        print(f"导入错误: {e}")
        print(f"base_dir: {base_dir}")
        print(f"core_dir: {core_dir}")
        print(f"sys.path: {sys.path}")
        raise

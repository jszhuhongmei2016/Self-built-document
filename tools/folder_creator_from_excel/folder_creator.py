import os
import re
import sys
from pathlib import Path

import pandas as pd


def sanitize_folder_name(name: str) -> str:
    """清理文件夹名称，移除非法字符"""
    name = str(name).strip()
    # 移除Windows文件系统不允许的字符
    name = re.sub(r'[\\/:*?"<>|]', '_', name)
    return name or "未命名文件夹"


def pick_excel_file() -> str:
    """获取Excel文件路径"""
    if len(sys.argv) > 1:
        return sys.argv[1]
    else:
        print("=" * 60)
        print("Excel文件夹批量创建工具")
        print("=" * 60)
        print("\n使用方法：")
        print("1. 将Excel文件拖拽到 运行.bat 文件上")
        print("2. 或在命令行中执行: python folder_creator.py your_file.xlsx")
        print("\nExcel文件要求：")
        print("- 第一列表头必须为「名称」")
        print("- 每一行对应一个要创建的文件夹名称")
        input("\n按回车键退出...")
        sys.exit(0)


def read_excel_names(excel_path: str) -> list[str]:
    """从Excel文件读取名称列"""
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"找不到Excel文件: {excel_path}")
    
    # 读取Excel文件
    try:
        df = pd.read_excel(excel_path)
    except Exception as e:
        raise ValueError(f"读取Excel文件失败: {e}")
    
    # 检查是否有"名称"列
    if "名称" not in df.columns:
        raise ValueError(f"Excel文件缺少「名称」列。当前列名: {', '.join(df.columns)}")
    
    # 获取所有非空的名称
    names = []
    for idx, value in enumerate(df["名称"], start=2):  # Excel行号从2开始（1是表头）
        if pd.isna(value) or str(value).strip() == "":
            print(f"  ⚠ 第{idx}行的名称为空，已跳过")
            continue
        names.append(str(value))
    
    return names


def create_folders(names: list[str], output_dir: str = None) -> None:
    """批量创建文件夹"""
    if output_dir is None:
        output_dir = os.getcwd()
    
    output_path = Path(output_dir)
    
    success_count = 0
    skip_count = 0
    
    print(f"\n开始创建文件夹，输出目录: {output_path}")
    print("-" * 60)
    
    for name in names:
        sanitized_name = sanitize_folder_name(name)
        folder_path = output_path / sanitized_name
        
        try:
            if folder_path.exists():
                print(f"  ⊗ 已存在: {sanitized_name}")
                skip_count += 1
            else:
                folder_path.mkdir(parents=True, exist_ok=True)
                print(f"  ✓ 已创建: {sanitized_name}")
                success_count += 1
        except Exception as e:
            print(f"  ✗ 创建失败: {sanitized_name} - {e}")
    
    print("-" * 60)
    print(f"\n执行完成!")
    print(f"  成功创建: {success_count} 个文件夹")
    if skip_count > 0:
        print(f"  已存在跳过: {skip_count} 个文件夹")
    print(f"\n文件夹位置: {output_path.absolute()}")


def main() -> None:
    """主函数"""
    try:
        # 获取Excel文件路径
        excel_path = pick_excel_file()
        
        print(f"\n正在读取Excel文件: {excel_path}")
        
        # 读取名称列表
        names = read_excel_names(excel_path)
        
        if not names:
            print("\n❌ Excel文件中没有找到有效的名称")
            input("\n按回车键退出...")
            return
        
        print(f"✓ 共读取到 {len(names)} 个文件夹名称")
        
        # 创建文件夹
        excel_dir = os.path.dirname(os.path.abspath(excel_path))
        create_folders(names, excel_dir)
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
    
    input("\n按回车键退出...")


if __name__ == "__main__":
    main()

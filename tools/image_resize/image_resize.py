import os
import sys
from pathlib import Path
from PIL import Image

# 配置参数
MAX_WIDTH = 1920  # 最大宽度
MAX_HEIGHT = 1080  # 最大高度
QUALITY = 85  # JPEG压缩质量 (1-100)
KEEP_ASPECT_RATIO = True  # 保持宽高比


def process_image(input_path: Path, output_dir: Path) -> bool:
    """处理单张图片"""
    try:
        with Image.open(input_path) as img:
            # 获取原始尺寸
            original_width, original_height = img.size
            
            # 计算新尺寸
            if KEEP_ASPECT_RATIO:
                # 保持宽高比
                ratio = min(MAX_WIDTH / original_width, MAX_HEIGHT / original_height)
                if ratio < 1:  # 只在图片超过限制时才缩放
                    new_width = int(original_width * ratio)
                    new_height = int(original_height * ratio)
                else:
                    new_width = original_width
                    new_height = original_height
            else:
                # 固定尺寸
                new_width = MAX_WIDTH
                new_height = MAX_HEIGHT
            
            # 调整尺寸
            if (new_width, new_height) != (original_width, original_height):
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 保存（保持原扩展名）
            output_path = output_dir / input_path.name
            
            # 根据格式设置保存参数
            save_kwargs = {}
            if input_path.suffix.lower() in ['.jpg', '.jpeg']:
                save_kwargs = {'quality': QUALITY, 'optimize': True}
            elif input_path.suffix.lower() == '.png':
                save_kwargs = {'optimize': True}
            
            # 转换RGBA到RGB（用于JPEG）
            if img.mode == 'RGBA' and input_path.suffix.lower() in ['.jpg', '.jpeg']:
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[3])
                rgb_img.save(output_path, **save_kwargs)
            else:
                img.save(output_path, **save_kwargs)
            
            # 计算压缩率
            original_size = input_path.stat().st_size
            new_size = output_path.stat().st_size
            compression_ratio = (1 - new_size / original_size) * 100
            
            print(f"✅ {input_path.name}")
            print(f"   尺寸: {original_width}x{original_height} → {new_width}x{new_height}")
            print(f"   大小: {original_size/1024:.1f}KB → {new_size/1024:.1f}KB (压缩{compression_ratio:.1f}%)")
            
            return True
            
    except Exception as e:
        print(f"❌ {input_path.name}: {e}")
        return False


def process_folder(folder_path: Path) -> None:
    """处理文件夹中所有图片"""
    # 支持的图片格式
    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff'}
    
    # 查找所有图片文件
    image_files = [
        f for f in folder_path.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ]
    
    if not image_files:
        print("未找到图片文件！")
        return
    
    # 创建输出目录
    output_dir = folder_path / "output"
    output_dir.mkdir(exist_ok=True)
    
    print(f"找到 {len(image_files)} 张图片")
    print(f"处理参数: 最大尺寸={MAX_WIDTH}x{MAX_HEIGHT}, 质量={QUALITY}, 保持比例={KEEP_ASPECT_RATIO}\n")
    
    # 处理每张图片
    success_count = 0
    for img_file in image_files:
        if process_image(img_file, output_dir):
            success_count += 1
        print()
    
    print(f"\n✅ 完成！成功处理 {success_count}/{len(image_files)} 张图片")
    print(f"📁 输出目录: {output_dir}")


def main():
    if len(sys.argv) < 2:
        print("请将图片文件夹拖到批处理文件上")
        print("\n或在命令行中使用:")
        print("  python image_resize.py <图片文件夹路径>")
        print("\n配置参数（在脚本顶部修改）:")
        print(f"  MAX_WIDTH = {MAX_WIDTH}")
        print(f"  MAX_HEIGHT = {MAX_HEIGHT}")
        print(f"  QUALITY = {QUALITY}")
        print(f"  KEEP_ASPECT_RATIO = {KEEP_ASPECT_RATIO}")
        input("\n按回车键退出...")
        return
    
    folder_path = Path(sys.argv[1])
    
    if not folder_path.exists():
        print(f"❌ 路径不存在: {folder_path}")
        input("\n按回车键退出...")
        return
    
    if not folder_path.is_dir():
        print(f"❌ 不是文件夹: {folder_path}")
        input("\n按回车键退出...")
        return
    
    process_folder(folder_path)
    input("\n按回车键退出...")


if __name__ == "__main__":
    main()

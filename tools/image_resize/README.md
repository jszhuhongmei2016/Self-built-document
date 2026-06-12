# 批量图片压缩与缩放

批量调整图片尺寸并压缩，保持原始扩展名。

## 功能特性

- ✅ 批量调整图片尺寸
- ✅ 自动压缩图片大小
- ✅ 保持原始图片格式（jpg/png/gif/bmp/webp/tiff）
- ✅ 可选保持宽高比
- ✅ 输出到output文件夹，不覆盖原图

## 使用方法

**方式一：拖拽（推荐）**
- 把包含图片的文件夹拖到 `运行.bat` 上

**方式二：命令行**
```bash
python image_resize.py "图片文件夹路径"
```

## 配置参数

在 `image_resize.py` 文件顶部修改：

```python
MAX_WIDTH = 1920          # 最大宽度（像素）
MAX_HEIGHT = 1080         # 最大高度（像素）
QUALITY = 85              # JPEG压缩质量 (1-100，越高质量越好)
KEEP_ASPECT_RATIO = True  # 保持宽高比
```

## 支持格式

- JPEG (.jpg, .jpeg)
- PNG (.png)
- GIF (.gif)
- BMP (.bmp)
- WebP (.webp)
- TIFF (.tiff)

## 示例

**保持宽高比（默认）：**
- 1920x1080 以内的图片不变
- 超过的图片等比缩放到限制内

**固定尺寸：**
- 设置 `KEEP_ASPECT_RATIO = False`
- 所有图片都调整为 MAX_WIDTH x MAX_HEIGHT

## 依赖

- Pillow (Python图像处理库)

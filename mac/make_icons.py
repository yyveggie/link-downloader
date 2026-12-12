"""Mac 版图标：从现有的「星芒落点」图标生成

  1. AppIcon.icns：程序坞 / 访达里的图标。macOS 的图标有固定的版式（1024 画布里主体约 824），
     原图几乎铺满画布，直接用会比别的 App 大一圈，所以先缩到版式里再导出各个尺寸，用系统的 iconutil 打包。
  2. app/tray_mac.png、app/tray_mac@2x.png：菜单栏图标。用安卓主题单色层的剪影，做成黑色「模板图」
     （macOS 按菜单栏的深浅色自动着色）。

用法（项目根目录）：.venv/bin/python mac/make_icons.py [输出目录，默认 build/mac]
"""
import os
import shutil
import subprocess
import sys

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_ICON = os.path.join(ROOT, '图标设计', '星芒落点', '图标_1024.png')
SRC_MONO = os.path.join(ROOT, 'android', 'app', 'src', 'main', 'res', 'mipmap-xxxhdpi', 'ic_launcher_monochrome.png')
BODY = 824              # macOS 图标版式：1024 画布里主体的边长


def _alpha_bbox(img, threshold=8):
    w, h = img.width(), img.height()
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            if img.pixelColor(x, y).alpha() > threshold:
                xs.append(x)
                ys.append(y)
    return QRect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


def make_icns(out_dir):
    src = QImage(SRC_ICON).convertToFormat(QImage.Format_ARGB32)
    box = _alpha_bbox(src.scaled(256, 256, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
    extent = max(box.width(), box.height()) * src.width() / 256        # 原图里圆角方块的边长
    scale = BODY / extent
    size = round(src.width() * scale)
    body = src.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    canvas = QImage(1024, 1024, QImage.Format_ARGB32)
    canvas.fill(Qt.transparent)
    p = QPainter(canvas)
    p.drawImage((1024 - size) // 2, (1024 - size) // 2, body)
    p.end()
    iconset = os.path.join(out_dir, 'AppIcon.iconset')
    shutil.rmtree(iconset, ignore_errors=True)
    os.makedirs(iconset)
    for pt in (16, 32, 128, 256, 512):
        for mult in (1, 2):
            px = pt * mult
            name = f'icon_{pt}x{pt}{"@2x" if mult == 2 else ""}.png'
            canvas.scaled(px, px, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(os.path.join(iconset, name))
    icns = os.path.join(out_dir, 'AppIcon.icns')
    subprocess.run(['iconutil', '-c', 'icns', iconset, '-o', icns], check=True)
    shutil.rmtree(iconset, ignore_errors=True)
    return icns


def make_tray():
    src = QImage(SRC_MONO).convertToFormat(QImage.Format_ARGB32)
    box = _alpha_bbox(src)
    glyph = src.copy(box)
    outs = []
    for name, px in (('tray_mac.png', 18), ('tray_mac@2x.png', 36)):
        g = glyph.scaled(px, px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        img = QImage(px, px, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.drawImage((px - g.width()) // 2, (px - g.height()) // 2, g)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)       # 保留形状，颜色换成黑色（模板图）
        p.fillRect(img.rect(), QColor(0, 0, 0))
        p.end()
        path = os.path.join(ROOT, 'app', name)
        img.save(path)
        outs.append(path)
    return outs


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'mac')
    os.makedirs(out, exist_ok=True)
    app = QGuiApplication(['make_icons', '-platform', 'offscreen'])
    print(make_icns(out))
    for t in make_tray():
        print(t)

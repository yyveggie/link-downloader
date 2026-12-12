# Mac 版 PyInstaller 打包配置（和 Windows 的 build.spec 对应），由 mac/build_mac.sh 调用：
#   .venv/bin/python -m PyInstaller mac/build_mac.spec --noconfirm
# 生成 dist/链接解析下载器.app
import json
import os
import re
import subprocess
from importlib import metadata as _md

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = os.path.dirname(SPECPATH)            # noqa: F821 - PyInstaller 提供 SPECPATH（这个文件所在的文件夹）
APP_NAME = '链接解析下载器'
BUNDLE_ID = 'io.github.yyveggie.linkdownloader'
with open(os.path.join(ROOT, 'app', '__init__.py'), encoding='utf-8') as _f:
    VERSION = re.search(r"APP_VERSION = '([^']+)'", _f.read()).group(1)


def p(*parts):
    return os.path.join(ROOT, *parts)


hiddenimports = collect_submodules('yt_dlp_ejs') + ['curl_cffi']
# app/fonts：界面英文字体 VDSans / VDSerif（OFL 授权）；tray_mac*.png：菜单栏图标（模板图）
datas = [(p('app', 'icon.ico'), 'app'), (p('app', 'tray_mac.png'), 'app'), (p('app', 'tray_mac@2x.png'), 'app'),
         (p('app', 'fonts'), 'app/fonts')] + collect_data_files('yt_dlp_ejs')

# 记下自带的 yt-dlp 版本和依赖库版本（在线更新内核时用，见 app/core_update.py；和 build.spec 一样）
import yt_dlp.version as _ytv  # noqa: E402
_build = p('build', 'mac')
os.makedirs(_build, exist_ok=True)
with open(os.path.join(_build, 'ytdlp_version.txt'), 'w', encoding='utf-8') as _f:
    _f.write(_ytv.__version__)
datas.append((os.path.join(_build, 'ytdlp_version.txt'), '.'))
_deps = {}
for _name in ('curl-cffi', 'websockets', 'requests', 'urllib3', 'certifi', 'brotli', 'mutagen', 'pycryptodomex'):
    try:
        _deps[_name] = _md.version(_name)
    except _md.PackageNotFoundError:
        pass
with open(os.path.join(_build, 'bundled_deps.json'), 'w', encoding='utf-8') as _f:
    json.dump(_deps, _f)
datas.append((os.path.join(_build, 'bundled_deps.json'), '.'))

excludes = ['tkinter', 'unittest', 'pydoc', 'PySide6.QtNetwork', 'PySide6.QtQml', 'PySide6.QtQuick',
            'PySide6.QtSql', 'PySide6.QtTest', 'PySide6.QtXml', 'PySide6.QtOpenGL', 'PySide6.QtPdf',
            'PySide6.QtDBus', 'PySide6.QtConcurrent', 'PySide6.QtPrintSupport']

# 网盘解析下载引擎（Go 编写，mac/build_engine.sh 编译）：放在 Contents/Frameworks，由 app/pan.py 启动
binaries = [(p('pan', 'bin', 'pan-engine'), '.')]

# ffmpeg / ffprobe：放在 Contents/Frameworks/ffmpeg（app/config.py 的 ffmpeg_dir 先找这里）。
# 来源由 mac/build_mac.sh 决定（FFMPEG_SOURCE 指向放着 ffmpeg 和 ffprobe 的文件夹）；
# Homebrew 的 ffmpeg 依赖一串 dylib，PyInstaller 会把它们一起收进 App 并改成相对路径，别的 Mac 上没装 Homebrew 也能用
FFMPEG_SOURCE = os.environ.get('FFMPEG_SOURCE', '')
if FFMPEG_SOURCE:
    for _tool in ('ffmpeg', 'ffprobe'):
        binaries.append((os.path.realpath(os.path.join(FFMPEG_SOURCE, _tool)), 'ffmpeg'))


def _minos(path):
    """可执行文件 / 动态库要求的最低 macOS 版本（LC_BUILD_VERSION 里的 minos）。"""
    try:
        out = subprocess.run(['otool', '-l', path], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return (0,)
    m = re.search(r'LC_BUILD_VERSION.*?minos (\d+(?:\.\d+)*)', out, re.S) or \
        re.search(r'LC_VERSION_MIN_MACOSX.*?version (\d+(?:\.\d+)*)', out, re.S)
    return tuple(int(x) for x in m.group(1).split('.')) if m else (0,)


a = Analysis([p('main.py')], pathex=[ROOT], hiddenimports=hiddenimports, datas=datas, binaries=binaries,
             excludes=excludes)

# Info.plist 里的最低系统版本：取打进去的程序里要求最高的那个（Homebrew 的 Python / ffmpeg 常常要求较新的系统），
# 这样在太老的系统上打开时会提示「需要更新的 macOS」，而不是闪退
_vers = {src: _minos(src) for _dest, src, kind in a.binaries if kind in ('BINARY', 'EXTENSION')
         and (src.endswith(('.dylib', '.so')) or os.path.basename(src) in ('ffmpeg', 'ffprobe', 'pan-engine', 'Python'))}
_need = max([(14, 0)] + list(_vers.values()))
MIN_MACOS = '.'.join(str(x) for x in _need[:2])
_why = sorted(os.path.basename(s) for s, v in _vers.items() if v == _need)
print(f'*** 最低 macOS 版本：{MIN_MACOS}（由 {", ".join(_why[:6])}{" 等" if len(_why) > 6 else ""} 决定）')

pyz = PYZ(a.pure)
# 可执行文件用英文名（和 Windows 版一样）；App 名字、程序坞、菜单栏里显示的是「链接解析下载器」
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='LinkDownloader', console=False, upx=False,
          argv_emulation=False, target_arch=None, codesign_identity=None, entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, name='LinkDownloader', upx=False)
app = BUNDLE(
    coll,
    name=f'{APP_NAME}.app',
    icon=p('build', 'mac', 'AppIcon.icns'),
    bundle_identifier=BUNDLE_ID,
    version=VERSION,
    info_plist={
        'CFBundleName': APP_NAME,
        'CFBundleDisplayName': APP_NAME,
        'CFBundleShortVersionString': VERSION,
        'CFBundleVersion': VERSION,
        'CFBundleDevelopmentRegion': 'zh_CN',
        'LSApplicationCategoryType': 'public.app-category.utilities',
        'LSMinimumSystemVersion': MIN_MACOS,
        'NSHighResolutionCapable': True,
        'NSRequiresAquaSystemAppearance': False,          # 跟随系统的深色模式
        'NSSupportsAutomaticGraphicsSwitching': True,
        'NSHumanReadableCopyright': 'GPL-3.0 · github.com/MoyerZhang-Claude/link-downloader',
    },
)

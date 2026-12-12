#!/bin/bash
# 打包 Mac 版（和 Windows 的 打包.bat 对应）：
#   dist/链接解析下载器.app                         双击运行，或拖进「应用程序」
#   dist/LinkDownloader-<版本>-macos-<芯片>.dmg      发给别人用的安装镜像（打开后把 App 拖进「应用程序」）
#
# 需要：Python 3.13（brew install python@3.13）、Go（brew install go）、Xcode 命令行工具（xcode-select --install）
# ffmpeg 打进 App 的来源，按顺序：
#   1. 环境变量 FFMPEG_DIR 指向的文件夹（里面有 ffmpeg 和 ffprobe，比如自己下载的静态编译版）
#   2. 项目根目录的 ffmpeg/ 文件夹（同上）
#   3. Homebrew 装的 ffmpeg（brew install ffmpeg）：连同它依赖的 dylib 一起收进 App
#   都没有时照样打包，App 运行时再用电脑上装的 ffmpeg（没有就提示安装）。FFMPEG_DIR=none 表示不打包 ffmpeg。
# 只打包本机芯片的版本（M 系列芯片的 Mac 上打出 arm64，Intel Mac 上打出 x86_64）。
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
APP_NAME="链接解析下载器"
VER=$(sed -n "s/^APP_VERSION = '\(.*\)'/\1/p" app/__init__.py)
ARCH=$(uname -m)
APP="dist/${APP_NAME}.app"
DMG="dist/LinkDownloader-${VER}-macos-${ARCH}.dmg"

step() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[31m%s\033[0m\n' "$*"; exit 1; }

# ---------------------------------------------------------------- 0. 环境
command -v go >/dev/null 2>&1 || fail "没有找到 Go：brew install go"
command -v codesign >/dev/null 2>&1 || fail "没有找到 codesign：xcode-select --install"
if [ ! -x .venv/bin/python ]; then
    step "创建 Python 虚拟环境（.venv）"
    PYBIN=$(command -v python3.13 || true)
    [ -n "$PYBIN" ] || fail "没有找到 Python 3.13：brew install python@3.13"
    "$PYBIN" -m venv .venv
    .venv/bin/python -m pip install -U pip
    .venv/bin/python -m pip install -r requirements.txt
fi
PY="$ROOT/.venv/bin/python"

# 软件开着时打包，会把正在用的文件删到一半
if pgrep -f "$ROOT/dist/${APP_NAME}.app/Contents/MacOS/LinkDownloader" >/dev/null 2>&1; then
    fail "dist 里的 ${APP_NAME} 还在运行：请先退出（⌘Q），再重新打包。"
fi

# ---------------------------------------------------------------- 1. 网盘引擎
step "编译网盘引擎"
mac/build_engine.sh

# ---------------------------------------------------------------- 2. ffmpeg
step "准备 ffmpeg"
FF_SRC=""
if [ "${FFMPEG_DIR:-}" = "none" ]; then
    echo "FFMPEG_DIR=none：不把 ffmpeg 打进 App"
elif [ -n "${FFMPEG_DIR:-}" ]; then
    [ -x "$FFMPEG_DIR/ffmpeg" ] && [ -x "$FFMPEG_DIR/ffprobe" ] || fail "FFMPEG_DIR=$FFMPEG_DIR 里没有 ffmpeg 和 ffprobe"
    FF_SRC="$FFMPEG_DIR"
elif [ -x ffmpeg/ffmpeg ] && [ -x ffmpeg/ffprobe ]; then
    FF_SRC="$ROOT/ffmpeg"
elif [ -x /opt/homebrew/bin/ffmpeg ] && [ -x /opt/homebrew/bin/ffprobe ]; then
    FF_SRC="/opt/homebrew/bin"
elif [ -x /usr/local/bin/ffmpeg ] && [ -x /usr/local/bin/ffprobe ]; then
    FF_SRC="/usr/local/bin"
else
    echo "没有找到 ffmpeg：这次不打进 App（运行时用电脑上装的；想打进去请先 brew install ffmpeg）"
fi
[ -n "$FF_SRC" ] && echo "使用：${FF_SRC}（$("$FF_SRC/ffmpeg" -hide_banner -version | head -1)）"
export FFMPEG_SOURCE="$FF_SRC"

# ---------------------------------------------------------------- 3. 图标
step "生成图标"
"$PY" mac/make_icons.py build/mac

# ---------------------------------------------------------------- 4. PyInstaller
step "打包 App（约需 1-3 分钟）"
rm -rf "$APP" dist/LinkDownloader
"$PY" -m PyInstaller mac/build_mac.spec --noconfirm --clean --distpath dist --workpath build/pyinstaller
rm -rf dist/LinkDownloader            # BUNDLE 之前的中间文件夹
[ -d "$APP" ] || fail "打包失败：没有生成 $APP"

# ---------------------------------------------------------------- 5. 检查 + 签名
step "检查 App 里的程序没有引用打包机器上的 Homebrew"
bad=$(find "$APP/Contents" -type f \( -perm -u+x -o -name '*.dylib' -o -name '*.so' \) -print0 |
      xargs -0 -n 50 otool -L 2>/dev/null | grep -E '^\s+/(opt/homebrew|usr/local)/' | sort -u || true)
if [ -n "$bad" ]; then
    echo "$bad"
    fail "上面这些库还指向打包机器上的 Homebrew，别的 Mac 上会打不开"
fi
echo "没有问题"

step "签名（ad-hoc，本机签名）"
# 没有开发者证书：用 ad-hoc 签名（Apple 芯片上的程序必须有签名才能运行）。
# 别的 Mac 从网上下载后第一次打开要右键 →「打开」（见 mac/README.md）
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP" && echo "签名校验通过"

# ---------------------------------------------------------------- 6. dmg
step "生成 dmg"
STAGE="build/mac/dmg"
rm -rf "$STAGE" "$DMG"
mkdir -p "$STAGE"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/应用程序"
hdiutil create -volname "$APP_NAME" -srcfolder "$STAGE" -ov -format UDZO -fs HFS+ "$DMG" >/dev/null
rm -rf "$STAGE"

echo
echo "完成："
echo "  ${APP}（$(du -sh "$APP" | cut -f1)）"
echo "  ${DMG}（$(du -sh "$DMG" | cut -f1)）"

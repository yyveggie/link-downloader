#!/bin/bash
# 编译网盘解析下载引擎（Go 编写，源码在 pan 文件夹）：生成 pan/bin/pan-engine（Mac 版，和 build_engine.bat 对应）
# 需要 Go 1.27 以上：brew install go
# 国内网络连不上 proxy.golang.org 时，先设置模块代理再运行，例如：GOPROXY=https://goproxy.io,direct mac/build_engine.sh
# （下载的模块都会和 pan/go.sum 里记录的校验值核对，换代理不影响安全）
set -euo pipefail
cd "$(dirname "$0")/../pan"

if ! command -v go >/dev/null 2>&1; then
    echo "没有找到 Go，请先安装：brew install go"
    exit 1
fi

# 编出来的引擎在较老的 macOS 上也能运行（不然默认按本机的系统版本编译）
export MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-13.0}"
export CGO_CFLAGS="${CGO_CFLAGS:-} -mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET"
export CGO_LDFLAGS="${CGO_LDFLAGS:-} -mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET"

mkdir -p bin
go build -tags nowebtorrent,purego_utp -trimpath -ldflags "-s -w" -o bin/pan-engine ./cmd/pan-engine
echo "网盘引擎已编译：pan/bin/pan-engine（$(uname -m)，最低 macOS ${MACOSX_DEPLOYMENT_TARGET}）"

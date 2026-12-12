# Mac 版（非官方移植）

原项目 [MoyerZhang-Claude/link-downloader](https://github.com/MoyerZhang-Claude/link-downloader) 只维护 Windows 和安卓，这个 fork（[yyveggie/link-downloader](https://github.com/yyveggie/link-downloader)）加了 macOS 版：同一套代码，在 Mac 上换成对应的系统功能。
Mac 版的问题请到这个 fork 提，不要打扰原作者。
Windows 和安卓的行为没有变。

## 需要

- **macOS 26 以上**：项目锁定的 PySide6-Essentials 6.12.0 的 Python 模块是按 macOS 26 编译的（虽然 wheel 标的是 14），
  源码运行和打包版都受这个限制。打包版的最低版本由打进去的程序里要求最高的那个决定（Homebrew 的 OpenSSL 现在也是 26），
  打包时会打印出来并写进 App 的 `LSMinimumSystemVersion`
- [Homebrew](https://brew.sh)：`brew install python@3.13 go ffmpeg`
- 网盘引擎用 Go 编译；如果 `proxy.golang.org` 连不上，先 `export GOPROXY=https://goproxy.io,direct`（依赖仍按 `go.sum` 校验）

## 源码运行

```bash
mac/run_mac.sh
```

第一次运行会建好 `.venv`、装依赖、编译网盘引擎（`pan/bin/pan-engine`），以后直接启动。

## 打包成 App 和 dmg

```bash
mac/build_mac.sh
```

生成：

- `dist/链接解析下载器.app`
- `dist/LinkDownloader-<版本>-macos-<arm64|x86_64>.dmg`（拖进「应用程序」即可）

ffmpeg 的来源，按顺序找：

1. 环境变量 `FFMPEG_DIR` 指向的文件夹（里面要有 `ffmpeg` 和 `ffprobe`）；`FFMPEG_DIR=none` 表示不打包
2. 项目里的 `ffmpeg/` 文件夹
3. Homebrew 装的 ffmpeg（`/opt/homebrew/bin` 或 `/usr/local/bin`），连同它依赖的 dylib 一起打进 App（约 80 MB）

不打包 ffmpeg 时，App 运行时会用电脑上装的 ffmpeg，没有就提示 `brew install ffmpeg`。

打包脚本最后会检查 App 里没有任何文件还引用 `/opt/homebrew`、`/usr/local`（保证拷到别的 Mac 上也能用），再做 ad-hoc 签名。
打出来的是当前 CPU 架构（Apple 芯片就是 arm64），不是通用二进制。

## 第一次打开

App 只有 ad-hoc 签名、没有公证，从网上下载的 dmg 第一次打开会被拦：
在「应用程序」里**右键 App → 打开**，或者在 系统设置 → 隐私与安全性 里点「仍要打开」。
也可以在终端执行 `xattr -dr com.apple.quarantine /Applications/链接解析下载器.app`。

## 和 Windows 版的区别

| 功能 | Windows | Mac |
| --- | --- | --- |
| 数据目录 | `%APPDATA%\VideoDownloader` | `~/Library/Application Support/VideoDownloader` |
| 登录信息加密 | DPAPI | 钥匙串里的一把主密钥（「链接解析下载器」）+ AES-256-GCM |
| 网盘引擎的密钥 | DPAPI | 从同一把主密钥派生，通过环境变量交给引擎 |
| 窗口 | 自绘标题栏 | 系统红绿灯 + 一体化标题栏，可拖动、双击缩放、全屏 |
| 关闭窗口 | 可最小化到托盘 | 可留在菜单栏；点 Dock 图标重新打开；⌘Q 真正退出 |
| 全局快捷键 | `Ctrl+Alt+D` | 一样的写法，`Cmd` 表示 ⌘、`Alt`/`Option` 表示 ⌥，界面上显示成 ⌃⌥D；用 Carbon 注册，不需要辅助功能权限 |
| 删除到 | 回收站 | 废纸篓 |
| 完成提示音 | 系统提示音 | Glass |
| 弹幕字体 | 微软雅黑 | 苹方 |
| 内置浏览器登录 | Edge / Chrome | Chrome / Edge / Brave / Chromium（需要装其中一个；Safari 不支持远程调试） |
| 读取浏览器 Cookie | Firefox、Edge、Chrome… | 多了 Safari（排在最前）；读 Safari 需要在 系统设置 → 隐私与安全性 → 完全磁盘访问权限 里允许本 App |
| 在线更新解析内核 | 支持 | 支持（Deno 也会下载 macOS 版） |
| 软件自动升级 | 下载安装包直接升级 | 检查这个 fork 的 Releases 里名为 `LinkDownloader-<版本>-macos-<架构>.dmg` 的文件，有新版时提示并打开下载页 |

## 文件

| 文件 | 作用 |
| --- | --- |
| `run_mac.sh` | 源码运行 |
| `build_engine.sh` | 编译网盘引擎（最低 macOS 13） |
| `build_mac.sh` | 打包 App + dmg |
| `build_mac.spec` | PyInstaller 配置 |
| `make_icons.py` | 生成 `AppIcon.icns` 和菜单栏图标 `app/tray_mac*.png` |

平台相关的代码集中在 `app/osutil.py`（打开文件、在访达中显示、废纸篓、提示音、PATH 修正等）。

## 许可证

和原项目一样是 GPL-3.0。发布自己打包的 Mac 版时，要同时公开对应的完整源代码，并保留原作者署名。
打进去的 Homebrew ffmpeg 是 GPL 版本，同样遵循 GPL。

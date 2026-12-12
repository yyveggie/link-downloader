# Link Downloader for Mac · 链接解析下载器 Mac 版

**English** · [中文](#中文)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/mac-dark.png">
  <img alt="Link Downloader on macOS" src="screenshots/mac-light.png">
</picture>

An unofficial macOS port of [Link Downloader](https://github.com/MoyerZhang-Claude/link-downloader) by MoyerZhang-Claude.
The original project only supports Windows and Android; this fork adds a Mac version. The rest of the code is the same.

Paste a share link (or a whole block of share text) to download:

- **Videos** from Douyin, Kuaishou, Bilibili, YouTube, X, TikTok and over a thousand other sites, in the quality you pick
- **Image posts** from Douyin, X, Instagram and Xiaohongshu
- **Cloud-drive shares** from Baidu Netdisk, Quark, 123pan and Mega
- **Telegram** channels and groups
- **Magnet links and torrents**

The interface is in Chinese.

## Download

Get `LinkDownloader-x.x.x-macos-arm64.dmg` from [Releases](https://github.com/yyveggie/link-downloader/releases/latest), open it and drag the app into Applications.

- Needs macOS 26 or later on an Apple Silicon Mac.
- The app isn't notarized by Apple, so the first time, right-click it in Applications and choose **Open**.
- Downloads open in QuickTime. YouTube has no H.264 above 1080p, so 4K comes as AV1 on M3 and newer Macs, or is converted to H.265 after downloading.

For Windows or Android, use the [original project](https://github.com/MoyerZhang-Claude/link-downloader/releases/latest).

## Build from source

```bash
brew install python@3.13 go ffmpeg
mac/run_mac.sh      # run from source
mac/build_mac.sh    # build dist/链接解析下载器.app and the .dmg
```

The build copies Homebrew's ffmpeg into the app. Set `FFMPEG_DIR` to use a different one, or `FFMPEG_DIR=none` to leave it out.
If `proxy.golang.org` is blocked on your network, run `export GOPROXY=https://goproxy.io,direct` first.

Settings and history are kept in `~/Library/Application Support/VideoDownloader`. Saved logins are encrypted with a key stored in the macOS Keychain.

## Terms of use

For research, learning and personal backup only. Download only content you own or are allowed to use, and follow each site's rules and the law.
The software comes as is, without warranty. Rights holders can open an issue here, or contact the original author as listed in the original project.

## Credits and license

Original project © 2026 MoyerZhang-Claude, licensed under [GPL-3.0](LICENSE). This fork is GPL-3.0 as well.
Video parsing uses [yt-dlp](https://github.com/yt-dlp/yt-dlp). The icon is an original design, not an Anthropic logo, and neither project is affiliated with Anthropic.
Third-party components keep their own licenses: yt-dlp (Unlicense), PySide6 / Qt (LGPL-3.0), anacrolix/torrent (MPL-2.0), FFmpeg (LGPL / GPL).

Please report Mac problems here, not to the original author.

---

## 中文

[MoyerZhang-Claude/link-downloader](https://github.com/MoyerZhang-Claude/link-downloader) 的非官方 Mac 版。
原项目只做 Windows 和安卓，这个 fork 加上了 Mac 版，其余代码和原项目一样。

粘贴分享链接（或整段分享文本）就能下载：

- **视频**：抖音、快手、B站、YouTube、X、TikTok 等上千个网站，自选清晰度
- **图文**：抖音、X、Instagram、小红书的图文帖
- **网盘**：百度网盘、夸克网盘、123云盘、Mega 的分享
- **Telegram** 频道和群组
- **磁力链接 / 种子**

### 下载

到 [Releases](https://github.com/yyveggie/link-downloader/releases/latest) 下载 `LinkDownloader-x.x.x-macos-arm64.dmg`，打开后把 App 拖进「应用程序」。

- 需要 macOS 26 以上、Apple 芯片的 Mac
- App 没有经过苹果公证，第一次打开时在「应用程序」里右键 App，选「打开」
- 下载的视频都能用 QuickTime 打开。YouTube 1080p 以上没有 H.264：M3 及更新的 Mac 下载 AV1，其他 Mac 下载后自动转成 H.265

Windows、安卓版请到[原项目](https://github.com/MoyerZhang-Claude/link-downloader/releases/latest)下载。

### 从源码运行 / 打包

```bash
brew install python@3.13 go ffmpeg
mac/run_mac.sh      # 源码运行
mac/build_mac.sh    # 打包成 dist/链接解析下载器.app 和 .dmg
```

打包时会把 Homebrew 的 ffmpeg 放进 App；用 `FFMPEG_DIR` 指定别的 ffmpeg，`FFMPEG_DIR=none` 表示不放。
连不上 `proxy.golang.org` 时，先执行 `export GOPROXY=https://goproxy.io,direct`。

设置和历史记录保存在 `~/Library/Application Support/VideoDownloader`，登录信息用钥匙串里的密钥加密。

### 使用条款

仅用于技术研究、学习和个人备份。只下载你本人有权使用或已获授权的内容，并遵守各网站的规则和法律。
软件按“现状”提供，不附带任何担保。权利人可以在本仓库提 issue，或按原项目里的方式联系原作者。

### 致谢与许可证

原项目 © 2026 MoyerZhang-Claude，以 [GPL-3.0](LICENSE) 开源，本 fork 同样是 GPL-3.0。
视频解析来自 [yt-dlp](https://github.com/yt-dlp/yt-dlp)。图标是原创设计，不是 Anthropic 的标志，两个项目都和 Anthropic 没有关系。
第三方组件各自遵循自己的许可证：yt-dlp（Unlicense）、PySide6 / Qt（LGPL-3.0）、anacrolix/torrent（MPL-2.0）、FFmpeg（LGPL / GPL）。

Mac 版的问题请在本仓库提，不要打扰原作者。

---

## Screenshots from the original project · 原项目截图

Windows · 电脑版

![Windows 版界面](screenshots/windows.png)

Android · 安卓版

![安卓版界面](screenshots/android.png)

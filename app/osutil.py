"""各平台的差异集中在这里：Windows 电脑版、macOS 电脑版（安卓版也会导入，只用到下面这几个判断）。

以前的代码里「os.name != 'nt'」就等于「安卓」；有了 Mac 版以后，电脑版功能（内置浏览器、全局快捷键……）
改用 DESKTOP 判断，安卓版两个都不是，行为不变。
"""
import os
import shutil
import subprocess
import sys

IS_WIN = sys.platform == 'win32'
IS_MAC = sys.platform == 'darwin'
DESKTOP = IS_WIN or IS_MAC          # 电脑版（安卓版是 False）
EXE = '.exe' if IS_WIN else ''

# 界面文字里的叫法
FILE_MANAGER = '访达' if IS_MAC else '资源管理器'
TRASH = '废纸篓' if IS_MAC else '回收站'
TRAY = '菜单栏' if IS_MAC else '托盘'
OS_NAME = 'macOS' if IS_MAC else 'Windows'
OS_USER = '当前 Mac 用户' if IS_MAC else '当前 Windows 用户'      # 登录信息只有这个用户能解开
# 设置里「关闭窗口时……」那一项
CLOSE_TO_TRAY_TITLE = '关闭窗口后在后台继续运行' if IS_MAC else '关闭窗口时缩小到托盘'
CLOSE_TO_TRAY_DESC = ('下载在后台继续；点程序坞里的图标重新打开窗口，按 ⌘Q 或在菜单栏图标里选「退出」才会真正退出' if IS_MAC else
                      '下载在后台继续；右键托盘图标选「退出」才会真正退出')

# 从「访达」/ 程序坞启动的 App 只有最基本的 PATH（/usr/bin:/bin:/usr/sbin:/sbin），
# 用 Homebrew 装的 ffmpeg、node、deno 都找不到：补上 Homebrew 的两个常见位置
MAC_EXTRA_PATHS = ('/opt/homebrew/bin', '/usr/local/bin')


def exe(name):
    """程序文件名：Windows 加 .exe，其他平台原样。"""
    return name + EXE


def user_base():
    """放「VideoDownloader」数据文件夹的上一级目录。
    Windows：%APPDATA%；macOS：~/Library/Application Support；安卓：App 私有目录（HOME）。
    任何平台都可以用环境变量 APPDATA 指到别处（便携使用、测试）。"""
    env = os.environ.get('APPDATA')
    if env:
        return env
    if IS_MAC:
        return os.path.join(os.path.expanduser('~'), 'Library', 'Application Support')
    return os.path.expanduser('~')


def fix_mac_path():
    """macOS：把 Homebrew 的目录补进本进程的 PATH（启动时调用一次）。"""
    if not IS_MAC:
        return
    parts = os.environ.get('PATH', '').split(os.pathsep) if os.environ.get('PATH') else []
    for p in MAC_EXTRA_PATHS:
        if os.path.isdir(p) and p not in parts:
            parts.append(p)
    os.environ['PATH'] = os.pathsep.join(parts or ['/usr/bin', '/bin', '/usr/sbin', '/sbin'])


def find_tool_dir(*names):
    """系统里装的命令行工具（比如 Homebrew 的 ffmpeg + ffprobe）：几个都在同一个文件夹里才算，返回那个文件夹。"""
    first = shutil.which(names[0])
    if not first:
        for d in MAC_EXTRA_PATHS if IS_MAC else ():
            if os.path.isfile(os.path.join(d, names[0])):
                first = os.path.join(d, names[0])
                break
    if not first:
        return None
    # 先看找到它的那个文件夹（Homebrew 的 /opt/homebrew/bin，升级后也不变），再看符号链接指向的真身所在的文件夹
    for d in (os.path.dirname(first), os.path.dirname(os.path.realpath(first))):
        if all(os.path.isfile(os.path.join(d, exe(n))) for n in names):
            return d
    return None


def _spawn(args):
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True)


def open_path(path):
    """用系统默认的程序打开文件 / 文件夹 / 网址（和双击一样）。文件不存在时抛 OSError（和 os.startfile 一样）。"""
    if IS_WIN:
        os.startfile(path)
        return
    if '://' not in path and not os.path.exists(path):
        raise FileNotFoundError(path)
    _spawn(['open' if IS_MAC else 'xdg-open', path])


def reveal(path):
    """在资源管理器 / 访达里显示并选中这个文件；文件不在了就打开它所在的文件夹。"""
    if path and os.path.exists(path):
        if IS_WIN:
            subprocess.Popen(['explorer', '/select,', os.path.normpath(path)])
        elif IS_MAC:
            _spawn(['open', '-R', path])
        else:
            open_path(os.path.dirname(path) if os.path.isfile(path) else path)
    elif path and os.path.isdir(os.path.dirname(path)):
        open_path(os.path.dirname(path))


def play_done_sound():
    """全部下载完成的提示音。返回是否放出来了（False 时由界面退回 QApplication.beep）。"""
    try:
        if IS_WIN:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
            return True
        if IS_MAC:
            sound = '/System/Library/Sounds/Glass.aiff'
            if os.path.isfile(sound):
                _spawn(['afplay', sound])
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def move_to_trash(path):
    """移到回收站 / 废纸篓（可以恢复）；失败返回 False。"""
    if IS_WIN:
        import ctypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [('hwnd', ctypes.c_void_p), ('wFunc', ctypes.c_uint), ('pFrom', ctypes.c_wchar_p),
                        ('pTo', ctypes.c_wchar_p), ('fFlags', ctypes.c_uint16), ('fAnyOperationsAborted', ctypes.c_int),
                        ('hNameMappings', ctypes.c_void_p), ('lpszProgressTitle', ctypes.c_wchar_p)]
        # FO_DELETE=3；FOF_ALLOWUNDO|FOF_NOCONFIRMATION|FOF_SILENT|FOF_NOERRORUI
        op = SHFILEOPSTRUCTW(None, 3, os.path.abspath(path) + '\0', None, 0x40 | 0x10 | 0x4 | 0x400, 0, None, None)
        return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0 and not os.path.exists(path)
    if IS_MAC:
        try:
            from PySide6.QtCore import QFile      # Qt 用 NSFileManager 的 trashItemAtURL，和在访达里删除一样
            return bool(QFile.moveToTrash(os.path.abspath(path))) and not os.path.exists(path)
        except Exception:  # noqa: BLE001
            return False
    return False

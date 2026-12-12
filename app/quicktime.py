"""Mac：让下载的视频能直接用 QuickTime（还有访达的空格预览、照片、iMovie）打开。

QuickTime 用的是系统的 AVFoundation：认 H.264、H.265（必须标成 hvc1，标成 hev1 的不认）和 AV1
（要 Mac 有 AV1 硬件解码：M3 起），不认 VP9 / VP8。YouTube 的 2K / 4K 只有 VP9 和 AV1。
- 解析时：「兼容优先」在 Mac 上按 QuickTime 能不能放来挑编码（compat_rank）
- 下载后：H.265 标成 hev1 的改标成 hvc1，只改标签、几秒钟；VP9 / VP8（没有 AV1 硬件解码时还有 AV1）
  用 Mac 自带的硬件编码器转成 H.265（fix_file）
"""
import functools
import json
import os
import subprocess
import sys
import threading

_NICE = ['/usr/bin/nice', '-n', '10'] if os.path.isfile('/usr/bin/nice') else []
_PLAYABLE_AUDIO = {'aac', 'mp3', 'alac', 'ac3', 'eac3', 'opus', 'flac'}
# 转码时找不到原码率就按分辨率给（H.265 硬件编码，和 YouTube 的 VP9 画质相当）
_FALLBACK_KBPS = ((2160, 18000), (1440, 10000), (1080, 6000), (720, 3500), (0, 2500))


@functools.lru_cache(maxsize=None)
def av1_hw():
    """这台 Mac 能不能硬件解码 AV1（M3 起能）：能的话 QuickTime 就能放 AV1。"""
    if sys.platform != 'darwin':
        return False
    try:
        import ctypes
        vt = ctypes.cdll.LoadLibrary('/System/Library/Frameworks/VideoToolbox.framework/VideoToolbox')
        vt.VTIsHardwareDecodeSupported.restype = ctypes.c_bool
        vt.VTIsHardwareDecodeSupported.argtypes = [ctypes.c_uint32]
        return bool(vt.VTIsHardwareDecodeSupported(int.from_bytes(b'av01', 'big')))
    except (OSError, AttributeError):
        return False


def compat_rank(av1=None):
    """「兼容优先」的编码排序（小的优先）：QuickTime 能放的排前面，H.265 下载后最多改个标签。"""
    av1 = av1_hw() if av1 is None else av1
    return {'h264': 0, None: 0, 'h265': 1, 'av1': 2 if av1 else 4, 'vp9': 3, 'vp8': 4}


def probe(ffprobe, path):
    out = subprocess.run([ffprobe, '-v', 'error', '-show_entries',
                          'stream=index,codec_type,codec_name,codec_tag_string,pix_fmt,bit_rate,height,'
                          'color_primaries,color_transfer,color_space:stream_disposition=attached_pic',
                          '-of', 'json', path], capture_output=True, text=True, timeout=30).stdout
    return json.loads(out or '{}').get('streams') or []


def plan(streams, av1=None):
    """看 ffprobe 的结果决定怎么处理：None（QuickTime 能直接放）、'retag'（只改标签）、'encode'（要转码）。"""
    av1 = av1_hw() if av1 is None else av1
    video = main_video(streams)
    if not video:
        return None
    codec = video.get('codec_name')
    if codec in ('vp9', 'vp8') or (codec == 'av1' and not av1):
        return 'encode'
    if any(s.get('codec_type') == 'audio' and s.get('codec_name') not in _PLAYABLE_AUDIO for s in streams):
        return 'encode'
    if codec == 'hevc' and video.get('codec_tag_string') != 'hvc1':
        return 'retag'
    return None


def main_video(streams):
    return next((s for s in streams if s.get('codec_type') == 'video'
                 and not (s.get('disposition') or {}).get('attached_pic')), None)


def _cover(streams):
    return next((s for s in streams if s.get('codec_type') == 'video'
                 and (s.get('disposition') or {}).get('attached_pic')), None)


# 只把视频常用的色彩信息带过去：别的值（比如 RGB 视频的 gbr）硬件编码器不接受
_COLOR_OK = {
    'color_primaries': {'bt709', 'bt2020', 'smpte170m', 'bt470bg', 'smpte432'},
    'color_transfer': {'bt709', 'smpte2084', 'arib-std-b67', 'smpte170m', 'bt2020-10'},
    'color_space': {'bt709', 'bt2020nc', 'smpte170m', 'bt470bg'},
}


def encode_args(streams):
    """H.265 硬件编码的参数：码率比原视频略高（不比原来差），10 位（HDR）的保持 10 位和色彩信息。"""
    video = main_video(streams)
    kbps = int(video.get('bit_rate') or 0) // 1000
    if kbps:
        kbps = min(60000, max(1500, int(kbps * 1.1)))
    else:
        h = int(video.get('height') or 0)
        kbps = next(k for res, k in _FALLBACK_KBPS if h >= res)
    args = ['-c:v:0', 'hevc_videotoolbox', '-allow_sw', '1', '-b:v:0', f'{kbps}k', '-tag:v:0', 'hvc1']
    if '10' in (video.get('pix_fmt') or ''):
        args += ['-profile:v:0', 'main10', '-pix_fmt:v:0', 'p010le']
    else:
        args += ['-profile:v:0', 'main', '-pix_fmt:v:0', 'yuv420p']
    for key, opt in (('color_primaries', '-color_primaries'), ('color_transfer', '-color_trc'),
                     ('color_space', '-colorspace')):
        if video.get(key) in _COLOR_OK[key]:
            args += [opt, video[key]]
    audio = [s for s in streams if s.get('codec_type') == 'audio']
    args += ['-c:a', 'copy'] if all(s.get('codec_name') in _PLAYABLE_AUDIO for s in audio) else \
        ['-c:a', 'aac', '-b:a', '192k']
    return args


def command(ffmpeg, src, dst, streams, action):
    video = main_video(streams)
    if action == 'retag':
        return [ffmpeg, '-hide_banner', '-v', 'error', '-y', '-i', src, '-map', '0', '-c', 'copy',
                f'-tag:{video["index"]}', 'hvc1', '-movflags', '+faststart', dst]
    cover = _cover(streams)
    maps = ['-map', f'0:{video["index"]}', '-map', '0:a?', '-map', '0:s?']
    if cover:      # 嵌在视频里的封面原样带过去，访达里照样显示
        maps += ['-map', f'0:{cover["index"]}', '-c:v:1', 'copy', '-disposition:v:1', 'attached_pic']
    return [*_NICE, ffmpeg, '-hide_banner', '-v', 'error', '-y', '-i', src, *maps, *encode_args(streams),
            '-c:s', 'mov_text', '-movflags', '+faststart', '-progress', 'pipe:1', '-nostats', dst]


def fix_file(ffmpeg, path, encode=True, duration=None, on_progress=None, should_stop=None, on_start=None):
    """需要的话把 path 处理成 QuickTime 能放的 MP4。返回 (新路径, 做了什么)；不用处理返回 (path, None)。
    encode=False：只改标签，不转码（转码要花时间，只在「兼容优先」时做）。
    被取消时抛 InterruptedError；失败抛 RuntimeError（原文件不动）。"""
    ffprobe = os.path.join(os.path.dirname(ffmpeg), 'ffprobe')
    streams = probe(ffprobe, path)
    action = plan(streams)
    if not action or (action == 'encode' and not encode):
        return path, None
    if on_start:
        on_start(action)
    base = os.path.splitext(path)[0]
    dst = base + '.mp4'
    tmp = base + '.quicktime.tmp.mp4'
    cmd = command(ffmpeg, path, tmp, streams, action)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            encoding='utf-8', errors='replace')
    err_lines = []
    threading.Thread(target=lambda: err_lines.extend(proc.stderr), daemon=True).start()
    try:
        for line in proc.stdout:
            if should_stop and should_stop():
                proc.kill()
                proc.wait()
                raise InterruptedError('cancelled')
            if line.startswith('out_time_us=') and duration and on_progress:
                try:
                    on_progress(min(1.0, int(line.split('=', 1)[1]) / 1e6 / duration))
                except ValueError:
                    pass
        proc.wait()
        if proc.returncode != 0 or not os.path.exists(tmp):
            raise RuntimeError(''.join(err_lines[-5:]).strip() or f'ffmpeg 退出码 {proc.returncode}')
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    if dst != path:
        os.remove(path)
    return dst, action

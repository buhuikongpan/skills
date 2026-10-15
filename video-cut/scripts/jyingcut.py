#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jyingcut.py —— JyingCut 核心脚本
按响度(静音)检测剪掉音频/视频中的长停顿，保持音画同步。

用法:
  python jyingcut.py <input> [options]

<input>: 可以是纯人声音频(mp3/wav/m4a/aac...)，也可以是带人声的视频(mp4/mov/mkv...)
         - 若输入是视频: 默认同时处理音轨和画面(音画同步剪停顿)
         - 若输入是纯音频: 只处理这段音频

输出: 在输入同目录生成 <原名>_no_pause.<ext>，绝不覆盖原文件。

常用选项:
  -t, --silence-sec   停顿判定时长(秒)，默认 0.5；既是检测阈值也是每处停顿保留的缓冲时长
                    （停顿超过该时长才剪，且只剪超阈值部分，不把停顿剪到 0）
  -n, --noise-db      静音判定响度阈值(dB)，默认 -35
  -a, --audio-only    只处理音轨/纯音频(不动画面)
  -d, --dry-run       只检测并列出停顿区间，不生成文件(先看再剪)
  -o, --out <path>    指定输出文件路径
  -k, --keep          即使去掉停顿后剩得太碎也照常生成(否则会提示风险)
"""
import argparse, json, os, re, shutil, subprocess, sys

SIL_START = re.compile(r"silence_start:\s*([0-9.]+)")
SIL_END   = re.compile(r"silence_end:\s*([0-9.]+)")


def run_ffmpeg(args, timeout=3600):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout + p.stderr
    except FileNotFoundError:
        sys.exit("没有找到 ffmpeg，请先安装并把 ffmpeg 加入 PATH")


def detect_silence(path, noise_db, silence_sec):
    """用 ffmpeg silencedetect 检测停顿区间，返回 [(start,end),...]"""
    cmd = ["ffmpeg", "-i", path,
           "-af", f"silencedetect=noise={noise_db}dB:d={silence_sec}",
           "-f", "null", "-"]
    rc, out = run_ffmpeg(cmd)
    starts = [float(m) for m in SIL_START.findall(out)]
    ends   = [float(m) for m in SIL_END.findall(out)]
    if len(starts) != len(ends):
        # 最后一个停顿还没结束(到文件尾)，补一个结束点
        dur = get_duration(path)
        while len(ends) < len(starts):
            ends.append(dur)
    return list(zip(starts, ends))


def get_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", path]
    rc, out = run_ffmpeg(cmd)
    try:
        return float(out.strip().splitlines()[-1])
    except Exception:
        return 0.0


def has_video_stream(path):
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0",
           "-show_entries", "stream=codec_type", "-of", "csv=p=0", path]
    rc, out = run_ffmpeg(cmd)
    return "video" in out


def build_cuts(duration, silences, keep_sec, min_gap=0.05):
    """决定真正要剪掉的区间：停顿超过 keep_sec 秒的部分才剪，保留 keep_sec 秒停顿缓冲。

    - 停顿时长 <= keep_sec：本就属于正常气口，完整保留，不剪；
    - 片头停顿（首个且起始于视频开头附近）：保留 [s, s+keep] 作为开场过渡，剪 [s+keep, e]；
    - 其余（中间/结尾）停顿：保留 [e-keep, e] 作为句间缓冲/结尾余韵，剪 [s, e-keep]。

    返回 [(start,end),...]（要剪掉的区间，均大于 min_gap）。
    """
    cuts = []
    for i, (s, e) in enumerate(silences):
        s, e = float(s), float(e)
        if e - s <= keep_sec:
            continue                        # 未超阈值: 停顿完整保留, 不剪
        if i == 0 and s < keep_sec:
            a, b = s + keep_sec, e          # 片头: 保留开头 keep_sec 秒缓冲
        else:
            a, b = s, e - keep_sec          # 其余: 保留结尾 keep_sec 秒缓冲
        if b - a >= min_gap:
            cuts.append((round(a, 4), round(b, 4)))
    return cuts


def build_segments(duration, cuts, min_gap=0.05):
    """由要剪掉的区间(cuts)求补，得到要保留的音画片段 [(start,end),...]"""
    segs = []
    cursor = 0.0
    for s, e in cuts:
        s, e = float(s), float(e)
        if e <= cursor:
            continue
        if s - cursor >= min_gap:
            segs.append((cursor, s))
        cursor = e
    if duration - cursor >= min_gap:
        segs.append((cursor, duration))
    segs = [(round(a, 4), round(b, 4)) for a, b in segs if b - a >= min_gap]
    return segs


def build_filtergraph(segs, do_audio, do_video):
    """为每个保留片段生成 atrim/trim+asetpts/setpts，然后 concat，保证音画用同一组区间而同步"""
    parts = []
    concat_ins = []
    for i, (a, b) in enumerate(segs):
        if do_video:
            parts.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}];")
            concat_ins.append(f"[v{i}]")
        if do_audio:
            parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}];")
            concat_ins.append(f"[a{i}]")
    if not concat_ins:
        return None
    n = len(segs)
    if do_video and do_audio:
        p = "".join(parts) + "".join(concat_ins) + f"concat=n={n}:v=1:a=1[outv][outa]"
        return p, ["-map", "[outv]", "-map", "[outa]"]
    if do_video:
        p = "".join(parts) + "".join(concat_ins) + f"concat=n={n}:v=1:a=0[outv]"
        return p, ["-map", "[outv]"]
    p = "".join(parts) + "".join(concat_ins) + f"concat=n={n}:v=0:a=1[outa]"
    return p, ["-map", "[outa]"]


def main():
    # 统一用 UTF-8 输出，避免 Windows GBK 控制台（✔ 等字符）导致的编码崩溃
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="JyingCut: 按响度剪掉长停顿")
    ap.add_argument("input")
    ap.add_argument("-t", "--silence-sec", type=float, default=0.5)
    ap.add_argument("-n", "--noise-db", default="-35")
    ap.add_argument("-a", "--audio-only", action="store_true")
    ap.add_argument("-d", "--dry-run", action="store_true")
    ap.add_argument("-o", "--out")
    ap.add_argument("-k", "--keep", action="store_true")
    args = ap.parse_args()

    src = args.input
    if not os.path.isfile(src):
        sys.exit(f"文件不存在: {src}")
    duration = get_duration(src)
    print(f"时长: {duration:.2f}s")

    silences = detect_silence(src, args.noise_db, args.silence_sec)
    tot = sum(e - s for s, e in silences)
    print(f"检测到 {len(silences)} 处停顿(响度>{args.noise_db}dB、持续>{args.silence_sec}s)，共 {tot:.2f}s:")
    for i, (s, e) in enumerate(silences, 1):
        print(f"  {i:>2}. {s:8.3f}s -> {e:8.3f}s   (静音 {e-s:.3f}s)")
    if not silences:
        print("没有找到符合条件的停顿，无需处理。")
        return

    # 只剪超越阈值时长的部分，每处停顿保留 阈值秒 的缓冲，不把停顿剪到 0
    cuts = build_cuts(duration, silences, args.silence_sec)
    trim_tot = sum(b - a for a, b in cuts)
    if cuts:
        print(f"其中超过 {args.silence_sec}s 的 {len(cuts)} 处将裁剪超阈值部分（每处保留 {args.silence_sec}s 停顿缓冲），实剪 {trim_tot:.2f}s:")
        for i, (a, b) in enumerate(cuts, 1):
            print(f"  剪 {a:8.3f}s -> {b:8.3f}s")

    if args.dry_run:
        print("\n[dry-run] 只列出停顿与将剪区间，不生成文件。确认无误后去掉 -d 再跑。")
        return

    do_video = has_video_stream(src) and not args.audio_only
    segs = build_segments(duration, cuts)
    kept = sum(b - a for a, b in segs)
    print(f"将保留 {len(segs)} 段连续内容，共 {kept:.2f}s（已含各停顿保留的缓冲）；剪掉的部分由 ffmpeg 平滑衔接。")
    if kept / max(duration, 1e-9) < 0.15 and not args.keep:
        print("提示: 保留内容占比过低(<15%)，可能是检测阈值过严或文件本来就很空。")
        print("      若确认无误请加 -k 继续，或调低 -n(-30) / 调大 -t。")
        return

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(src)),
                                   _new_name(src))
    fg = build_filtergraph(segs, do_audio=True, do_video=do_video)
    if fg is None:
        sys.exit("没有可保留的片段。")
    graph, maps = fg
    cmd = ["ffmpeg", "-y", "-i", src, "-filter_complex", graph] + maps
    if do_video:
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd += [out]
    print(f"正在生成: {out} ...")
    rc, log = run_ffmpeg(cmd)
    if rc != 0:
        sys.exit("ffmpeg 处理失败:\n" + log[-3000:])
    print(f"[完成] 已生成 {out}（原文件未动，可在剪映里替换素材）。")


def _new_name(src):
    d = os.path.dirname(src)
    base = os.path.splitext(os.path.basename(src))[0]
    out = os.path.join(d, f"{base}_no_pause{os.path.splitext(src)[1]}")
    i = 1
    while os.path.exists(out):
        out = os.path.join(d, f"{base}_no_pause_{i}{os.path.splitext(src)[1]}")
        i += 1
    return out


if __name__ == "__main__":
    main()

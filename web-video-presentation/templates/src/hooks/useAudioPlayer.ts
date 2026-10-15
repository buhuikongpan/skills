import { useEffect, useRef } from "react";
import type { ChapterDef } from "../registry/types";

export type PlaybackMode = "manual" | "audio" | "auto";

interface Options {
  chapters: ChapterDef[];
  cursor: { chapter: number; step: number; beat: number };
  /**
   * SRT 模式：整条不切配音 MP3 的路径（如 /audio/full.mp3）。
   * 自动模式：传 null —— 播放层按 beat 逐片段驱动。
   */
  audioSrc: string | null;
  /** `manual` = no playback. `audio` = play but don't auto-advance.
   *  `auto` = play and auto-advance. */
  mode: PlaybackMode;
  /** Small breathing pad (ms) after audio finishes before advancing,
   *  in `auto` mode. Default 200ms. */
  trailMs?: number;
  /** Has the user started auto playback? (Browsers block autoplay until
   *  the page receives a user gesture; the AutoStartGate flips this.) */
  autoStarted: boolean;
  /** 自动模式：当前 beat 片段播完 / 估时耗尽时推进 beat（句尽换屏）。 */
  onAutoAdvance: () => void;
  /** SRT 模式：播放头 locate() 出 (chapter, step, beat) 时回写游标。 */
  onLocate: (chapter: number, step: number, beat: number) => void;
}

interface LocEntry {
  chapter: number;
  step: number;
  beat: number;
  start: number;
}

/**
 * Build a flat locate table from the unified chapter data (SRT mode).
 * One entry per beat that has a startSec; the table is ordered by time.
 * 定位规则：当前播放头 >= 某 beat 起点，且 < 下一个 beat 起点 → 落在该 beat。
 * step 边界由各 step 首个 beat 的 startSec 自然给出（屏幕切换 = 句子起止）。
 * 没有 sec 的 beat（如静音过渡 / 未回填）不产生入口 —— 播放头落在缺口时
 * 保持上一个已知 beat（不跳不拽）。
 */
function buildLocator(chapters: ChapterDef[]) {
  const entries: LocEntry[] = [];
  for (let c = 0; c < chapters.length; c++) {
    for (let s = 0; s < chapters[c]!.steps.length; s++) {
      for (let b = 0; b < chapters[c]!.steps[s]!.beats.length; b++) {
        const beat = chapters[c]!.steps[s]!.beats[b]!;
        if (beat.startSec != null) {
          entries.push({ chapter: c, step: s, beat: b, start: beat.startSec });
        }
      }
    }
  }
  if (entries.length === 0) return null;
  return (t: number) => {
    let pick = entries[0]!;
    for (const e of entries) {
      if (t >= e.start) pick = e;
      else break;
    }
    return pick;
  };
}

/** Estimate spoken duration (ms) for a Chinese narration string. */
function estimateMs(text: string): number {
  if (!text) return 1500;
  return Math.max(1500, text.length * 250);
}

/**
 * Unified audio layer for the two-level model.
 *
 * 自动模式（audioSrc = null）—— 每 beat 一个 TTS 片段：
 *   src = /audio/<id>/<step+1>-<beat+1>.mp3 （1-indexed，与
 *   extract-narrations 输出一致）。片段播完 → onAutoAdvance 推进 beat。
 *   片段缺失 / 播放失败 → 按当前 beat 文本估时（~250ms/字）推进，
 *   开发期没合成音频也能预览节奏。
 *
 * SRT 模式（audioSrc = 整条路径）—— 单条 MP3 从头播到尾：
 *   timeupdate → locate(currentTime) → onLocate 回写游标，永不回拽
 *   （红线：音频不切不拼，见 references/SRT-MODE.md）。cursor 变化只在
 *   audio 模式下手动 seek 到当前 beat 起点；auto 模式由播放头驱动，
 *   绝不在自然播放中回拽。
 */
export function useAudioPlayer({
  chapters,
  cursor,
  audioSrc,
  mode,
  trailMs = 200,
  autoStarted,
  onAutoAdvance,
  onLocate,
}: Options) {
  const onAdvanceRef = useRef(onAutoAdvance);
  onAdvanceRef.current = onAutoAdvance;
  const onLocateRef = useRef(onLocate);
  onLocateRef.current = onLocate;
  const cursorRef = useRef(cursor);
  cursorRef.current = cursor;
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const isAutoMode = audioSrc == null;
  const ch = chapters[cursor.chapter]!;
  const step = ch.steps[cursor.step]!;
  const beatText = step.beats[cursor.beat]?.text ?? "";
  const perBeatSrc = isAutoMode
    ? `${import.meta.env.BASE_URL}audio/${ch.id}/${cursor.step + 1}-${cursor.beat + 1}.mp3`
    : null;

  // SRT locate 表每次渲染构建（数据量小，几十章 × 几屏 × 几句即可忽略），
  // 保证开发期回填时间戳 / 改步数后立即可用，无需 rebuild 缓存。
  const locate = isAutoMode ? null : buildLocator(chapters);

  /* ── 自动模式：逐 beat 片段 ─────────────────────────────── */
  useEffect(() => {
    if (!isAutoMode) return;
    const prev = audioRef.current;
    if (prev) {
      prev.pause();
      prev.removeAttribute("src");
      prev.load();
      audioRef.current = null;
    }
    if (mode === "manual") return;
    if (mode === "auto" && !autoStarted) return;

    let advanced = false;
    let timer: number | null = null;
    const advanceAfter = (ms: number) => {
      if (mode !== "auto" || advanced) return;
      timer = window.setTimeout(() => {
        if (advanced) return;
        advanced = true;
        onAdvanceRef.current();
      }, Math.max(0, ms));
    };

    const fallbackMs = estimateMs(beatText);

    if (perBeatSrc) {
      const audio = new Audio(perBeatSrc);
      audioRef.current = audio;
      audio.preload = "auto";
      audio.addEventListener("ended", () => advanceAfter(trailMs));
      audio.addEventListener("error", () => {
        if (mode === "auto") advanceAfter(fallbackMs);
      });
      audio.play().catch(() => {
        if (mode === "auto") advanceAfter(fallbackMs);
      });
    } else if (mode === "auto") {
      advanceAfter(fallbackMs);
    }

    return () => {
      advanced = true;
      if (timer != null) clearTimeout(timer);
      const a = audioRef.current;
      if (a) {
        a.pause();
        a.removeAttribute("src");
        a.load();
        audioRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAutoMode, perBeatSrc, beatText, mode, autoStarted, trailMs]);

  /* ── SRT 模式：整条定位 ─────────────────────────────────── */
  useEffect(() => {
    if (isAutoMode || !audioSrc) return;
    const audio = new Audio(audioSrc);
    audio.preload = "auto";
    audioRef.current = audio;

    let lastKey = "";
    const onTime = () => {
      const t = audio.currentTime;
      const loc = locate;
      if (!loc) return;
      const { chapter, step: s, beat } = loc(t);
      const key = `${chapter}:${s}:${beat}`;
      if (key !== lastKey) {
        lastKey = key;
        onLocateRef.current(chapter, s, beat);
      }
      if (audio.duration && t >= audio.duration - 0.05) audio.pause();
    };
    const onEnded = () => audio.pause();

    audio.addEventListener("timeupdate", onTime);
    audio.addEventListener("ended", onEnded);
    return () => {
      audio.pause();
      audio.removeEventListener("timeupdate", onTime);
      audio.removeEventListener("ended", onEnded);
      audioRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAutoMode, audioSrc]);

  // SRT 模式：mode / autoStarted 变化 → 播放 / 暂停 / seek 到当前句起点。
  // Seek 只发生在手动跳转 / 模式切换，绝不在自然播放中回拽。
  useEffect(() => {
    if (isAutoMode || !audioSrc) return;
    const a = audioRef.current;
    if (!a) return;
    if (mode === "manual" || (mode === "auto" && !autoStarted)) {
      a.pause();
      return;
    }
    const { chapter: mc, step: ms, beat: mb } = cursorRef.current;
    const target = chapters[mc]!.steps[ms]!.beats[mb]?.startSec ?? 0;
    if (mode === "audio") {
      try {
        if (a.readyState >= 1) a.currentTime = target;
        else {
          const onMeta = () => {
            a.currentTime = target;
            a.removeEventListener("loadedmetadata", onMeta);
          };
          a.addEventListener("loadedmetadata", onMeta);
        }
      } catch {
        /* ignore */
      }
    }
    a.play().catch(() => {
      /* user already gestured */
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAutoMode, audioSrc, mode, autoStarted]);
}
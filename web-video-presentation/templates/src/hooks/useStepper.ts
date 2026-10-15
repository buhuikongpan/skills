import { useCallback, useEffect, useMemo, useState } from "react";
import type { ChapterDef } from "../registry/types";

/**
 * Bump this when chapter step counts / structure change so old persisted
 * cursors don't land mid-removed-step.
 */
const STORAGE_KEY = "presentation-cursor-v5";

/**
 * 统一两级游标：chapter（章）→ step（屏）→ beat（句）。
 *
 * 三种推进路径共用同一游标、同一数据（CHAPTERS[].steps[].beats）：
 *   • 手动模式 —— 点击 / ←→ 逐句推进：beat 前进，句尽换屏（step 前进），
 *     屏尽换章。行为等同旧"逐屏推进"，但粒度是句 —— 这才是视频感。
 *   • 自动模式（TTS 逐片）—— 每个 beat 片段播完 → next()，逻辑与手动相同。
 *   • SRT 模式（整条定位）—— 由播放头 locate() 得出 {step, beat}，直接
 *     jumpTo()，不经过 next()，永不回拽。
 */
export type Cursor = { chapter: number; step: number; beat: number };

export interface StepperState {
  cursor: Cursor;
  totalChapters: number;
  chapterTotalSteps: number;
  stepTotalBeats: number;
  globalIndex: number;
  totalGlobal: number;
  next(): void;
  prev(): void;
  jumpToChapter(idx: number, step?: number): void;
  jumpToGlobal(globalIdx: number): void;
  /** SRT 模式由播放头定位时调用；也给 URL 深链 /?step=N 用。 */
  jumpTo(chapter: number, step: number, beat?: number): void;
}

const clamp = (n: number, lo: number, hi: number) =>
  Math.max(lo, Math.min(hi, n));

/**
 * Clamp a (possibly stale) cursor to the current chapter list. Persisted
 * cursors can outlive structural changes — fewer chapters, fewer steps,
 * a different scaffolded project sharing the same dev-server origin — so
 * we always re-validate before handing one to React.
 */
function sanitize(cursor: Cursor, chapters: ChapterDef[]): Cursor {
  if (chapters.length === 0) return { chapter: 0, step: 0, beat: 0 };
  const chapter = clamp(cursor.chapter | 0, 0, chapters.length - 1);
  const stepCount = chapters[chapter]!.steps.length;
  const step = clamp(cursor.step | 0, 0, Math.max(0, stepCount - 1));
  const beatCount = chapters[chapter]!.steps[step]!.beats.length;
  const beat = clamp(cursor.beat | 0, 0, Math.max(0, beatCount - 1));
  return { chapter, step, beat };
}

export function useStepper(chapters: ChapterDef[]): StepperState {
  const [cursor, setCursor] = useState<Cursor>(() => {
    const fallback = { chapter: 0, step: 0, beat: 0 };
    if (typeof window === "undefined") return fallback;
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) return sanitize(JSON.parse(raw), chapters);
    } catch {
      /* ignore */
    }
    return fallback;
  });

  // Re-sanitize if the chapter list shape changes after mount (e.g. HMR
  // updates `chapters.ts`) — keeps a stale persisted cursor from leaking
  // into a render where it's now out of range.
  useEffect(() => {
    setCursor((cur) => {
      const next = sanitize(cur, chapters);
      return next.chapter === cur.chapter &&
        next.step === cur.step &&
        next.beat === cur.beat
        ? cur
        : next;
    });
  }, [chapters]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(cursor));
    } catch {
      /* ignore */
    }
  }, [cursor]);

  const offsets = useMemo(() => {
    const arr: number[] = [];
    let acc = 0;
    for (const c of chapters) {
      arr.push(acc);
      acc += c.steps.length;
    }
    return arr;
  }, [chapters]);
  const totalGlobal = useMemo(
    () => chapters.reduce((s, c) => s + c.steps.length, 0),
    [chapters],
  );
  const globalIndex = (offsets[cursor.chapter] ?? 0) + cursor.step;

  const jumpTo = useCallback(
    (chapter: number, step: number, beat = 0) => {
      const ch = clamp(chapter, 0, chapters.length - 1);
      const c = chapters[ch]!;
      const st = clamp(step, 0, c.steps.length - 1);
      const b = clamp(beat, 0, c.steps[st]!.beats.length - 1);
      setCursor({ chapter: ch, step: st, beat: b });
    },
    [chapters],
  );

  const next = useCallback(() => {
    setCursor((cur) => {
      const c = chapters[cur.chapter]!;
      const st = c.steps[cur.step]!;
      if (cur.beat < st.beats.length - 1)
        return { ...cur, beat: cur.beat + 1 };
      if (cur.step < c.steps.length - 1)
        return { ...cur, step: cur.step + 1, beat: 0 };
      if (cur.chapter < chapters.length - 1)
        return { chapter: cur.chapter + 1, step: 0, beat: 0 };
      return cur;
    });
  }, [chapters]);

  const prev = useCallback(() => {
    setCursor((cur) => {
      if (cur.beat > 0) return { ...cur, beat: cur.beat - 1 };
      if (cur.step > 0) {
        const st = chapters[cur.chapter]!.steps[cur.step - 1]!;
        return {
          ...cur,
          step: cur.step - 1,
          beat: st.beats.length - 1,
        };
      }
      if (cur.chapter > 0) {
        const p = chapters[cur.chapter - 1]!;
        const lastStep = p.steps[p.steps.length - 1]!;
        return {
          chapter: cur.chapter - 1,
          step: p.steps.length - 1,
          beat: lastStep.beats.length - 1,
        };
      }
      return cur;
    });
  }, [chapters]);

  const jumpToChapter = useCallback(
    (idx: number, step = 0) => {
      const ch = clamp(idx, 0, chapters.length - 1);
      const c = chapters[ch]!;
      setCursor({
        chapter: ch,
        step: clamp(step, 0, c.steps.length - 1),
        beat: 0,
      });
    },
    [chapters],
  );

  const jumpToGlobal = useCallback(
    (g: number) => {
      const target = clamp(g, 0, totalGlobal - 1);
      let acc = 0;
      for (let i = 0; i < chapters.length; i++) {
        const t = chapters[i]!.steps.length;
        if (target < acc + t) {
          setCursor({ chapter: i, step: target - acc, beat: 0 });
          return;
        }
        acc += t;
      }
    },
    [chapters, totalGlobal],
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement) return;
      if (e.key === "ArrowRight" || e.key === " ") {
        e.preventDefault();
        next();
      } else if (e.key === "ArrowLeft" || e.key === "Backspace") {
        e.preventDefault();
        prev();
      } else if (e.key === "Home") {
        setCursor({ chapter: 0, step: 0, beat: 0 });
      } else if (e.key === "End") {
        const last = chapters.length - 1;
        const c = chapters[last]!;
        const lastStep = c.steps[c.steps.length - 1]!;
        setCursor({
          chapter: last,
          step: c.steps.length - 1,
          beat: lastStep.beats.length - 1,
        });
      } else if (e.key >= "1" && e.key <= "9") {
        const n = Number(e.key) - 1;
        if (n < chapters.length) jumpToChapter(n, 0);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [next, prev, jumpToChapter, chapters]);

  const ch = chapters[cursor.chapter]!;
  const st = ch.steps[cursor.step]!;
  return {
    cursor,
    totalChapters: chapters.length,
    chapterTotalSteps: ch.steps.length,
    stepTotalBeats: st.beats.length,
    globalIndex,
    totalGlobal,
    next,
    prev,
    jumpToChapter,
    jumpToGlobal,
    jumpTo,
  };
}
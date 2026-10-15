import type { ChapterDef } from "./types";
import ExampleChapter from "../chapters/01-example/Example";
import { steps as exampleSteps } from "../chapters/01-example/steps";

/**
 * 章节注册 —— 统一两级模型（自动 / SRT 共用）。
 *
 * 每章提供 `steps: TimedStep[]`（在章节文件夹的 steps.ts 里）。数组长度
 * 决定该章 step 数，每 step 的 beats[] 决定句数（播放推进粒度）—— 没有
 * 独立的 totalSteps 需要维护，杜绝游标 / 音频 / 组件 switch 漂移。
 *
 * 音频模式由 `AUDIO_SRC` 决定（两种模式唯一差异，看 references/SRT-MODE.md）：
 *   • AUDIO_SRC = null        → 自动模式（TTS）：每 beat 合成一个独立 mp3，
 *                               文件约定 public/audio/<id>/<step>-<beat>.mp3
 *                               （1-indexed，与 extract-narrations 输出一致）。
 *   • AUDIO_SRC = 路径         → SRT 模式：整条不切 MP3（public/audio/full.mp3），
 *                               beats[].startSec/endSec 由用户 SRT 时间戳回填。
 */
export const AUDIO_SRC: string | null = null;

/**
 * Order = order of presentation.
 * Visual styling (color, fonts) comes entirely from the active theme —
 * chapters never hard-code palette / font names. See THEMES.md.
 */
export const CHAPTERS: ChapterDef[] = [
  {
    id: "example",
    title: "示例章节",
    steps: exampleSteps,
    Component: ExampleChapter,
  },
];
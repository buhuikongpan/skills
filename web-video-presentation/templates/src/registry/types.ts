import type { ComponentType } from "react";

/**
 * 两级模型统一数据结构（自动模式 / SRT 模式共用同一套编排）。
 *
 * 播放节奏分两级：
 *   step（一屏）  ← 屏幕切换边界。一屏 = 一个聚焦想法
 *     └─ beat（一句）← 句级游标：播放/录屏的推进单位，每句口播一个
 *
 * 重要：**beat 是播放游标的推进单位，≠ 每句都要有动画**（见
 * CHAPTER-CRAFT.md「先有分享，后有画面」）—— 需要画面的句子上才用
 * `{beat >= n && …}` 挂新元素；过渡句游标照常走，屏幕保持上一步。
 *
 * 两种模式唯一的差异是"音频从哪来 + 时间戳由谁定"：
 *
 *   • 自动模式（TTS 合成）—— beats 不填 sec。每句文本由 TTS 合成一个
 *     独立 mp3（public/audio/<id>/<step>-<beat>.mp3），播放"逐 beat 片段"，
 *     每个片段播完推进 beat → step。音频时长即该 beat 的真实时长。
 *   • SRT 模式（用户录音）—— beats 填 startSec / endSec（来自用户 SRT
 *     时间戳），整条配音 MP3（public/audio/full.mp3）从头播到尾，播放头
 *     用 locate() 定位出当前 {step, beat}。音频不切、不拼，红线见
 *     references/SRT-MODE.md。
 *
 * 两级模型是**超集**：某 step 只有 1 个 beat 时，行为等同旧"一步一屏"。
 *
 * 章节组件签名统一为 { step, beat }：
 *   自动模式：beat 同样由音频驱动（每句一个片段），逐句揭示即逐 beat
 *              点亮 —— 不需要画面的过渡句不挂元素即可。
 *   SRT 模式：场景用 {beat >= n && …} 逐句门控，动画跟时间戳天然对齐。
 */

/** 一句口播 = 一个 beat = 播放游标推进的一格（不是强制动画点）。 */
export interface Beat {
  /** 该句文本。自动模式 = TTS 输入；SRT 模式 = 字幕文本（可修正 ASR 听错）。 */
  text: string;
  /** SRT 模式：该句在整条音频里的起点（秒）。自动模式不填（留 undefined）。 */
  startSec?: number;
  /** SRT 模式：该句结束 = 下一 beat 的起点（秒）。自动模式不填。 */
  endSec?: number;
}

/** 一屏 = 一个聚焦想法 = 若干句。 */
export interface TimedStep {
  label: string;
  beats: Beat[];
}

export interface ChapterStepProps {
  /** 屏内游标，0..(steps.length - 1)。 */
  step: number;
  /** 句级游标，0..(当前 step 的 beats.length - 1)。两种模式都有意义。 */
  beat: number;
}

export interface ChapterDef {
  id: string;
  title: string;
  /** 每章 = steps[]（屏），每 step = beats[]（句）。Length === steps 数。 */
  steps: TimedStep[];
  Component: ComponentType<ChapterStepProps>;
}
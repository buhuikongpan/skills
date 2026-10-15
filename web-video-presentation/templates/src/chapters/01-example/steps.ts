import type { TimedStep } from "../../registry/types";

/**
 * 示例章节 —— steps/beats 两级数据（自动 / SRT 共用，唯一真相源）。
 *
 * 自动模式：beats 只填 text（每句一个 TTS 片段，按音频时长推进 beat）。
 * SRT 模式：文本同源，startSec/endSec 由用户 SRT 时间戳回填（本章留空）。
 *
 * 数组长度 = 本章 step 数；每 step 的 beats 长度 = 该屏句数。
 * Step 计数是 1-indexed 的"第几屏"，组件里 `step === 0` 即第一屏。
 */
export const steps: TimedStep[] = [
  {
    label: "封面",
    beats: [{ text: "你的视频演示" }, { text: "第一屏，两句点亮" }],
  },
  {
    label: "分屏布局",
    beats: [
      { text: "每一步独占整个屏幕" },
      { text: "每一句是一个触发点" },
      { text: "动画卡着口播走" },
    ],
  },
  {
    label: "结尾引用",
    beats: [{ text: "换成你自己的章节" }],
  },
];
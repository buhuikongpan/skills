import { MaskReveal } from "../../components/MaskReveal";
import type { ChapterStepProps } from "../../registry/types";
import "./Example.css";

/**
 * Reference chapter — replace with your own.
 *
 * Unified two-level model: `step` = screen, `beat` = sentence. Every
 * sentence-level animation is gated with `{beat >= n && ...}` — the same
 * pattern works for BOTH modes:
 *   • Auto mode (TTS, per-beat mp3s): beat advances when each snippet ends.
 *   • SRT mode (one full recording): beat advances via playhead locate().
 *
 * Beat gating replaces the old "one big MaskReveal per step" — reveal the
 * elements your narration is actually saying, one sentence at a time.
 *
 * Each step uses SEMANTIC tokens (--text, --accent, --t-*, --space-*) so
 * you can swap themes without editing the chapter at all.
 */
export default function ExampleChapter({ step, beat }: ChapterStepProps) {
  /* Step 0 — magazine cover: kicker → title (2 beats) */
  if (step === 0) {
    return (
      <div className="ex-scene scene-pad">
        <header className="masthead">
          <span className="brand">Your Presentation</span>
          <span className="issue">Issue · 01 — Replace this</span>
        </header>
        <hr className="rule" style={{ marginTop: "var(--space-5)" }} />

        <div className="ex-cover-body">
          <div className="kicker">Chapter 01 — Example</div>
          <h1 className="ex-cover-h">
            <MaskReveal show={beat >= 0} duration={900}>
              <span className="serif-cn">这是&nbsp;</span>
            </MaskReveal>
            <MaskReveal show={beat >= 1} delay={300} duration={900}>
              <span className="serif-it ex-em">first&nbsp;step</span>
            </MaskReveal>
            <MaskReveal show={beat >= 1} delay={650} duration={900}>
              <span className="serif-cn">.</span>
            </MaskReveal>
          </h1>
          <div className="ex-cover-foot label-mono">
            <span className="dot-accent" /> &nbsp;Tap anywhere to advance
          </div>
        </div>
      </div>
    );
  }

  /* Step 1 — split layout: hero number + body (3 beats) */
  if (step === 1) {
    return (
      <div className="ex-scene scene-pad">
        <header className="masthead">
          <span className="brand">Your Presentation</span>
          <span className="issue">Issue · 01</span>
        </header>
        <hr className="rule" style={{ marginTop: "var(--space-5)" }} />

        <div className="ex-split">
          <div className="ex-split-num hero-num">02</div>
          <div className="ex-split-body">
            {beat >= 0 && (
              <div className="kicker">每一步</div>
            )}
            <h2 className="ex-split-h">
              <MaskReveal show={beat >= 1} duration={900}>
                <span className="serif-cn">独占&nbsp;</span>
              </MaskReveal>
              <MaskReveal show={beat >= 1} delay={300} duration={900}>
                <span className="serif-it ex-em">整个屏幕</span>
              </MaskReveal>
              <MaskReveal show={beat >= 2} delay={650} duration={900}>
                <span className="serif-cn">.</span>
              </MaskReveal>
            </h2>
            {beat >= 2 && (
              <p className="ex-split-p">
                The current theme controls every visual detail — palette,
                fonts, hero-number style, rule weight, decoration, motion.
                The chapter code is theme-agnostic.
              </p>
            )}
          </div>
        </div>
      </div>
    );
  }

  /* Step 2 — pull-quote close (1 beat) */
  return (
    <div className="ex-scene scene-pad ex-close">
      <div className="ex-close-inner">
        <div className="kicker">Now</div>
        <div className="pull-quote ex-quote">
          <MaskReveal show={beat >= 0} duration={1100}>
            <span className="serif-cn">Replace this with </span>
          </MaskReveal>
          <MaskReveal show={beat >= 0} delay={400} duration={1100}>
            <span className="serif-it ex-em">your own&nbsp;</span>
          </MaskReveal>
          <MaskReveal show={beat >= 0} delay={760} duration={1100}>
            <span className="serif-cn">chapters.</span>
          </MaskReveal>
        </div>
        <div className="ex-close-foot label-mono">
          See SKILL.md / CHAPTER-CRAFT.md / THEMES.md
        </div>
      </div>
    </div>
  );
}
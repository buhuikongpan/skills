/**
 * extract-narrations.ts — collect every chapter's beats and emit a flat
 * segment list that the TTS pipeline can consume.
 *
 * Run via:
 *   npm run extract-narrations           # writes audio-segments.json
 *   npm run extract-narrations -- --print # also prints to stdout
 *
 * Reads chapter order from src/registry/chapters.ts via a simple regex
 * (no React/CSS evaluation needed). For each chapter it dynamically
 * imports `src/chapters/<NN>-<id>/steps.ts` (which is React-free) and
 * flattens every beat to:
 *
 *   [
 *     { chapter, step, beat, text, audio: "<id>/<step>-<beat>.mp3" },
 *     ...
 *   ]
 *
 * Step / beat indices in the JSON are 1-indexed, matching the audio file
 * naming convention (`public/audio/<chapter>/<step>-<beat>.mp3`) used by
 * the unified two-level model (auto mode: one TTS snippet per beat).
 *
 * Empty beat texts are skipped (silent beats don't need a TTS file).
 */
import { readFile, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { resolve, dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const ROOT = resolve(__dirname, "..");
const REGISTRY_PATH = resolve(ROOT, "src/registry/chapters.ts");
const CHAPTERS_DIR = resolve(ROOT, "src/chapters");
const OUT_PATH = resolve(ROOT, "audio-segments.json");

interface Segment {
  chapter: string;
  step: number;
  beat: number;
  text: string;
  audio: string;
}

/** Parse `src/registry/chapters.ts` to learn chapter id order. */
async function readChapterOrder(): Promise<{ id: string; folder: string }[]> {
  const src = await readFile(REGISTRY_PATH, "utf8");
  // Match: id: "..."   AND   from "../chapters/<folder>/steps"
  const ids: string[] = [];
  const folders: Record<string, string> = {};

  for (const m of src.matchAll(/id:\s*["']([^"']+)["']/g)) ids.push(m[1]!);
  for (const m of src.matchAll(
    /from\s+["']\.\.\/chapters\/([^"'\/]+)\/steps["']/g,
  )) {
    // We map by import order; pair 1:1 with `ids`. Both orders are the
    // chapter declaration order in CHAPTERS so they line up.
    const folder = m[1]!;
    folders[folder] = folder;
  }

  // Map id → folder by reading each chapter's steps.ts existence.
  // Folders are typically `<NN>-<id>`; fall back to plain `<id>` if not.
  const result: { id: string; folder: string }[] = [];
  for (const id of ids) {
    const candidates = Object.keys(folders).filter((f) => f.endsWith(`-${id}`));
    const folder = candidates[0] ?? Object.keys(folders).find((f) => f === id);
    if (!folder) {
      throw new Error(
        `chapter id "${id}" registered but no matching folder found ` +
          `under src/chapters/. Expected something like NN-${id}/steps.ts`,
      );
    }
    result.push({ id, folder });
  }
  return result;
}

async function loadSteps(folder: string): Promise<unknown[]> {
  const file = join(CHAPTERS_DIR, folder, "steps.ts");
  if (!existsSync(file)) {
    throw new Error(`missing steps.ts: ${file}`);
  }
  const url = pathToFileURL(file).href;
  const mod = await import(url);
  if (!Array.isArray(mod.steps)) {
    throw new Error(
      `steps.ts in ${folder} must export an array named "steps"`,
    );
  }
  return mod.steps as unknown[];
}

async function main() {
  const print = process.argv.includes("--print");
  const order = await readChapterOrder();

  const segments: Segment[] = [];
  let silentBeats = 0;
  for (const { id, folder } of order) {
    const arr = await loadSteps(folder);
    arr.forEach((entry, i) => {
      const step = i + 1;
      if (typeof entry !== "object" || entry == null || !Array.isArray((entry as { beats?: unknown }).beats)) {
        throw new Error(
          `chapter "${id}" step ${step}: steps[] entries must be ` +
            `{ label, beats: Beat[] }. Got ${JSON.stringify(entry).slice(0, 60)}.`,
        );
      }
      (entry as { beats: unknown[] }).beats.forEach((beat, j) => {
        const beatIdx = j + 1;
        if (typeof beat !== "object" || beat == null || typeof (beat as { text?: unknown }).text !== "string") {
          throw new Error(
            `chapter "${id}" step ${step} beat ${beatIdx}: each beat must be ` +
              `{ text, startSec?, endSec? }. Got ${JSON.stringify(beat).slice(0, 60)}.`,
          );
        }
        const text = (beat as { text: string }).text;
        if (text.trim() === "") {
          // Silent beat — no TTS needed; runtime falls back to estimate.
          silentBeats++;
          return;
        }
        segments.push({
          chapter: id,
          step,
          beat: beatIdx,
          text,
          audio: `${id}/${step}-${beatIdx}.mp3`,
        });
      });
    });
  }

  await writeFile(OUT_PATH, JSON.stringify(segments, null, 2) + "\n", "utf8");

  console.error(
    `✓ extracted ${segments.length} segments from ${order.length} chapters` +
      (silentBeats > 0 ? ` (skipped ${silentBeats} silent beats)` : ""),
  );
  console.error(`  → ${OUT_PATH}`);
  if (print) console.log(JSON.stringify(segments, null, 2));
}

main().catch((err) => {
  console.error(`✗ ${err.message ?? err}`);
  process.exit(1);
});
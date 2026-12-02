/**
 * Job Taylor's decorative flourishes: a running stitch of thread finished with
 * a brass glint, and four-point stage-light glints. Purely visual, so every
 * piece is aria-hidden. See docs/brand/BRAND.md for the palette and usage rules.
 */
import type { CSSProperties } from "react";
import { cn } from "@/lib/utils";

/** Palette swatches picked by a stable hash, for company monograms (names match --brand-*). */
export const SWATCHES = ["sea", "brass", "lilac"] as const;

/** A four-point stage-light glint, the sparkle from the logo. */
function GlintStar({ className, style }: { className?: string; style?: CSSProperties }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden className={className} style={style}>
      <path d="M12 0c.7 6.4 5 11 12 12-7 1-11.3 5.6-12 12-.7-6.4-5-11-12-12 7-1 11.3-5.6 12-12z" fill="currentColor" />
    </svg>
  );
}

/**
 * A thread pulled through a short running stitch, ending in a glint: the
 * divider under a hero heading or beside a ready state.
 */
export function ThreadRule({ className, width = 96 }: { className?: string; width?: number }) {
  return (
    <div aria-hidden className={cn("inline-flex items-center gap-1.5", className)}>
      <span className="thread-rule h-[2px] rounded-full" style={{ width }} />
      <GlintStar className="size-3.5 text-brand-brass" />
    </div>
  );
}

/** Where the glints sit, as percentages of the parent, with a size and color each. */
const GLINTS = [
  { top: "12%", left: "8%", size: 14, color: "text-brand-brass", delay: "0s" },
  { top: "22%", left: "88%", size: 10, color: "text-brand-sea", delay: "0.9s" },
  { top: "70%", left: "93%", size: 16, color: "text-brand-brass", delay: "1.6s" },
  { top: "80%", left: "4%", size: 9, color: "text-brand-lilac", delay: "0.4s" },
  { top: "6%", left: "62%", size: 8, color: "text-brand-sea", delay: "2.1s" },
] as const;

/**
 * A few twinkling stage-light glints scattered over a positioned parent. The
 * twinkle is switched off by the reduced-motion rule in index.css.
 */
export function Glints({ className, count = GLINTS.length }: { className?: string; count?: number }) {
  return (
    <div aria-hidden className={cn("pointer-events-none absolute inset-0 overflow-hidden", className)}>
      {GLINTS.slice(0, count).map((q, i) => (
        <GlintStar
          key={i}
          className={cn("absolute animate-twinkle", q.color)}
          style={{ top: q.top, left: q.left, width: q.size, height: q.size, animationDelay: q.delay }}
        />
      ))}
    </div>
  );
}

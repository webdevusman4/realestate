"use client";

import { useEffect, useRef, useState } from "react";
import s from "@/components/site.module.css";

type Step = { title: string; text: string };

/**
 * Numbered steps on a gold rail that fills as the section scrolls into view, each step lighting up in turn,
 * like a building going up floor by floor. Same look as the Twin Tower styles' process rail.
 */
export default function StepRail({ steps }: { steps: readonly Step[] }) {
  const ref = useRef<HTMLOListElement>(null);
  const [done, setDone] = useState(-1);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      el.style.setProperty("--p", "1");
      const id = requestAnimationFrame(() => setDone(steps.length - 1));
      return () => cancelAnimationFrame(id);
    }
    let raf = 0;
    const update = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const r = el.getBoundingClientRect();
        const vh = window.innerHeight;
        if (r.bottom < -100 || r.top > vh + 100) return;
        // 0 when the rail's top reaches 85% of the viewport, 1 when its bottom reaches 45%.
        const p = Math.min(1, Math.max(0, (vh * 0.85 - r.top) / (r.height + vh * 0.4)));
        el.style.setProperty("--p", p.toFixed(3));
        setDone(Math.min(steps.length - 1, Math.floor(p * steps.length + 0.15) - 1));
      });
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, [steps.length]);

  return (
    <ol className={s.rail} ref={ref}>
      <i className={s.railFill} aria-hidden="true" />
      {steps.map((st, i) => (
        <li key={st.title} className={i <= done ? s.stepOn : undefined}>
          <span className={s.stepDot} aria-hidden="true">
            {String(i + 1).padStart(2, "0")}
          </span>
          <h3>{st.title}</h3>
          <p>{st.text}</p>
        </li>
      ))}
    </ol>
  );
}

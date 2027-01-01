"use client";

/**
 * Free walk through one set: fills the screen, steered with two joysticks, W A S D or the arrow keys; the map at the top
 * shows where the visitor stands. Shown only while it is open: the 3D engine (walk3d.js) and the files of this set are
 * loaded then and given back when it closes.
 */
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { ArrowLeft, ChevronUp, Maximize, Minimize } from "lucide-react";
import { filmInfo, isSmall, mapUrl, stillUrl, walkFiles, type Place, type TourSet } from "@/lib/tour3d";
import type { Walk3D, WalkCam, WalkRoom } from "./walk3d.js";
import w from "./walk.module.css";

const FT = 0.3048;
const KEYS = new Set(["KeyW", "KeyA", "KeyS", "KeyD", "KeyQ", "KeyE", "KeyR", "KeyF", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "PageUp", "PageDown", "ShiftLeft", "ShiftRight"]);
const TROUBLE = {
  old: "This browser cannot show the free walk. Please try it in a current Chrome, Edge, Safari or Firefox.",
  net: "The rooms could not be loaded. Please check the connection and try again.",
  lost: "The browser stopped the picture. Please start again.",
};

const onFullScreen = (f: () => void) => {
  document.addEventListener("fullscreenchange", f);
  return () => document.removeEventListener("fullscreenchange", f);
};

export default function FreeWalk({ set, onClose }: { set: TourSet; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const view = useRef<HTMLDivElement>(null);
  const bar = useRef<HTMLElement>(null);
  const walk = useRef<Walk3D | null>(null);

  const [phase, setPhase] = useState<"load" | "walk" | keyof typeof TROUBLE>("load");
  const [attempt, setAttempt] = useState(0);
  const [nearly, setNearly] = useState(false);
  const [scene, setScene] = useState<Walk3D["S"] | null>(null);
  const [here, setHere] = useState<Place>(["", ""]);
  const [big, setBig] = useState(false);
  const [hint, setHint] = useState(true);
  const canFill = useSyncExternalStore(onFullScreen, () => document.fullscreenEnabled, () => false);
  const filled = useSyncExternalStore(onFullScreen, () => !!document.fullscreenElement, () => false);

  // ---------------------------------------------------------------- the window over the page
  useEffect(() => {
    const d = dialog.current!;
    const opener = document.activeElement as HTMLElement | null;
    const scroll = document.body.style.overflow;
    if (!d.open) d.showModal();
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = scroll;
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      requestAnimationFrame(() => opener?.focus({ preventScroll: true }));
    };
  }, []);

  // ---------------------------------------------------------------- the little person on the map
  const plan = useRef<HTMLDivElement>(null);
  const me = useRef<SVGSVGElement>(null);
  const eye = useRef<SVGPathElement>(null);
  const left = useRef<SVGPathElement>(null);
  const right = useRef<SVGPathElement>(null);
  const step = useRef({ x: 0, y: 0, gait: 0 });
  /** Stands where the visitor is; the light cone shows the direction of the view. */
  const person = useCallback((c: WalkCam) => {
    const m = walk.current?.S?.map;
    if (!m || !plan.current || !me.current) return;
    const x = (((c.x / FT - m.x0) * m.k) / m.w) * plan.current.clientWidth;
    const y = (((-c.y / FT - m.y0) * m.k) / m.h) * plan.current.clientHeight;
    me.current.style.transform = `translate(${x}px, ${y}px)`;
    eye.current?.setAttribute("transform", `rotate(${c.h})`);
    const s = step.current;
    const d = Math.hypot(c.x - s.x, c.y - s.y);
    s.x = c.x;
    s.y = c.y;
    if (d > 0.5) return; // a jump to another room, not a step
    s.gait = d > 1e-4 ? s.gait + d * 5 : 0;
    const a = Math.sin(s.gait) * 4;
    left.current?.setAttribute("d", `M-4-20V${-1 - Math.max(0, a)}`);
    right.current?.setAttribute("d", `M4-20V${-1 - Math.max(0, -a)}`);
  }, []);

  // ---------------------------------------------------------------- loading and walking
  useEffect(() => {
    const stop = new AbortController();
    let mine: Walk3D | null = null;
    (async () => {
      try {
        const { Walk3D } = await import("./walk3d.js");
        if (stop.signal.aborted) return;
        mine = new Walk3D(view.current!, { ...walkFiles(set.key), small: isSmall(), speed: set.speed, signal: stop.signal });
        await mine.load((share) => {
          if (bar.current) bar.current.style.transform = `scaleX(${share})`;
          if (share >= 0.97) setNearly(true);
        });
      } catch (e) {
        if (stop.signal.aborted) return;
        console.error(e);
        mine?.destroy();
        setPhase(e instanceof Error && /webgl/i.test(e.message) ? "old" : "net");
        return;
      }
      const now = mine;
      walk.current = now;
      const name = (r: WalkRoom | null): Place | null => (r && set.walk[r.id]) || (set.between ? [set.between, ""] : null);
      now
        .on_("room", (r) => {
          const place = name(r);
          if (place) setHere(place);
        })
        .on_("move", person)
        // Phones take the picture away while another app is open and give it back afterwards: then the walk goes on where
        // it was. Only if nothing comes back (about 6 seconds in view) does the visitor have to start again.
        .on_("lost", () => {
          let n = 0;
          const wait = () => {
            if (walk.current !== now || !now.dead) return;
            if (++n <= 360) return void requestAnimationFrame(wait);
            walk.current = null;
            now.destroy();
            setPhase("lost");
          };
          wait();
        });
      setScene(now.S);
      setPhase("walk");
      now.room = -2; // tell the listeners where the walk begins
      now.where();
      now.start();
    })();
    return () => {
      stop.abort();
      walk.current = null;
      mine?.destroy();
    };
  }, [set, attempt, person]);

  const again = () => {
    setNearly(false);
    setScene(null);
    setBig(false);
    setPhase("load");
    setAttempt((n) => n + 1);
  };

  // The map and the picture follow the size of the window.
  useEffect(() => {
    const look = new ResizeObserver(() => {
      const now = walk.current;
      if (!now?.gl) return;
      now.size();
      now.dirty = true;
      person(now.cam);
    });
    look.observe(stage.current!);
    return () => look.disconnect();
  }, [person]);
  useEffect(() => {
    if (walk.current && scene) person(walk.current.cam);
  }, [big, scene, person]);

  // ---------------------------------------------------------------- keyboard
  const moved = useCallback(() => setHint(false), []);
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (!walk.current || e.ctrlKey || e.metaKey || e.altKey || !KEYS.has(e.code)) return;
      e.preventDefault();
      walk.current.keys.add(e.code);
      if (!e.code.startsWith("Shift")) moved();
    };
    const up = (e: KeyboardEvent) => walk.current?.keys.delete(e.code);
    const none = () => walk.current?.keys.clear();
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    window.addEventListener("blur", none);
    document.addEventListener("visibilitychange", none);
    return () => {
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
      window.removeEventListener("blur", none);
      document.removeEventListener("visibilitychange", none);
    };
  }, [moved]);

  // ---------------------------------------------------------------- the picture itself can be dragged
  const drag = useRef<{ id: number; x: number; y: number } | null>(null);
  const grab = (e: React.PointerEvent<HTMLDivElement>) => {
    if (drag.current) return;
    drag.current = { id: e.pointerId, x: e.clientX, y: e.clientY };
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  const pull = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = drag.current;
    const now = walk.current;
    if (!now || d?.id !== e.pointerId) return;
    const box = e.currentTarget;
    const k = (e.pointerType === "touch" ? 130 : 105) / Math.min(box.clientWidth, box.clientHeight * 1.6);
    now.cam.h -= (e.clientX - d.x) * k;
    now.cam.p = Math.min(70, Math.max(-70, now.cam.p + (e.clientY - d.y) * k));
    now.dirty = true;
    d.x = e.clientX;
    d.y = e.clientY;
  };
  const drop = (e: React.PointerEvent<HTMLDivElement>) => {
    if (drag.current?.id === e.pointerId) drag.current = null;
  };

  // ---------------------------------------------------------------- map
  /** Jump to a room from the large map: to the place where one sees most of it. */
  const go = (r: WalkRoom) => {
    const now = walk.current;
    setBig(false);
    if (!now) return;
    const [x, y, h, p] = r.stand ?? [r.x + r.w / 2, r.y + r.h / 2, now.cam.h, -4];
    const spot = now.free(x * FT, -y * FT, 4);
    if (spot) now.place(spot[0], spot[1], h, p);
  };
  // A room can consist of several rectangles: its name stands on the largest.
  const rooms = Object.keys(set.walk).flatMap((id) => {
    const parts = scene?.rooms.filter((r) => r.id === id) ?? [];
    return parts.length ? [parts.reduce((a, b) => (b.w * b.h > a.w * a.h ? b : a))] : [];
  });
  const roomButton = (r: WalkRoom, style?: React.CSSProperties) => (
    <button key={r.id} type="button" style={style} onClick={() => go(r)}>
      {set.walk[r.id][0]}
      {set.walk[r.id][1] && <small>{set.walk[r.id][1]}</small>}
    </button>
  );
  const m = scene?.map;

  const fill = () => {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    else stage.current?.requestFullscreen().catch(() => {});
  };
  const walking = phase === "walk";

  return (
    <dialog
      ref={dialog}
      className={w.dialog}
      aria-label={`${set.name}: free walk`}
      onCancel={(e) => {
        e.preventDefault(); // Escape: first the large map, then the walk
        if (big) setBig(false);
        else onClose();
      }}
      onClose={onClose}
    >
      <div ref={stage} className={w.stage}>
        {/* walk3d.js puts its picture into this box. */}
        <div ref={view} className={w.view} onPointerDown={grab} onPointerMove={pull} onPointerUp={drop} onPointerCancel={drop} />

        {!walking && (
          <div className={w.start}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img className={w.still} src={stillUrl(set.key, filmInfo(set.key).ids[0])} alt="" />
            <div className={w.intro}>
              <h2>{set.title}</h2>
              {phase === "load" ? (
                <div className={w.load}>
                  <p role="status">{nearly ? "Getting the rooms ready" : "Loading the rooms"}</p>
                  <div className={w.bar}>
                    <i key={attempt} ref={bar} />
                  </div>
                </div>
              ) : (
                <div className={w.load}>
                  <p role="alert">{TROUBLE[phase]}</p>
                  {phase !== "old" && (
                    <button type="button" className={w.again} onClick={again}>
                      Try again
                    </button>
                  )}
                </div>
              )}
              <p className={`${w.how} ${w.keys}`}>
                <span>
                  <kbd>W</kbd>
                  <kbd>A</kbd>
                  <kbd>S</kbd>
                  <kbd>D</kbd> or <kbd>↑</kbd>
                  <kbd>↓</kbd> walk
                </span>
                <span>
                  <kbd>←</kbd>
                  <kbd>→</kbd> turn
                </span>
                <span>Drag the picture to look up and down</span>
              </p>
              <p className={`${w.how} ${w.touch}`}>Left button walks, right button looks around.</p>
              <p className={w.note}>{set.note}</p>
            </div>
          </div>
        )}

        <div className={w.top}>
          <button type="button" className={w.round} aria-label="End the walk" onClick={onClose}>
            <ArrowLeft size={22} aria-hidden="true" />
          </button>
          {walking && (
            <div>
              <p className={w.where} aria-live="polite">
                <b>{here[0]}</b>
                <span>{here[1]}</span>
              </p>
              <p className={w.tag}>Artist&apos;s impression</p>
            </div>
          )}
        </div>

        {walking && m && (
          <>
            <div className={w.corner}>
              <div className={`${w.map} ${big ? w.mapBig : ""}`} style={{ "--wh": m.w / m.h } as React.CSSProperties}>
                <div ref={plan} className={w.plan}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={mapUrl(set.key)} alt="" width={m.w} height={m.h} draggable={false} onLoad={() => walk.current && person(walk.current.cam)} />
                  {big && (
                    <div className={w.labels}>
                      {rooms.map((r) => {
                        const [x, y] = r.at ?? [r.x + r.w / 2, r.y + r.h / 2];
                        return roomButton(r, { left: `${(((x - m.x0) * m.k) / m.w) * 100}%`, top: `${(((y - m.y0) * m.k) / m.h) * 100}%` });
                      })}
                    </div>
                  )}
                  <svg ref={me} className={w.me} viewBox="-60 -60 120 120" aria-hidden="true">
                    <defs>
                      <radialGradient id="walk-beam" cx="0" cy="0" r="58" gradientUnits="userSpaceOnUse">
                        <stop offset=".1" stopColor="#ffe3a0" stopOpacity=".95" />
                        <stop offset="1" stopColor="#ffd778" stopOpacity="0" />
                      </radialGradient>
                    </defs>
                    <path ref={eye} d="M0 0-37-45A58 58 0 0 1 37-45Z" fill="url(#walk-beam)" />
                    <ellipse className={w.shade} cy="1" rx="12" ry="5" />
                    <g className={w.edge}>
                      <path d="M-4-20-4-1M4-20 4-1M-10-33-11-18M10-33 11-18" />
                      <path d="M-9-35Q0-40 9-35L8-15-8-15Z" />
                      <circle cy="-45" r="7" />
                    </g>
                    <g>
                      <path ref={left} className={w.leg} d="M-4-20V-1" />
                      <path ref={right} className={w.leg} d="M4-20V-1" />
                      <path className={w.arm} d="M-10-33-11-18M10-33 11-18" />
                      <path className={w.coat} d="M-9-35Q0-40 9-35L8-15-8-15Z" />
                      <circle className={w.headDot} cy="-45" r="7" />
                    </g>
                  </svg>
                </div>
                {big && <div className={w.list}>{rooms.map((r) => roomButton(r))}</div>}
                <button type="button" className={w.grow} aria-expanded={big} aria-label={big ? "Close the map" : "Open the map"} onClick={() => setBig(!big)} />
              </div>
              {canFill && (
                <button type="button" className={w.round} aria-label={filled ? "Leave full screen" : "Full screen"} onClick={fill}>
                  {filled ? <Minimize size={20} aria-hidden="true" /> : <Maximize size={20} aria-hidden="true" />}
                </button>
              )}
            </div>

            <Pad
              side="left"
              label="Walk"
              arrows={["Forward", "Back", "Step left", "Step right"]}
              onPush={(x, y) => {
                if (walk.current) walk.current.move = { s: x, f: y };
                if (x || y) moved();
              }}
            />
            <Pad
              side="right"
              label="Look"
              arrows={["Look up", "Look down", "Look left", "Look right"]}
              onPush={(x, y) => {
                if (walk.current) walk.current.look = { x, y };
                if (x || y) moved();
              }}
            />
            <p className={`${w.hint} ${hint ? "" : w.hintGone}`}>
              <span>
                <kbd>W</kbd>
                <kbd>A</kbd>
                <kbd>S</kbd>
                <kbd>D</kbd> walk
              </span>
              <span>
                <kbd>↑</kbd>
                <kbd>↓</kbd> walk
              </span>
              <span>
                <kbd>←</kbd>
                <kbd>→</kbd> turn
              </span>
              <span>Drag to look</span>
            </p>
          </>
        )}
      </div>
    </dialog>
  );
}

/** Up, down, left, right. */
const WAYS = [
  [0, 1],
  [0, -1],
  [-1, 0],
  [1, 0],
] as const;

/** Joystick: drag the knob, or press an arrow. With the keyboard the arrows are buttons. */
function Pad({ side, label, arrows, onPush }: { side: "left" | "right"; label: string; arrows: readonly string[]; onPush: (x: number, y: number) => void }) {
  const finger = useRef<number | null>(null);
  const [[x, y], setAt] = useState<readonly [number, number]>([0, 0]);
  const put = (nx: number, ny: number) => {
    setAt([nx, ny]);
    onPush(nx, ny);
  };
  const follow = (e: React.PointerEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const reach = r.width / 2 - 26;
    let nx = (e.clientX - r.left - r.width / 2) / reach;
    let ny = -(e.clientY - r.top - r.height / 2) / reach;
    const far = Math.hypot(nx, ny);
    if (far < 0.12) return put(0, 0);
    if (far > 1) {
      nx /= far;
      ny /= far;
    }
    // Almost straight is meant straight.
    if (Math.abs(nx) < 0.22 * Math.abs(ny)) nx = 0;
    if (Math.abs(ny) < 0.22 * Math.abs(nx)) ny = 0;
    put(nx, ny);
  };
  const release = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.pointerId !== finger.current) return;
    finger.current = null;
    put(0, 0);
  };
  return (
    <div
      className={`${w.pad} ${side === "left" ? w.padLeft : w.padRight} ${x || y ? w.padOn : ""}`}
      role="group"
      aria-label={label === "Look" ? "Look around" : label}
      onPointerDown={(e) => {
        if (finger.current !== null) return;
        finger.current = e.pointerId;
        e.currentTarget.setPointerCapture(e.pointerId);
        e.preventDefault();
        follow(e);
      }}
      onPointerMove={(e) => {
        if (e.pointerId === finger.current) follow(e);
      }}
      onPointerUp={release}
      onPointerCancel={release}
      onLostPointerCapture={release}
      onContextMenu={(e) => e.preventDefault()}
    >
      {WAYS.map(([u, v], i) => (
        <button
          key={arrows[i]}
          type="button"
          aria-label={arrows[i]}
          className={u * x + v * y > 0.35 ? w.arrowOn : undefined}
          onKeyDown={(e) => {
            if (e.code !== "Enter" && e.code !== "Space") return;
            e.preventDefault();
            put(u, v);
          }}
          onKeyUp={() => finger.current === null && put(0, 0)}
          onBlur={() => finger.current === null && put(0, 0)}
        >
          <ChevronUp size={22} aria-hidden="true" />
        </button>
      ))}
      <i style={{ "--x": x, "--y": -y } as React.CSSProperties}>{label}</i>
    </div>
  );
}

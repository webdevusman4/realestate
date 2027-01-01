"use client";

/**
 * Top of the 3D tour page: which apartment (or the rooftop), and every way to look at it: the film with its room
 * buttons, the free walk and the 3D view. tour-player.js plays the film; only the set that is open is loaded, and a clip
 * only when the visitor points at its button or presses it.
 */
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowRight, Box, ChevronRight, Footprints, Maximize, Minimize, Pause, Play, Square } from "lucide-react";
import TourButton from "@/components/TourButton";
import { TT } from "@/lib/site";
import { SETS, SET_KEYS, filmInfo, filmUrl, isSmall, setOfPath, stillUrl, tourPath, walkMegabytes, type SetKey } from "@/lib/tour3d";
import FreeWalk from "./FreeWalk";
import { clipSize, createTour, wantsStill, type TourState } from "./tour-player.js";
import s from "@/components/site.module.css";
import t from "./tour3d.module.css";

const START: TourState = { stage: 0, here: true, touring: false, paused: false, busy: false, poster: 0 };
const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.round(seconds % 60)).padStart(2, "0")}`;
const walkingTo = (name: string) => `Walking to ${/^Bedroom \d/.test(name) ? "" : "the "}${name[0].toLowerCase()}${name.slice(1)}`;

/** Something only the browser knows: false in the page's HTML, the real answer once the page runs. */
const never = () => () => {};
const no = () => false;
const useBrowser = (ask: () => boolean) => useSyncExternalStore(never, ask, no);

const onFullScreen = (f: () => void) => {
  document.addEventListener("fullscreenchange", f);
  return () => document.removeEventListener("fullscreenchange", f);
};

export default function Tour3D() {
  const key = setOfPath(usePathname());
  const set = SETS[key];
  const { ids, seconds } = filmInfo(key);
  const stillsOnly = useBrowser(wantsStill);
  const small = useBrowser(isSmall);
  const canFill = useBrowser(() => document.fullscreenEnabled);
  const filled = useSyncExternalStore(onFullScreen, () => !!document.fullscreenElement, no);

  // ---------------------------------------------------------------- film
  const frame = useRef<HTMLDivElement>(null);
  const screenBox = useRef<HTMLDivElement>(null);
  const player = useRef<ReturnType<typeof createTour> | null>(null);
  const [seen, setSeen] = useState<{ key: SetKey; film: TourState }>({ key, film: START });
  const film = seen.key === key ? seen.film : START;

  useEffect(() => {
    const info = filmInfo(key);
    const p = createTour({
      frame: frame.current!,
      ids: info.ids,
      stops: info.stops,
      src: (clip) => filmUrl(key, clip, clipSize()),
      onChange: (state) => setSeen({ key, film: state }),
      still: stillsOnly,
    });
    player.current = p;
    // The still picture first; the first loop as soon as it is there.
    let gone = false;
    const still = frame.current!.querySelector("img")!;
    still
      .decode()
      .catch(() => {})
      .then(() => gone || p.start());
    return () => {
      gone = true;
      p.destroy();
      player.current = null;
    };
  }, [key, stillsOnly]);

  const preload = (i: number) => player.current?.preload(i);
  /** From the pictures further down: back up to the film, which walks there. */
  const show = (i: number) => {
    screenBox.current?.scrollIntoView({ block: "center" });
    player.current?.go(i);
  };
  const fill = async () => {
    if (document.fullscreenElement) return document.exitFullscreen();
    try {
      await screenBox.current?.requestFullscreen();
      const turn = screen.orientation as ScreenOrientation & { lock?: (to: string) => Promise<void> };
      if (small) await turn.lock?.("landscape");
    } catch {
      /* not every phone can turn the picture; it is full screen all the same */
    }
  };

  // ---------------------------------------------------------------- free walk and 3D view: the film rests meanwhile
  const [covered, setCovered] = useState(false);
  useEffect(() => {
    const p = player.current;
    if (!covered || !p || p.state().paused) return;
    p.setPaused(true);
    return () => p.setPaused(false);
  }, [covered]);

  // The walk has its own entry in the history, so the back button of a phone ends the walk and not the visit.
  const [walking, setWalking] = useState(false);
  const leaving = useRef(false);
  const openWalk = () => {
    window.history.pushState(null, "", window.location.href);
    leaving.current = false;
    setWalking(true);
    setCovered(true);
  };
  const closeWalk = useCallback(() => {
    if (leaving.current) return;
    leaving.current = true;
    window.history.back();
  }, []);
  useEffect(() => {
    if (!walking) return;
    const back = () => {
      setWalking(false);
      setCovered(false);
    };
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, [walking]);

  const [name, info] = set.film[ids[film.stage]];
  return (
    <>
      <section className={`${s.pageHero} ${s.pageHeroTower} ${t.hero}`} aria-labelledby="tour-title">
        <div className={t.heroIn}>
          <div className={t.desk}>
            <nav aria-label="Breadcrumb" className={`${s.crumbs} ${t.crumbs}`}>
              <ol>
                <li>
                  <Link href={TT}>Home</Link>
                  <ChevronRight size={14} aria-hidden="true" />
                </li>
                <li>
                  <Link href={`${TT}/apartments`}>Apartments</Link>
                  <ChevronRight size={14} aria-hidden="true" />
                </li>
                <li>
                  <span aria-current="page">3D tour</span>
                </li>
              </ol>
            </nav>
            <h1 id="tour-title" className={t.title}>
              Walk through Ali&apos;s Twin Tower.
            </h1>

            <nav className={t.sets} aria-label="What to visit">
              {SET_KEYS.map((k) => (
                <Link key={k} href={tourPath(k)} replace scroll={false} aria-current={k === key ? "page" : undefined}>
                  {SETS[k].name}
                </Link>
              ))}
            </nav>
            <p className={t.about}>{set.about}</p>

            <div className={t.ways} role="group" aria-label={`Ways to see ${set.name}`}>
              {!stillsOnly && (
                <button type="button" className={`${t.way} ${t.wayGold}`} aria-pressed={film.touring} onClick={() => player.current?.tour()}>
                  {film.touring ? <Square size={20} aria-hidden="true" /> : <Play size={22} aria-hidden="true" />}
                  <span>
                    <b>{film.touring ? "Stop the tour" : "Full tour"}</b>
                    <small>
                      <span>Film through every {key === "rooftop" ? "corner" : "room"}, </span>
                      {clock(seconds)}
                    </small>
                  </span>
                </button>
              )}
              <button type="button" className={t.way} aria-haspopup="dialog" onClick={openWalk}>
                <Footprints size={22} aria-hidden="true" />
                <span>
                  <b>Walk yourself</b>
                  <small>
                    <span>Go where you like, </span>
                    {walkMegabytes(key, small)} MB
                  </small>
                </span>
              </button>
              {set.view && (
                <TourButton type={set.view} label={set.name} className={t.way} onOpenChange={setCovered}>
                  <Box size={22} aria-hidden="true" />
                  <span>
                    <b>3D view</b>
                    <small>
                      <span>From above, and </span>360°<span> in the rooms</span>
                    </small>
                  </span>
                </TourButton>
              )}
            </div>
          </div>

          <div className={t.show}>
            <div ref={screenBox} className={t.screen} role="group" aria-label={`${set.name}, film`}>
              {/* The player puts the videos into this box, on top of the still picture. */}
              <div ref={frame} className={t.frame}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={stillUrl(key, ids[film.poster])} alt={`${set.name}, furnished: ${set.film[ids[film.poster]][0]}`} width={1600} height={900} fetchPriority="high" />
              </div>
              <div className={`${t.busy} ${film.busy ? t.busyOn : ""}`} />
              <p className={t.tag}>Artist&apos;s impression</p>
              <div className={t.foot}>
                <p className={t.where} aria-live="polite">
                  <b>{film.here ? name : walkingTo(name)}</b>
                  <span>{film.here ? info : ""}</span>
                </p>
                {!stillsOnly && (
                  <button type="button" className={t.round} aria-label={film.paused ? "Play" : "Pause"} onClick={() => player.current?.setPaused(!film.paused)}>
                    {film.paused ? <Play size={20} aria-hidden="true" /> : <Pause size={20} aria-hidden="true" />}
                  </button>
                )}
                {canFill && (
                  <button type="button" className={t.round} aria-label={filled ? "Leave full screen" : "Full screen"} onClick={fill}>
                    {filled ? <Minimize size={20} aria-hidden="true" /> : <Maximize size={20} aria-hidden="true" />}
                  </button>
                )}
              </div>
            </div>
            <div className={t.rooms} role="group" aria-label={key === "rooftop" ? "Places" : "Rooms"} style={{ "--n": ids.length, "--m": ids.length > 5 ? 3 : ids.length } as React.CSSProperties}>
              {ids.map((id, i) => (
                <button key={id} type="button" aria-pressed={i === film.stage} onClick={() => player.current?.go(i)} onPointerEnter={() => preload(i)} onFocus={() => preload(i)}>
                  <b>{set.film[id][0]}</b>
                  <small>{set.film[id][1]}</small>
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className={`${s.sec} ${t.pictures}`} aria-labelledby="pictures-title">
        <div className={s.wrap}>
          <div className={s.secHead}>
            <div>
              <p className={s.eyebrow}>
                {set.name} · {set.short}
              </p>
              <h2 id="pictures-title" className={s.h2}>
                {key === "rooftop" ? "The rooftop, place by place." : "Every room, furnished."}
              </h2>
            </div>
            <div>
              <p className={s.body}>{set.about} Press a picture and the film walks there.</p>
              <Link className={`${s.textLink} ${t.plan}`} href={key === "rooftop" ? `${TT}/lifestyle` : `${TT}/apartments/${key}`}>
                {key === "rooftop" ? "Lifestyle and features" : "Floor plan & payment plan"}
                <ArrowRight size={18} aria-hidden="true" />
              </Link>
            </div>
          </div>
          <ul className={t.grid}>
            {ids.map((id, i) => (
              <li key={`${key}-${id}`}>
                <button type="button" className={t.card} onClick={() => show(i)}>
                  <span className={t.cardPic}>
                    <Image src={stillUrl(key, id)} alt="" fill sizes="(max-width: 640px) 82vw, (max-width: 999px) 50vw, 384px" quality={60} />
                    <i aria-hidden="true">
                      <Play size={18} />
                    </i>
                  </span>
                  <b>{set.film[id][0]}</b>
                  <small>{set.film[id][1]}</small>
                </button>
              </li>
            ))}
          </ul>
          <p className={t.note}>{set.note}</p>
        </div>
      </section>

      {walking && <FreeWalk set={set} onClose={closeWalk} />}
    </>
  );
}

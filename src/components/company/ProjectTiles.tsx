"use client";

import { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { IMAGE_MAP, PROJECT_FILTERS, PROJECTS, TYPE_FILTERS, projectHref, type Project } from "@/lib/company";
import s from "@/components/site.module.css";
import c from "./company.module.css";

type Status = (typeof PROJECT_FILTERS)[number];
type Kind = (typeof TYPE_FILTERS)[number];

/** One photo tile: picture, status and type, name, location and size. Twin Tower style. */
function Tile({ p, i, big }: { p: Project; i: number; big: boolean }) {
  const img = IMAGE_MAP[p.slug];
  const src = (big ? img?.banner : img?.card) ?? p.image;
  const pos = (big ? img?.bannerPos : img?.cardPos) ?? p.pos ?? "50% 50%";
  return (
    <li className={s.project} style={{ ["--i" as string]: i }}>
      <Link href={projectHref(p)} aria-label={`${p.name}: ${p.status}, ${p.type.toLowerCase()}`}>
        <Image
          src={src}
          alt={img?.cardAlt ?? p.alt}
          fill
          sizes={big ? "(max-width: 900px) 100vw, 66vw" : "(max-width: 640px) 100vw, (max-width: 900px) 50vw, 33vw"}
          style={{ objectFit: "cover", objectPosition: big ? "70% 45%" : pos }}
        />
        <div className={s.projectInfo}>
          <span className={`${s.projectType} ${p.status === "Now booking" ? s.projectOngoing : ""}`}>
            {p.status} · {p.type}
          </span>
          <h3>{p.name}</h3>
          <p>
            {p.location} · {p.size}
          </p>
        </div>
        <span className={s.cardSample}>{p.sample ? "Sample details" : img?.isArtistImpression ? "Artist impression" : "Representative image"}</span>
      </Link>
    </li>
  );
}

/**
 * Every project as photo tiles, with status and type filters. "All" gives the first project (Ali's Twin Tower)
 * the large featured tile, like the Twin Tower site's feature grid. Pass `only` for a fixed list without filters.
 */
export default function ProjectTiles({ dark = true, filters = true, only }: { dark?: boolean; filters?: boolean; only?: string[] }) {
  const [status, setStatus] = useState<Status>("All");
  const [kind, setKind] = useState<Kind>("All types");
  const base = only ? PROJECTS.filter((p) => only.includes(p.slug)) : PROJECTS;
  const list = base.filter((p) => (status === "All" || p.status === status) && (kind === "All types" || p.type === kind));
  const featured = !only && status === "All" && kind === "All types";

  return (
    <div>
      {filters && (
        <div className={`${c.filterBar}`} style={{ marginBottom: 28 }}>
          <div className={`${s.filters} ${dark ? "" : s.filtersLight}`} role="group" aria-label="Filter projects by status">
            {PROJECT_FILTERS.map((f) => (
              <button key={f} type="button" aria-pressed={status === f} onClick={() => setStatus(f)}>
                {f}
              </button>
            ))}
          </div>
          <div className={`${s.filters} ${dark ? "" : s.filtersLight}`} role="group" aria-label="Filter projects by type">
            {TYPE_FILTERS.map((f) => (
              <button key={f} type="button" aria-pressed={kind === f} onClick={() => setKind(f)}>
                {f}
              </button>
            ))}
          </div>
          <p className={s.srOnly} role="status">
            {list.length} {list.length === 1 ? "project" : "projects"} shown
          </p>
        </div>
      )}
      {list.length === 0 ? (
        <p className={c.empty}>No projects match these filters. Choose &quot;All&quot; to see every project.</p>
      ) : (
        <ul className={`${s.projects} ${featured ? s.projectsAll : ""}`} key={`${status}-${kind}`}>
          {list.map((p, i) => (
            <Tile key={p.slug} p={p} i={i} big={featured && i === 0} />
          ))}
        </ul>
      )}
      {list.some((p) => p.sample) && (
        <p className={`${c.tilesNote} ${dark ? "" : c.tilesNoteLight}`}>
          Tiles marked &quot;Sample details&quot; use placeholder facts and representative photos until the company confirms them.
        </p>
      )}
    </div>
  );
}

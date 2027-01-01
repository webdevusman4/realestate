import fs from "node:fs";
import path from "node:path";
import Image from "next/image";
import Link from "next/link";
import TourButton from "./TourButton";
import {
  ArrowRight,
  Armchair,
  Baby,
  Bath,
  BedDouble,
  CarFront,
  Cctv,
  ChevronRight,
  CookingPot,
  Footprints,
  Landmark,
  MapPin,
  Phone,
  ShieldCheck,
  Sofa,
  Building2,
  ArrowUpDown,
  Zap,
} from "lucide-react";
import { AMENITIES, APARTMENTS, EXTRA_CHARGES, LIFESTYLE, PAYMENT_NOTES, TOWER_FAQ, TOWER_OFFICE, TT, TWIN_TOWER, rs, waLink, type Apartment } from "@/lib/site";
import { PLANS, ROOM_PHOTOS, roomKind, type RoomKind } from "@/lib/plans";
import { tourPath } from "@/lib/tour3d";
import { WhatsAppLogo } from "./icons";
import s from "./site.module.css";

/** Ways to see one apartment type furnished: the 3D view from above and its part of the 3D tour page (film and free walk). */
export function TourActions({ apt }: { apt: Apartment }) {
  return (
    <div className={s.tourAct}>
      <TourButton type={apt.slug.slice(-1) as "a" | "b" | "c"} label={apt.type} />
      <Link className={`${s.btn} ${s.btnGhostDark}`} href={tourPath(apt.slug)}>
        <Footprints size={18} aria-hidden="true" />
        Walk through
      </Link>
    </div>
  );
}

/** Dark banner at the top of every inner page, with breadcrumbs. */
export function PageHero({
  eyebrow,
  title,
  text,
  crumbs,
  variant,
  image,
  imagePos = "50% 50%",
  className,
  children,
}: {
  eyebrow: string;
  title: React.ReactNode;
  text?: string;
  crumbs: { label: string; href?: string }[];
  variant?: "tower";
  /** Photo behind the banner (a navy or ink veil keeps the text readable). */
  image?: string;
  imagePos?: string;
  /** Extra class for the banner (the company site makes photo banners full screen on phones). */
  className?: string;
  /** Buttons under the text. */
  children?: React.ReactNode;
}) {
  return (
    <section className={`${s.pageHero} ${variant === "tower" ? s.pageHeroTower : ""} ${image ? s.pageHeroImg : ""}${className ? ` ${className}` : ""}`}>
      {image && (
        <div className={s.pageHeroBg} aria-hidden="true">
          <Image src={image} alt="" fill priority sizes="100vw" style={{ objectFit: "cover", objectPosition: imagePos }} />
        </div>
      )}
      <div className={`${s.wrap} ${s.pageHeroIn}`}>
        <nav aria-label="Breadcrumb" className={s.crumbs}>
          <ol>
            {crumbs.map((c, i) => (
              <li key={c.label}>
                {c.href ? <Link href={c.href}>{c.label}</Link> : <span aria-current="page">{c.label}</span>}
                {i < crumbs.length - 1 && <ChevronRight size={14} aria-hidden="true" />}
              </li>
            ))}
          </ol>
        </nav>
        <p className={`${s.eyebrow} ${s.eyebrowDark}`}>{eyebrow}</p>
        <h1 className={s.pageTitle}>{title}</h1>
        {text && <p className={s.lead}>{text}</p>}
        {children && <div className={s.ctaRow}>{children}</div>}
      </div>
    </section>
  );
}

/** Company-site teaser for the Twin Tower project. Details live on the project site (TT). */
export function ProjectTeaser() {
  return (
    <section className={`${s.sec} ${s.secTower}`} aria-labelledby="tt-title">
      <div className={`${s.wrap} ${s.ttGrid}`}>
        <div className={s.ttCopy} data-r>
          <p className={`${s.eyebrow} ${s.eyebrowDark}`}>Our current project</p>
          <h2 id="tt-title" className={s.ttTitle}>
            {TWIN_TOWER.name}
          </h2>
          <p className={s.ttTag}>{TWIN_TOWER.tagline}</p>
          <p className={s.lead}>{TWIN_TOWER.summary}</p>
          <div className={s.ctaRow}>
            <Link className={`${s.btn} ${s.btnGold}`} href={TT}>
              Visit the project site
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
            <a className={`${s.btn} ${s.btnGhost}`} href={TOWER_OFFICE.phoneHref}>
              <Phone size={18} aria-hidden="true" />
              {TOWER_OFFICE.phone}
            </a>
          </div>
        </div>
        <Link href={TT} className={s.teaserLogo} data-r aria-label="Open the Ali's Twin Tower project site">
          <Image src="/brand/twin-tower/logo-dark.png" alt="Ali's Twin Tower" width={1513} height={1178} sizes="(max-width: 900px) 70vw, 34vw" />
        </Link>
      </div>
    </section>
  );
}

/** Grid of the three apartment types. */
export function ApartmentCards() {
  return (
    <div className={s.aptGrid}>
      {APARTMENTS.map((a, i) => (
        <article key={a.slug} className={s.apt} data-r>
          <Link href={`${TT}/apartments/${a.slug}`} className={s.aptPlan} aria-label={`${a.type} floor plan`}>
            <Image src={PLANS[a.slug].image} alt={a.planAlt} fill sizes="(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw" style={{ objectFit: "contain" }} />
            <span className={s.aptNo}>{String(i + 1).padStart(2, "0")}</span>
          </Link>
          <div className={s.aptBody}>
            <p className={s.aptRooms}>{a.rooms} rooms</p>
            <h3>{a.type}</h3>
            <p>{a.headline}</p>
            <ul className={s.aptMeta}>
              <li>
                <BedDouble size={16} aria-hidden="true" /> {a.beds} bedroom{a.beds > 1 ? "s" : ""}
              </li>
              <li>
                <Bath size={16} aria-hidden="true" /> {a.baths} bath{a.baths > 1 ? "s" : ""}
              </li>
            </ul>
            <div className={s.aptPrice}>
              <small>Total cost</small>
              <b>{rs(a.total)}</b>
            </div>
            <Link className={s.textLink} href={`${TT}/apartments/${a.slug}`}>
              Floor plan &amp; payment plan
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
            <TourActions apt={a} />
          </div>
        </article>
      ))}
    </div>
  );
}

/** Payment schedule table plus extra charges and the important notes. */
export function PaymentSchedule({ apt, aside = true }: { apt: Apartment; aside?: boolean }) {
  return (
    <div className={aside ? s.pay : s.payOne}>
      <table className={s.payTable}>
        <caption className={s.srOnly}>{apt.type} payment schedule</caption>
        <thead>
          <tr>
            <th scope="col">Mode of payment</th>
            <th scope="col">Amount (Rs)</th>
          </tr>
        </thead>
        <tbody>
          {apt.schedule.map((r) => (
            <tr key={r.label}>
              <th scope="row">{r.label}</th>
              <td>{r.amount.toLocaleString("en-PK")}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">Cash payable</th>
            <td>{apt.cashPayable.toLocaleString("en-PK")}</td>
          </tr>
          <tr>
            <th scope="row">Expected loan</th>
            <td>{apt.loan.toLocaleString("en-PK")}</td>
          </tr>
          <tr className={s.payTotal}>
            <th scope="row">Total cost</th>
            <td>{apt.total.toLocaleString("en-PK")}</td>
          </tr>
        </tfoot>
      </table>

      {aside && <PaymentNotes />}
    </div>
  );
}

/** Extra charges and the important notes (same for every type). */
export function PaymentNotes() {
  return (
    <div className={s.payAside}>
        <div className={s.payBox}>
          <h3>Extra charges</h3>
          <ul>
            {EXTRA_CHARGES.map((c) => (
              <li key={c.label}>
                <span>{c.label}</span>
                <b>{rs(c.amount)}</b>
              </li>
            ))}
          </ul>
        </div>
        <div className={s.payBox}>
          <h3>Important notes</h3>
          <ol>
            {PAYMENT_NOTES.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ol>
        </div>
    </div>
  );
}

/** Call / WhatsApp prompt used under plans and prices. */
export function BookBand({ title, message = "Hello, I would like to visit Ali's Twin Tower." }: { title: string; message?: string }) {
  return (
    <div className={s.bookBand}>
      <div>
        <h3>{title}</h3>
        <p>Our team will explain the plan and the payment schedule and arrange a visit.</p>
      </div>
      <div className={s.ctaRow}>
        <a className={`${s.btn} ${s.btnGold}`} href={TOWER_OFFICE.phoneHref}>
          <Phone size={18} aria-hidden="true" />
          Call {TOWER_OFFICE.phone}
        </a>
        <a className={`${s.btn} ${s.btnGhost}`} href={waLink(TOWER_OFFICE.whatsappHref, message)} target="_blank" rel="noopener noreferrer">
          <WhatsAppLogo size={18} />
          WhatsApp
        </a>
      </div>
    </div>
  );
}


/** Room-by-room section: a photo for each room with its name and size, and the room as cut from the plan. */
export function RoomGallery({ apt }: { apt: Apartment }) {
  const plan = PLANS[apt.slug];
  const used: Partial<Record<RoomKind, number>> = {};
  return (
    <ul className={s.roomGrid}>
      {plan.rooms.map((r) => {
        const kind = roomKind(r.id);
        const n = used[kind] ?? 0;
        used[kind] = n + 1;
        const list = ROOM_PHOTOS[kind];
        const photo = list[n % list.length];
        return (
          <li key={r.id} className={s.roomCard} data-r>
            <div className={s.roomPhoto}>
              <Image src={photo} alt={`${r.name}: representative photo`} fill sizes="(max-width: 560px) 100vw, (max-width: 1080px) 50vw, 33vw" style={{ objectFit: "cover" }} />
              <span className={s.lifeNote}>Representative image</span>
            </div>
            <div className={s.roomText}>
              <div>
                <h3>{r.name}</h3>
                {(r.size || kind === "living") && <p>{r.size ?? "Open plan"}</p>}
              </div>
              <div className={s.roomPlanThumb} title="This room on the plan">
                <Image src={`/plans/${apt.slug}/${r.id}.jpg`} alt={`${r.name} on the ${apt.type} floor plan`} fill sizes="96px" style={{ objectFit: "contain" }} />
              </div>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

const AMENITY_ICONS = {
  masjid: Landmark,
  parking: CarFront,
  cctv: Cctv,
  security: ShieldCheck,
  lifts: ArrowUpDown,
  play: Baby,
  lobby: Building2,
  standby: Zap,
} as const;

/** Salient features: a photo card for each, with the icon and name on top. */
export function Amenities({ dark }: { dark?: boolean }) {
  const have = (n: string) => fs.existsSync(path.join(process.cwd(), "public", "amenities", `${n}.jpg`));
  return (
    <section className={`${s.sec} ${dark ? s.secDark : ""}`} aria-labelledby="amen-title">
      <div className={s.wrap}>
        <div className={s.secHead} data-r>
          <div>
            <p className={`${s.eyebrow} ${dark ? s.eyebrowDark : ""}`}>Salient features</p>
            <h2 id="amen-title" className={s.h2}>
              Everything a modern family needs.
            </h2>
          </div>
          <p className={s.body}>Safety, comfort and convenience, built into {TWIN_TOWER.name}. Images are representative.</p>
        </div>
        <ul className={s.amenGrid}>
          {AMENITIES.map((a) => {
            const Icon = AMENITY_ICONS[a.icon];
            const img = have(a.icon);
            return (
              <li key={a.title} className={`${s.amen} ${img ? s.amenPhoto : ""}`} data-r>
                {img && <Image src={`/amenities/${a.icon}.jpg`} alt="" fill sizes="(max-width: 560px) 100vw, (max-width: 1080px) 50vw, 25vw" style={{ objectFit: "cover" }} />}
                <span className={s.amenIcon}>
                  <Icon size={24} strokeWidth={1.7} aria-hidden="true" />
                </span>
                <b>{a.title}</b>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}

const LIFE_ICONS = { kitchen: CookingPot, washroom: Bath, bedroom: BedDouble, living: Sofa, drawing: Armchair } as const;

/** "Unmatched lifestyle" cards. A card shows its render if public/renders/<id>.jpg exists. */
export function Lifestyle() {
  const have = (id: string) => fs.existsSync(path.join(process.cwd(), "public", "renders", `${id}.jpg`));
  return (
    <ul className={s.lifeGrid}>
      {LIFESTYLE.map((l) => {
        const Icon = LIFE_ICONS[l.id];
        const img = have(l.id);
        return (
          <li key={l.id} className={s.life} data-r>
            <div className={s.lifePic}>
              {img ? (
                <Image src={`/renders/${l.id}.jpg`} alt={`${l.title}: representative image`} fill sizes="(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw" style={{ objectFit: "cover" }} />
              ) : (
                <Icon size={44} strokeWidth={1.3} aria-hidden="true" />
              )}
              {img && <span className={s.lifeNote}>Representative image</span>}
            </div>
            <div className={s.lifeText}>
              <h3>{l.title}</h3>
              <p>{l.text}</p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/** Site office address with map and call buttons. */
export function LocationCard() {
  return (
    <div className={s.locCard}>
      <span className={s.locIcon}>
        <MapPin size={26} strokeWidth={1.8} aria-hidden="true" />
      </span>
      <div className={s.locText}>
        <p className={`${s.eyebrow} ${s.eyebrowDark}`}>Site office</p>
        <h3>{TWIN_TOWER.name}</h3>
        <p>{TOWER_OFFICE.address}</p>
        <p>
          Mobile: <a href={TOWER_OFFICE.phoneHref}>{TOWER_OFFICE.phone}</a>
        </p>
      </div>
      <div className={s.ctaRow}>
        <a className={`${s.btn} ${s.btnGold}`} href={TOWER_OFFICE.mapsHref} target="_blank" rel="noopener noreferrer">
          <MapPin size={18} aria-hidden="true" />
          Open in Google Maps
        </a>
        <a className={`${s.btn} ${s.btnGhost}`} href={TOWER_OFFICE.phoneHref}>
          <Phone size={18} aria-hidden="true" />
          Call
        </a>
      </div>
    </div>
  );
}

/** "The project" story: text on the left, the building render on the right (if public/hero has one). */
export function ProjectStory() {
  const image = fs.existsSync(path.join(process.cwd(), "public", "hero", "twin-tower-hero-mobile.jpg"));
  const [lead, ...rest] = TWIN_TOWER.story;
  return (
    <section className={s.sec}>
      <div className={`${s.wrap} ${image ? s.storySplit : s.storyGrid}`}>
        <div className={s.storyCopy} data-r>
          <p className={s.eyebrow}>The project</p>
          <h2 className={s.h2}>A landmark in Scheme-33.</h2>
          <p className={s.storyLead}>{lead}</p>
          {rest.map((p) => (
            <p key={p} className={s.body}>
              {p}
            </p>
          ))}
          <ul className={s.uniq}>
            {["Scheme-33, Karachi", "3, 4 & 5 room apartments", "8 speedy lifts", "Showroom"].map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
        </div>
        {image && (
          <figure className={s.storyFig} data-r>
            <Image src="/hero/twin-tower-hero-mobile.jpg" alt="Ali's Twin Tower at dusk, artist impression" fill sizes="(max-width: 900px) 100vw, 40vw" quality={55} style={{ objectFit: "cover", objectPosition: "60% 40%" }} />
            <figcaption>Artist impression</figcaption>
          </figure>
        )}
      </div>
    </section>
  );
}

/** Frequently asked questions (plain <details>, no JavaScript needed). */
export function Faq() {
  return (
    <section className={`${s.sec} ${s.secTint}`} aria-labelledby="faq-title">
      <div className={`${s.wrap} ${s.faqGrid}`}>
        <div className={s.faqSide} data-r>
          <p className={s.eyebrow}>Questions</p>
          <h2 id="faq-title" className={s.h2}>
            Good to know before you visit.
          </h2>
          <p className={s.body}>Answers come from the project&apos;s official brochure and payment schedules. Still unsure? Call {TOWER_OFFICE.phone}.</p>
        </div>
        <div className={s.faqList} data-r>
          {TOWER_FAQ.map((f) => (
            <details key={f.q} className={s.faqItem}>
              <summary>{f.q}</summary>
              <p>{f.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

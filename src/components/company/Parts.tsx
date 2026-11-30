import Image from "next/image";
import Link from "next/link";
import { ArrowRight, ArrowUpRight, BadgeCheck, Building2, Check, Clock, Mail, MapPin, MessageCircleQuestion, Phone, ScrollText } from "lucide-react";
import { PageHero } from "@/components/PageParts";
import { SampleTag } from "@/components/Sections";
import { WhatsAppLogo } from "@/components/icons";
import {
  FACTS,
  FAQ,
  LEADERS,
  PAYMENT_BASICS,
  PAYMENT_COMPARE,
  SERVICES,
  SERVICE_V2,
  STORY,
  TIMELINE,
  UPDATES,
  VALUES_ACTIONS,
  WHY_US,
} from "@/lib/company";
import { APARTMENTS, SITE, TOWER_OFFICE, TT, rs, waLink } from "@/lib/site";
import { breadcrumbLd } from "@/lib/seo";
import s from "@/components/site.module.css";
import c from "./company.module.css";

const OFFICE = SITE.address.replace(/^Booking office:\s*/, "");

/** Small dashed tag on dummy (sample) details, so they are easy to spot and replace. */
export function Tag({ children = "Sample details", dark }: { children?: React.ReactNode; dark?: boolean }) {
  return dark ? <span className={c.tagDark}>{children}</span> : <SampleTag>{children}</SampleTag>;
}

/** Structured data script tag. */
export function JsonLd({ data }: { data: object }) {
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }} />;
}

/** Inner page banner: the Twin Tower banner layout in black and gold, with a photo, breadcrumbs and BreadcrumbList data. */
export function CompanyPageHero({
  path,
  eyebrow,
  title,
  text,
  crumbs,
  image,
  imagePos,
}: {
  path: string;
  eyebrow: string;
  title: React.ReactNode;
  text?: string;
  crumbs: { label: string; href?: string }[];
  image?: string;
  imagePos?: string;
}) {
  return (
    <>
      <PageHero eyebrow={eyebrow} title={title} text={text} crumbs={crumbs} image={image} imagePos={imagePos} className={image ? c.pageFull : undefined} />
      <JsonLd data={breadcrumbLd(crumbs, path)} />
    </>
  );
}

/** Section heading row: eyebrow and title on the left, a short text or links on the right. */
export function SecHead({
  eyebrow,
  title,
  dark,
  id,
  children,
}: {
  eyebrow: string;
  title: React.ReactNode;
  dark?: boolean;
  id?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className={s.secHead} data-r>
      <div>
        <p className={`${s.eyebrow} ${dark ? s.eyebrowDark : ""}`}>{eyebrow}</p>
        <h2 id={id} className={s.h2}>
          {title}
        </h2>
      </div>
      {children}
    </div>
  );
}

/* ------------------------------------------------------------------------------------------------
 * Home
 * ---------------------------------------------------------------------------------------------- */

/** Home hero: the Twin Tower hero layout (photo behind a black veil, floating facts card) with the company's message. */
export function CompanyHero() {
  const from = Math.min(...APARTMENTS.map((a) => a.total));
  return (
    <section className={`${s.tHero} ${s.tHeroImg}`}>
      <div className={c.stage}>
        <div className={c.heroBg} aria-hidden="true">
          <Image src="/photos/hero-crane-sunset.jpg" alt="" fill priority sizes="100vw" />
          <span className={c.heroNote}>Representative image</span>
        </div>
        <div className={s.wrap}>
          <div className={s.tHeroCopy}>
            <p className={`${s.eyebrow} ${s.eyebrowDark}`}>
              {SITE.tagline} · {SITE.area}
            </p>
            <h1 className={s.h1}>
              Building Karachi, <span className={s.goldText}>floor by floor.</span>
            </h1>
            <p className={`${s.lead} ${c.heroLead}`}>
              {SITE.name} builds commercial buildings and apartments, and sells them from its own booking office. Our newest project is open for booking now.
            </p>
            <div className={s.ctaRow}>
              <Link className={`${s.btn} ${s.btnGold}`} href="/projects">
                See our projects
                <ArrowRight size={18} aria-hidden="true" />
              </Link>
              <Link className={`${s.btn} ${s.btnGhost}`} href="/contact">
                Book a site visit
              </Link>
            </div>
            <p className={c.heroNow}>
              Now booking:
              <Link href={TT}>
                Ali&apos;s Twin Tower, apartments from {rs(from)}
                <ArrowRight size={16} aria-hidden="true" />
              </Link>
            </p>
          </div>
        </div>
      </div>
      <div className={`${s.wrap} ${s.tStatsWrap}`}>
        <div className={s.tStatsCard}>
          <dl className={s.stats}>
            {FACTS.map((f) => (
              <div key={f.label}>
                <dt>{f.label}</dt>
                <dd>{f.value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}

/** "The company" story: text on the left, the Twin Tower render in the framed figure on the right. */
export function CompanyStory() {
  const [lead, ...rest] = STORY;
  return (
    <section className={s.sec}>
      <div className={`${s.wrap} ${s.storySplit}`}>
        <div className={s.storyCopy} data-r>
          <p className={s.eyebrow}>The company</p>
          <h2 className={s.h2}>One company, from land to keys.</h2>
          <p className={s.storyLead}>{lead}</p>
          {rest.map((p) => (
            <p key={p} className={s.body}>
              {p}
            </p>
          ))}
          <p className={s.sampleNote}>
            <Tag>Sample wording</Tag> This story is placeholder text until the owners send their own.
          </p>
          <ul className={s.uniq}>
            {[`Registered ${SITE.registered}`, "ABAD member", "PEC registered", "Commercial & residential"].map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
          <Link className={s.textLink} href="/about">
            More about us
            <ArrowRight size={18} aria-hidden="true" />
          </Link>
        </div>
        <figure className={`${s.storyFig} ${c.fig}`} data-r>
          <Image
            src="/hero/twin-tower-featured.jpg"
            alt="Front of Ali's Twin Tower at dusk, artist impression"
            fill
            sizes="(max-width: 900px) 100vw, 40vw"
            style={{ objectFit: "cover", objectPosition: "50% 40%" }}
          />
          <figcaption>Ali&apos;s Twin Tower · Artist impression</figcaption>
        </figure>
      </div>
    </section>
  );
}

/** Four reasons to buy, as the Twin Tower "Highlights" cards. */
export function WhyUs() {
  return (
    <section className={`${s.sec} ${s.secTint}`}>
      <div className={s.wrap}>
        <SecHead eyebrow="Why buy from us" title="Four things you can check yourself.">
          <p className={s.body}>Each point can be checked on the project site or at the booking office before you pay anything.</p>
        </SecHead>
        <ul className={s.ttFeatures}>
          {WHY_US.map((w) => (
            <li key={w.title} data-r>
              <span className={s.checkIcon}>
                <Check size={16} strokeWidth={2.8} aria-hidden="true" />
              </span>
              <h3>{w.title}</h3>
              <p>{w.text}</p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Ali's Twin Tower payment plan cards (real figures), linking to the full schedules. */
export function TowerPlans({ compareLink = true }: { compareLink?: boolean }) {
  return (
    <section className={`${s.sec} ${s.secTint}`}>
      <div className={s.wrap}>
        <SecHead eyebrow="Payment plans" title="Easy to plan. Easy to pay.">
          <div className={c.headLinks}>
            <p className={s.body}>
              Ali&apos;s Twin Tower: book with a small amount, pay in 60 monthly instalments and use a bank loan for the rest. 10% off when you pay in full at booking.
            </p>
          </div>
        </SecHead>
        <ul className={s.snapGrid}>
          {APARTMENTS.map((a) => (
            <li key={a.slug} className={s.snap} data-r>
              <p className={s.aptRooms}>
                {a.type} · {a.beds} bed
              </p>
              <b className={s.snapTotal}>{rs(a.total)}</b>
              <dl>
                <div>
                  <dt>Booking</dt>
                  <dd>{rs(a.schedule[0].amount)}</dd>
                </div>
                <div>
                  <dt>Monthly × 60</dt>
                  <dd>{rs(a.monthly)}</dd>
                </div>
                <div>
                  <dt>Expected loan</dt>
                  <dd>{rs(a.loan)}</dd>
                </div>
              </dl>
              <Link className={s.textLink} href={`${TT}/payment-plans#${a.slug}`}>
                Full schedule
                <ArrowRight size={18} aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ul>
        {compareLink && (
          <Link className={s.textLink} href="/payment-plans" data-r>
            Compare payment plans
            <ArrowRight size={18} aria-hidden="true" />
          </Link>
        )}
      </div>
    </section>
  );
}

/** The four services as Twin Tower style photo cards, each linking to where it leads. */
export function ServiceCards({ tags = true }: { tags?: boolean }) {
  return (
    <div className={s.services}>
      {SERVICES.map((sv, i) => {
        const media = SERVICE_V2[sv.id];
        return (
          <article key={sv.id} className={s.service} data-r>
            <div className={s.serviceImg}>
              <Image src={media?.image ?? sv.image} alt={media?.alt ?? sv.alt} fill sizes="(max-width: 640px) 100vw, 50vw" style={{ objectFit: "cover" }} />
              <span className={s.serviceNo}>{String(i + 1).padStart(2, "0")}</span>
              <span className={s.lifeNote}>Representative image</span>
            </div>
            <div className={s.serviceBody}>
              <h3>{sv.title}</h3>
              <p>{sv.text}</p>
              <ul className={s.tags}>
                {sv.tags.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
              {tags && sv.sample && (
                <p className={s.sampleNote}>
                  <Tag>Sample wording</Tag>
                </p>
              )}
            </div>
            <Link className={s.serviceLink} href={media?.href ?? "/contact"} aria-label={media?.cta ?? `Ask about ${sv.title}`}>
              <ArrowUpRight size={18} aria-hidden="true" />
            </Link>
          </article>
        );
      })}
    </div>
  );
}

/** Booking office card (the Twin Tower location card, with the company's office). */
export function OfficeCard() {
  return (
    <div className={s.locCard}>
      <span className={s.locIcon}>
        <MapPin size={26} strokeWidth={1.8} aria-hidden="true" />
      </span>
      <div className={s.locText}>
        <p className={`${s.eyebrow} ${s.eyebrowDark}`}>Booking office</p>
        <h3>{SITE.name}</h3>
        <p>
          {OFFICE} · Open {SITE.hours}
        </p>
        <p>
          Mobile: <a href={SITE.phoneHref}>{SITE.phone}</a>
        </p>
      </div>
      <div className={s.ctaRow}>
        <a className={`${s.btn} ${s.btnGold}`} href={TOWER_OFFICE.mapsHref} target="_blank" rel="noopener noreferrer">
          <MapPin size={18} aria-hidden="true" />
          Open in Google Maps
        </a>
        <a className={`${s.btn} ${s.btnGhost}`} href={SITE.phoneHref}>
          <Phone size={18} aria-hidden="true" />
          Call
        </a>
      </div>
    </div>
  );
}

/** Call / WhatsApp prompt. */
export function CompanyBookBand({
  title = "Ready to book, or want to visit first?",
  text = "The booking office will explain the projects, the plans and the payment schedule, and arrange a visit.",
  message = "Hello, I would like to book a site visit.",
}: {
  title?: string;
  text?: string;
  message?: string;
}) {
  return (
    <div className={s.bookBand}>
      <div>
        <h3>{title}</h3>
        <p>{text}</p>
      </div>
      <div className={s.ctaRow}>
        <a className={`${s.btn} ${s.btnGold}`} href={SITE.phoneHref}>
          <Phone size={18} aria-hidden="true" />
          Call {SITE.phone}
        </a>
        <a className={`${s.btn} ${s.btnGhost}`} href={waLink(SITE.whatsappHref, message)} target="_blank" rel="noopener noreferrer">
          <WhatsAppLogo size={18} />
          WhatsApp
        </a>
      </div>
    </div>
  );
}

/** Office card and the call / WhatsApp band, as a light section. */
export function VisitSection({ title, message }: { title?: string; message?: string }) {
  return (
    <section className={s.sec}>
      <div className={s.wrap} data-r>
        <OfficeCard />
        <CompanyBookBand title={title} message={message} />
      </div>
    </section>
  );
}

/** Questions: sticky heading on the left, accordion on the right (Twin Tower FAQ layout). */
export function FaqSection({
  limit,
  groups = false,
  title = "Good to know before you visit.",
  tint = true,
}: {
  limit?: number;
  groups?: boolean;
  title?: string;
  tint?: boolean;
}) {
  const list = limit ? FAQ.slice(0, limit) : FAQ;
  const names = groups ? Array.from(new Set(list.map((f) => f.group))) : [""];
  return (
    <section className={`${s.sec} ${tint ? s.secTint : ""}`} aria-labelledby="faq-title">
      <div className={`${s.wrap} ${s.faqGrid}`}>
        <div className={s.faqSide} data-r>
          <p className={s.eyebrow}>Questions</p>
          <h2 id="faq-title" className={s.h2}>
            {title}
          </h2>
          <p className={s.body}>Answers use confirmed facts only. If yours is not here, call the booking office on {SITE.phone}.</p>
          {limit && limit < FAQ.length && (
            <Link className={s.textLink} href="/faq">
              All {FAQ.length} questions
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          )}
        </div>
        <div className={s.faqList} data-r>
          {names.map((g) => (
            <div key={g || "all"} className={s.faqList}>
              {g && <h3 className={c.faqGroupTitle}>{g}</h3>}
              {list
                .filter((f) => !g || f.group === g)
                .map((f) => (
                  <details key={f.q} className={s.faqItem}>
                    <summary>{f.q}</summary>
                    <p>{f.a}</p>
                  </details>
                ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

/** Closing call to action: black band with a gold glow and the logo's line-art towers. */
export function CompanyCta({
  eyebrow = "Book a site visit",
  title = (
    <>
      See the plans <span className={s.goldText}>in person.</span>
    </>
  ),
  text = "Visit the booking office in Scheme-33, or call us. We will walk you through the projects, the floor plans and the payment schedules.",
}: {
  eyebrow?: string;
  title?: React.ReactNode;
  text?: string;
}) {
  return (
    <section className={`${s.sec} ${s.secTower} ${c.cta}`}>
      <Image src="/brand/mark-dark.png" alt="" width={583} height={760} className={c.ctaMark} aria-hidden="true" />
      <div className={`${s.wrap} ${s.tCta}`} data-r>
        <div>
          <p className={`${s.eyebrow} ${s.eyebrowDark}`}>{eyebrow}</p>
          <h2 className={s.h2}>{title}</h2>
          <p className={s.lead}>{text}</p>
        </div>
        <div className={s.ctaRow}>
          <Link className={`${s.btn} ${s.btnGold}`} href="/contact">
            Book a site visit
            <ArrowRight size={18} aria-hidden="true" />
          </Link>
          <a className={`${s.btn} ${s.btnGhost}`} href={SITE.phoneHref}>
            <Phone size={18} aria-hidden="true" />
            {SITE.phone}
          </a>
        </div>
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------------------------------------
 * Inner pages
 * ---------------------------------------------------------------------------------------------- */

/** Contact details card (navy-gold, like the Twin Tower contact card). */
export function ContactCard({ title = "Talk to the booking office." }: { title?: string }) {
  const rows = [
    { icon: Phone, label: "Call", value: SITE.phone, href: SITE.phoneHref },
    { icon: MapPin, label: "Booking office", value: OFFICE, href: TOWER_OFFICE.mapsHref },
    { icon: Clock, label: "Office hours", value: SITE.hours },
    { icon: Mail, label: "Email", value: SITE.email, href: `mailto:${SITE.email}` },
  ];
  return (
    <div className={s.contactCard}>
      <p className={`${s.eyebrow} ${s.eyebrowDark}`}>Contact</p>
      <h2 className={s.h2}>{title}</h2>
      <p className={s.lead}>Call or message us, or send the form and we will call you back within one working day.</p>
      <ul className={s.contactList}>
        {rows.map(({ icon: Icon, label, value, href }) => (
          <li key={label}>
            <span className={s.contactIcon}>
              <Icon size={18} strokeWidth={2} aria-hidden="true" />
            </span>
            <span>
              <small>{label}</small>
              {href ? (
                <a href={href} {...(href.startsWith("http") ? { target: "_blank", rel: "noopener noreferrer" } : {})}>
                  {value}
                </a>
              ) : (
                <b>{value}</b>
              )}
            </span>
          </li>
        ))}
      </ul>
      <a className={`${s.btn} ${s.btnWa}`} href={waLink(SITE.whatsappHref, "Hello, I would like to book a site visit.")} target="_blank" rel="noopener noreferrer">
        <WhatsAppLogo size={20} />
        Chat on WhatsApp
      </a>
    </div>
  );
}

/** Six payment-plan basics as numbered cards. */
export function PaymentBasicsCards() {
  return (
    <ul className={c.cards3}>
      {PAYMENT_BASICS.map((p, i) => (
        <li key={p.k} className={c.card} data-r>
          <span className={c.cardNo}>{String(i + 1).padStart(2, "0")}</span>
          <h3>{p.k}</h3>
          <p>{p.v}</p>
        </li>
      ))}
    </ul>
  );
}

/** The three Twin Tower apartment types side by side, on a dark band (Twin Tower compare table). */
export function CompareSection() {
  const rows: [string, (a: (typeof PAYMENT_COMPARE)[number]) => string | number][] = [
    ["Rooms", (a) => a.rooms],
    ["Bedrooms", (a) => a.beds],
    ["Booking", (a) => rs(a.booking)],
    ["Monthly instalment (× 60)", (a) => rs(a.monthly)],
    ["Expected bank loan", (a) => rs(a.loan)],
    ["Cash payable", (a) => rs(a.cashPayable)],
  ];
  return (
    <section className={`${s.sec} ${s.secDark}`}>
      <div className={s.wrap}>
        <SecHead eyebrow="Ali's Twin Tower" title="The three types side by side." dark>
          <p className={s.body}>Figures from the official payment schedules. Open a type for its floor plan and every payment.</p>
        </SecHead>
        <div className={s.compareScroll} data-r>
          <table className={s.compareTable}>
            <caption className={s.srOnly}>Ali&apos;s Twin Tower payment plan comparison</caption>
            <thead>
              <tr>
                <th scope="col">
                  <span className={s.srOnly}>Detail</span>
                </th>
                {PAYMENT_COMPARE.map((a) => (
                  <th key={a.slug} scope="col">
                    <Link href={`${TT}/apartments/${a.slug}`}>{a.type}</Link>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map(([label, fn]) => (
                <tr key={label}>
                  <th scope="row">{label}</th>
                  {PAYMENT_COMPARE.map((a) => (
                    <td key={a.slug}>{fn(a)}</td>
                  ))}
                </tr>
              ))}
              <tr>
                <th scope="row">Total cost</th>
                {PAYMENT_COMPARE.map((a) => (
                  <td key={a.slug}>
                    <b>{rs(a.total)}</b>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
        <p className={c.tilesNote} data-r>
          Prices and schedules are for Ali&apos;s Twin Tower and are confirmed in writing by the booking office. Other projects announce payment plans at launch.
        </p>
      </div>
    </section>
  );
}

/** About: collage of the Twin Tower render and a drawing-desk photo with the registration badge, and the story. */
export function AboutStory() {
  return (
    <section className={s.sec}>
      <div className={`${s.wrap} ${s.aboutGrid}`}>
        <div className={s.collage} data-r>
          <div className={s.collageMain}>
            <Image src="/hero/twin-tower-hero-mobile.jpg" alt="Ali's Twin Tower at dusk, artist impression" fill sizes="(max-width: 900px) 100vw, 46vw" style={{ objectFit: "cover", objectPosition: "50% 35%" }} />
          </div>
          <div className={s.collageSmall}>
            <Image src="/photos/planning-desk.jpg" alt="Hands marking apartment floor plans with a scale ruler (representative image)" fill sizes="(max-width: 900px) 40vw, 18vw" style={{ objectFit: "cover" }} />
          </div>
          <div className={s.badge}>
            <b>{SITE.registered}</b>
            <span>
              Registered
              <br />
              company
            </span>
          </div>
        </div>
        <div className={s.storyCopy} data-r>
          <p className={s.eyebrow}>Our story</p>
          <h2 className={s.h2}>Builders and developers, in Karachi.</h2>
          <p className={s.storyLead}>{STORY[0]}</p>
          {STORY.slice(1).map((p) => (
            <p key={p} className={s.body}>
              {p}
            </p>
          ))}
          <p className={s.sampleNote}>
            <Tag>Sample wording</Tag> This story is placeholder text until the owners send their own.
          </p>
          <ul className={s.uniq}>
            {["ABAD member", "PEC registered", "Commercial & residential"].map((f) => (
              <li key={f}>{f}</li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

const VALUE_ICONS = [ScrollText, Phone, Building2, MessageCircleQuestion];

/** How we work: four promises as numbered icon cards beside a sticky heading and photo. */
export function ValuesSection() {
  return (
    <section className={`${s.sec} ${s.secTint}`}>
      <div className={`${s.wrap} ${s.whyGrid}`}>
        <div className={s.whyLeft} data-r>
          <p className={s.eyebrow}>How we work</p>
          <h2 className={s.h2}>What we do, not what we claim.</h2>
          <p className={s.body}>Four habits you will notice from your first call to the day you get the keys.</p>
          <div className={s.whyPhoto}>
            <Image src="/photos/structure-concrete.jpg" alt="Concrete frame of a multi-storey building (representative image)" fill sizes="(max-width: 900px) 100vw, 40vw" style={{ objectFit: "cover", objectPosition: "50% 35%" }} />
            <span className={s.lifeNote}>Representative image</span>
          </div>
        </div>
        <div className={s.promises}>
          {VALUES_ACTIONS.map((v, i) => {
            const Icon = VALUE_ICONS[i % VALUE_ICONS.length];
            return (
              <article key={v.title} className={s.promise} data-r>
                <span className={s.promiseNo}>{String(i + 1).padStart(2, "0")}</span>
                <span className={s.promiseIcon}>
                  <Icon size={24} strokeWidth={1.8} aria-hidden="true" />
                </span>
                <h3>{v.title}</h3>
                <p>{v.text}</p>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

/** The owner (confirmed by the client) and the two memberships. */
export function PeopleSection() {
  return (
    <section className={s.sec} aria-labelledby="lead-title">
      <div className={s.wrap}>
        <SecHead eyebrow="Owner" title="The owner who signs the work." id="lead-title">
          <p className={s.body}>A photo and a short message from the owner will be added here.</p>
        </SecHead>
        <ul className={`${s.leaders} ${c.leadersOne}`}>
          {LEADERS.map((l) => (
            <li key={l.name} className={s.leader} data-r>
              <span className={s.leaderAvatar} aria-hidden="true">
                {l.name
                  .split(" ")
                  .map((w) => w[0])
                  .slice(0, 2)
                  .join("")}
              </span>
              <div>
                <h3>{l.name}</h3>
                <p>{l.role}</p>
                {l.sample && <Tag>Sample role</Tag>}
              </div>
            </li>
          ))}
        </ul>

        <div className={s.secHead} style={{ marginTop: "clamp(64px, 8vw, 104px)" }} data-r>
          <div>
            <p className={s.eyebrow}>Memberships</p>
            <h2 className={s.h2}>Registered with the bodies buyers look for.</h2>
          </div>
        </div>
        <ul className={c.cards3}>
          {[
            { abbr: "ABAD", name: "Association of Builders & Developers of Pakistan", text: "We are members of ABAD.", tag: "Confirm membership number" },
            { abbr: "PEC", name: "Pakistan Engineering Council", text: "We are registered with PEC.", tag: "Confirm registration category" },
          ].map((m) => (
            <li key={m.abbr} className={c.card} data-r>
              <span className={c.cardBig}>{m.abbr}</span>
              <h3>{m.name}</h3>
              <p>{m.text}</p>
              <p>
                <Tag>{m.tag}</Tag>
              </p>
            </li>
          ))}
          <li className={c.card} data-r>
            <span className={s.checkIcon}>
              <BadgeCheck size={18} strokeWidth={2.2} aria-hidden="true" />
            </span>
            <h3>Registered in {SITE.registered}</h3>
            <p>{SITE.name} is a registered company, based in {SITE.area}.</p>
          </li>
        </ul>
      </div>
    </section>
  );
}

/** Company timeline on a dark band. Only 2019 and the Twin Tower launch are confirmed. */
export function TimelineSection() {
  return (
    <section className={`${s.sec} ${s.secDark}`}>
      <div className={s.wrap}>
        <SecHead eyebrow="Timeline" title="From registration to Ali's Twin Tower." dark>
          <p className={s.body}>Years marked as sample are placeholders until the company confirms them.</p>
        </SecHead>
        <ol className={c.timeline}>
          {TIMELINE.map((t) => (
            <li key={t.when + t.title} data-r>
              <time>{t.when}</time>
              <h3>{t.title}</h3>
              <p>{t.text}</p>
              {t.sample && <Tag dark>Sample details</Tag>}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

/** Booking and progress posts as Twin Tower style photo cards. */
export function UpdateCards() {
  return (
    <ul className={s.lifeGrid}>
      {UPDATES.map((u) => (
        <li key={u.slug} className={s.life} data-r>
          <div className={s.lifePic}>
            {u.image && <Image src={u.image} alt={u.alt ?? ""} fill sizes="(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw" style={{ objectFit: "cover", objectPosition: "50% 35%" }} />}
            <span className={s.lifeNote}>{u.sample ? "Representative image" : "Artist impression"}</span>
          </div>
          <div className={s.lifeText}>
            <p className={c.updateMeta}>
              <span>{u.project}</span>
              {u.date && <span>· {u.date}</span>}
            </p>
            <h3>{u.title}</h3>
            <p>{u.text}</p>
            {u.sample && (
              <p className={s.sampleNote}>
                <Tag>Example post</Tag>
              </p>
            )}
          </div>
        </li>
      ))}
    </ul>
  );
}


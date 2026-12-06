import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, Check, Phone } from "lucide-react";
import CompanyShell from "@/components/company/Shell";
import CompanyForm from "@/components/company/Form";
import ProjectTiles from "@/components/company/ProjectTiles";
import { CompanyCta, CompanyPageHero, ContactCard, SecHead, Tag } from "@/components/company/Parts";
import { WhatsAppLogo } from "@/components/icons";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { IMAGE_MAP, PROJECTS, projectBySlug } from "@/lib/company";
import { SITE, waLink } from "@/lib/site";
import { pageMeta } from "@/lib/seo";

type Params = { slug: string };
export const dynamicParams = false;

/** Projects with their own site (Ali's Twin Tower) live elsewhere; every other project gets a page here. */
export function generateStaticParams(): Params[] {
  return PROJECTS.filter((p) => !p.href).map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const { slug } = await params;
  const p = projectBySlug(slug);
  if (!p) return {};
  return pageMeta({
    title: `${p.name}: ${p.status.toLowerCase()} ${p.type.toLowerCase()} project`,
    description: `${p.summary} By ${SITE.name}.`,
    path: `/projects/${p.slug}`,
    image: { url: IMAGE_MAP[p.slug]?.card ?? p.image, alt: p.alt },
  });
}

export default async function ProjectPage({ params }: { params: Promise<Params> }) {
  const { slug } = await params;
  const p = projectBySlug(slug);
  if (!p || p.href) notFound();

  const media = IMAGE_MAP[p.slug];
  const gallery = media?.gallery?.length ? media.gallery : p.gallery;
  const upcoming = p.status === "Upcoming";
  // Related projects: same type first, then the rest; three tiles.
  const related = PROJECTS.filter((o) => o.slug !== p.slug)
    .sort((a, b) => Number(b.type === p.type) - Number(a.type === p.type))
    .slice(0, 3)
    .map((o) => o.slug);

  const facts: [string, string][] = [
    ["Status", p.status],
    ["Type", p.type],
    ["Location", p.location],
    [upcoming ? "Launch" : "Year", p.year],
    ["Size", p.size],
    ["Payment plan", upcoming ? "Announced at launch" : "Ask the booking office"],
    ["Developer", SITE.name],
  ];

  return (
    <CompanyShell>
      <CompanyPageHero
        path={`/projects/${p.slug}`}
        image={media?.banner ?? p.image}
        imagePos={media?.bannerPos ?? p.pos ?? "50% 50%"}
        eyebrow={`${p.status} · ${p.type}`}
        title={p.name}
        text={p.summary}
        crumbs={[{ label: "Home", href: "/" }, { label: "Projects", href: "/projects" }, { label: p.name }]}
      />

      <section className={s.sec}>
        <div className={`${s.wrap} ${s.projGrid}`}>
          <div data-r>
            <p className={s.eyebrow}>Project facts</p>
            <h2 className={`${s.h2} ${c.factsHead}`}>At a glance.</h2>
            {p.sample && (
              <p className={s.sampleNote}>
                <Tag /> The details on this page are placeholders until the company sends the real ones.
              </p>
            )}
            <dl className={s.facts}>
              {facts.map(([k, v]) => (
                <div key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div data-r>
            <p className={s.eyebrow}>Highlights</p>
            <ul className={s.checks}>
              {p.highlights.map((h) => (
                <li key={h}>
                  <span className={s.checkIcon}>
                    <Check size={16} strokeWidth={2.8} aria-hidden="true" />
                  </span>
                  <b>{h}</b>
                </li>
              ))}
            </ul>
            <div className={c.btnRow}>
              <a className={`${s.btn} ${s.btnGold}`} href={SITE.phoneHref}>
                <Phone size={18} aria-hidden="true" />
                Call {SITE.phone}
              </a>
              <a
                className={`${s.btn} ${s.btnGhostDark}`}
                href={waLink(SITE.whatsappHref, `Hello, I would like to know more about ${p.name}.`)}
                target="_blank"
                rel="noopener noreferrer"
              >
                <WhatsAppLogo size={18} />
                WhatsApp
              </a>
            </div>
            <div className={c.headLinks}>
              <Link className={s.textLink} href="/payment-plans">
                See payment plans
                <ArrowRight size={18} aria-hidden="true" />
              </Link>
              <Link className={s.textLink} href="/buying-guide">
                Read the buying guide
                <ArrowRight size={18} aria-hidden="true" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {gallery.length > 0 && (
        <section className={`${s.sec} ${s.secTint}`}>
          <div className={s.wrap}>
            <SecHead eyebrow="Gallery" title="Representative photos.">
              <p className={s.body}>Real project photos will replace these. They show the kind of building, not this one.</p>
            </SecHead>
            <ul className={s.gallery}>
              {gallery.map((g) => (
                <li key={g.src} data-r>
                  <Image src={g.src} alt={g.alt} fill sizes="(max-width: 900px) 100vw, 33vw" style={{ objectFit: "cover" }} />
                  <span className={s.lifeNote}>Representative image</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      <section className={`${s.sec} ${s.secContact}`}>
        <div className={`${s.wrap} ${s.contactGrid}`}>
          <div data-r>
            <ContactCard title={upcoming ? `Hear first about ${p.name}.` : `Ask about ${p.name}.`} />
          </div>
          <div data-r>
            <CompanyForm
              title={upcoming ? `Register interest in ${p.name}` : `Ask about ${p.name}`}
              source={`Company site: ${p.name}`}
              project={p.name}
              visit={!upcoming}
            />
          </div>
        </div>
      </section>

      <section className={`${s.sec} ${s.secDark}`}>
        <div className={s.wrap}>
          <SecHead eyebrow="More projects" title="See our other work." dark />
          <ProjectTiles filters={false} only={related} />
        </div>
      </section>

      <CompanyCta />
    </CompanyShell>
  );
}

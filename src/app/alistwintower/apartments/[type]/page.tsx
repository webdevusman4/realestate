import type { Metadata } from "next";
import { towerMeta } from "@/lib/seo";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ArrowRight, Sparkles } from "lucide-react";
import Image from "next/image";
import { BookBand, PageHero, PaymentSchedule, RoomGallery } from "@/components/PageParts";
import { PLANS } from "@/lib/plans";
import { APARTMENTS, TT, TWIN_TOWER, rs } from "@/lib/site";
import TourButton from "@/components/TourButton";
import s from "@/components/site.module.css";

type Params = { type: string };

export const dynamicParams = false;

export function generateStaticParams(): Params[] {
  return APARTMENTS.map((a) => ({ type: a.slug }));
}

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const { type } = await params;
  const apt = APARTMENTS.find((a) => a.slug === type);
  if (!apt) return {};
  return towerMeta({
    title: `${apt.type}: ${apt.rooms}-room apartment`,
    description: `${apt.headline} Total cost ${rs(apt.total)}. Floor plan and full payment schedule.`,
    path: `/apartments/${apt.slug}`,
  });
}

export default async function ApartmentPage({ params }: { params: Promise<Params> }) {
  const { type } = await params;
  const apt = APARTMENTS.find((a) => a.slug === type);
  if (!apt) notFound();
  const others = APARTMENTS.filter((a) => a.slug !== apt.slug);
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Apartment",
    name: `${apt.type} at ${TWIN_TOWER.name}`,
    description: apt.headline,
    numberOfRooms: apt.rooms,
    numberOfBedrooms: apt.beds,
    numberOfBathroomsTotal: apt.baths,
    address: { "@type": "PostalAddress", streetAddress: "Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33", addressLocality: "Karachi", addressCountry: "PK" },
    offers: { "@type": "Offer", price: apt.total, priceCurrency: "PKR", availability: "https://schema.org/InStock" },
  };

  return (
    <>
      <PageHero
        variant="tower"
        image="/renders/living.jpg"
        imagePos="50% 55%"
        eyebrow={`${apt.rooms} rooms · ${apt.beds} bedroom${apt.beds > 1 ? "s" : ""}`}
        title={`${apt.type}: ${apt.beds}-bedroom apartment`}
        text={apt.headline}
        crumbs={[
          { label: "Home", href: TT },
          { label: "Apartments", href: `${TT}/apartments` },
          { label: apt.type },
        ]}
      />

      <section className={`${s.sec} ${s.secTint}`}>
        <div className={s.wrap}>
          <figure className={s.planFig} data-r>
            <a href={PLANS[apt.slug].image} target="_blank" rel="noopener noreferrer" className={s.planLink} aria-label={`Open the ${apt.type} floor plan full size`}>
              <Image src={PLANS[apt.slug].image} alt={apt.planAlt} width={PLANS[apt.slug].w} height={PLANS[apt.slug].h} sizes="(max-width: 1240px) 100vw, 1192px" className={s.planImg} priority />
            </a>
            <figcaption>Floor plan, not to scale. Tap the plan to open it full size.</figcaption>
          </figure>
          <div className={s.planInfo} data-r>
            <div>
              <p className={s.eyebrow}>Floor plan</p>
              <h2 className={s.h2}>
                {apt.rooms} rooms, {apt.beds} bedroom{apt.beds > 1 ? "s" : ""}.
              </h2>
              <ul className={s.uniq}>
                {["American kitchen", "Wooden flooring", "Elegant false ceiling"].map((f) => (
                  <li key={f}>
                    <Sparkles size={16} aria-hidden="true" />
                    {f}
                  </li>
                ))}
              </ul>
              <div className={s.aptPrice}>
                <small>Total cost</small>
                <b>{rs(apt.total)}</b>
              </div>
              <div className={s.tourAct}>
                <TourButton type={apt.slug.slice(-1) as "a" | "b" | "c"} label={apt.type} />
              </div>
              <p className={s.planNote}>Furnished 3D view and 360° room views. Artist&apos;s impression.</p>
            </div>
            <ul className={s.glance}>
              <li>
                <b>{apt.rooms}</b>
                <span>rooms</span>
              </li>
              <li>
                <b>{apt.beds}</b>
                <span>bedroom{apt.beds > 1 ? "s" : ""}</span>
              </li>
              <li>
                <b>{apt.baths}</b>
                <span>bathrooms</span>
              </li>
              <li>
                <b>{PLANS[apt.slug].rooms.filter((r) => ["terrace", "balcony"].includes(r.id)).length}</b>
                <span>terrace / balcony</span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <section className={s.sec}>
        <div className={s.wrap}>
          <div className={s.secHead} data-r>
            <div>
              <p className={s.eyebrow}>Room by room</p>
              <h2 className={s.h2}>Every room, up close.</h2>
            </div>
            <p className={s.body}>Every space in {apt.type} with its size from the plan. Photos are representative.</p>
          </div>
          <RoomGallery apt={apt} />
        </div>
      </section>

      <section className={`${s.sec} ${s.secTint}`}>
        <div className={s.wrap}>
          <div className={s.secHead} data-r>
            <div>
              <p className={s.eyebrow}>Payment schedule</p>
              <h2 className={s.h2}>{apt.type} payment plan.</h2>
            </div>
            <p className={s.body}>
              Pay {rs(apt.cashPayable)} in cash over time, with an expected bank loan of {rs(apt.loan)}.
            </p>
          </div>
          <div data-r>
            <PaymentSchedule apt={apt} />
          </div>
          <BookBand title={`Interested in ${apt.type}?`} message={`Hello, I am interested in ${apt.type} (${apt.beds}-bedroom) at Ali's Twin Tower.`} />
        </div>
      </section>

      <section className={`${s.sec} ${s.secDark}`}>
        <div className={s.wrap}>
          <div className={s.secHead} data-r>
            <div>
              <p className={`${s.eyebrow} ${s.eyebrowDark}`}>Other types</p>
              <h2 className={s.h2}>See the other layouts.</h2>
            </div>
            <Link className={s.textLink} href={`${TT}/apartments`}>
              <ArrowLeft size={18} aria-hidden="true" />
              All apartments
            </Link>
          </div>
          <ul className={s.otherTypes}>
            {others.map((o) => (
              <li key={o.slug} data-r>
                <Link href={`${TT}/apartments/${o.slug}`}>
                  <span>
                    <b>{o.type}</b>
                    {o.beds} bed · {o.rooms} rooms
                  </span>
                  <em>{rs(o.total)}</em>
                  <ArrowRight size={20} aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
    </>
  );
}

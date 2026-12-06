import type { Metadata } from "next";
import { towerMeta } from "@/lib/seo";
import { LocationCard, PageHero } from "@/components/PageParts";
import { TowerCta } from "@/components/TowerParts";
import { TOWER_OFFICE, TT } from "@/lib/site";
import s from "@/components/site.module.css";

export const metadata: Metadata = towerMeta({
  title: "Location",
  description: "Visit the Ali's Twin Tower site office at Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33, Karachi.",
  path: "/location",
});

export default function LocationPage() {
  return (
    <>
      <PageHero
        variant="tower"
        image="/heroes/location.jpg"
        imagePos="50% 60%"
        eyebrow="Location"
        title="Scheme-33, Karachi."
        text="Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33. Visit the site office to see the project and talk to our team."
        crumbs={[{ label: "Home", href: TT }, { label: "Location" }]}
      />
      <section className={s.sec}>
        <div className={s.wrap} data-r>
          <div className={s.mapFrame}>
            <iframe
              title="Map showing the Ali's Twin Tower site office in Scheme-33, Karachi"
              src={TOWER_OFFICE.mapEmbed}
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
              allowFullScreen
            />
          </div>
          <LocationCard />
        </div>
      </section>
      <TowerCta />
    </>
  );
}

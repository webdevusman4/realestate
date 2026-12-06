import type { Metadata } from "next";
import { SITE, SITE_ORIGIN, TT, TWIN_TOWER } from "@/lib/site";

export const OG_IMAGE = { url: "/og/company.jpg", width: 1200, height: 630, alt: "Ali's Twin Tower at dusk (artist impression)" };

/** Per-page metadata for the company site: title, description, canonical and social preview. */
export function pageMeta({ title, description, path, noindex, image }: { title: string; description: string; path: string; noindex?: boolean; image?: { url: string; alt: string } }): Metadata {
  const hasBrand = title === SITE.name || title.includes(SITE.name);
  const full = hasBrand ? title : `${title} | ${SITE.name}`;
  return {
    title: hasBrand ? { absolute: title } : title,
    description,
    alternates: { canonical: path },
    robots: noindex ? { index: false, follow: true } : undefined,
    openGraph: { type: "website", siteName: SITE.name, title: full, description, url: path, images: [image ?? OG_IMAGE] },
    twitter: { card: "summary_large_image", title: full, description, images: [(image ?? OG_IMAGE).url] },
  };
}

const TOWER_OG = { url: "/hero/twin-tower-hero.jpg", width: 2000, height: 1125, alt: "Ali's Twin Tower at dusk (artist impression)" };

/** Per-page metadata for the Ali's Twin Tower project site: its own title, description, canonical and social preview. `path` is relative to the project site ("" is its home page). */
export function towerMeta({ title, description, path }: { title: string; description: string; path: string }): Metadata {
  const url = `${TT}${path}`;
  const full = `${title} | ${TWIN_TOWER.name}`;
  return {
    title,
    description,
    alternates: { canonical: url },
    openGraph: { type: "website", siteName: TWIN_TOWER.name, title: full, description, url, images: [TOWER_OG] },
    twitter: { card: "summary_large_image", title: full, description, images: [TOWER_OG.url] },
  };
}

export const abs = (path: string) => `${SITE_ORIGIN}${path}`;

export function breadcrumbLd(crumbs: { label: string; href?: string }[], currentPath?: string) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: crumbs.map((c, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: c.label,
      item: c.href ? abs(c.href) : currentPath ? abs(currentPath) : undefined,
    })),
  };
}

/** Organization and RealEstateAgent for the whole company. */
export function companyLd() {
  const address = { "@type": "PostalAddress", streetAddress: "Sector 25B, Deh Songhal, near Sumaira Chowk, Scheme-33", addressLocality: "Karachi", addressCountry: "PK" };
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Organization",
        "@id": `${SITE_ORIGIN}/#org`,
        name: SITE.name,
        description: SITE.description,
        url: SITE_ORIGIN,
        logo: abs("/brand/logo-light.png"),
        telephone: SITE.phone,
        email: SITE.email,
        address,
        areaServed: SITE.area,
        memberOf: [
          { "@type": "Organization", name: "Association of Builders & Developers of Pakistan (ABAD)" },
          { "@type": "Organization", name: "Pakistan Engineering Council (PEC)" },
        ],
      },
      {
        "@type": "RealEstateAgent",
        "@id": `${SITE_ORIGIN}/#office`,
        name: `${SITE.name} booking office`,
        url: SITE_ORIGIN,
        image: abs(OG_IMAGE.url),
        telephone: SITE.phone,
        address,
        areaServed: SITE.area,
        openingHoursSpecification: [{ "@type": "OpeningHoursSpecification", opens: "10:00", closes: "20:00" }],
        parentOrganization: { "@id": `${SITE_ORIGIN}/#org` },
      },
    ],
  };
}

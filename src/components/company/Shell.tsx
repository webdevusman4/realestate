import Image from "next/image";
import Link from "next/link";
import Header from "@/components/Header";
import Reveal from "@/components/Reveal";
import { MobileBar } from "@/components/Sections";
import TowerAssistant from "@/components/assistant/TowerAssistant";
import { CO_NAV, PROJECTS, projectHref } from "@/lib/company";
import { SITE, TT } from "@/lib/site";
import s from "@/components/site.module.css";
import c from "./company.module.css";

const SHOW_ASSISTANT = process.env.NEXT_PUBLIC_ROOT_ASSISTANT === "1" || process.env.NEXT_PUBLIC_ROOT_ASSISTANT === "true";

const OFFICE = SITE.address.replace(/^Booking office:\s*/, "");

const EXPLORE = [
  { label: "About us", href: "/about" },
  { label: "Services", href: "/services" },
  { label: "Payment plans", href: "/payment-plans" },
  { label: "Buying guide", href: "/buying-guide" },
  { label: "Updates", href: "/updates" },
  { label: "FAQ", href: "/faq" },
  { label: "Careers", href: "/careers" },
  { label: "Contact", href: "/contact" },
];

/** Black footer in the Ali's Twin Tower layout, with the company's logo, projects and booking office. */
export function CompanyFooter() {
  const year = new Date().getFullYear();
  return (
    <footer className={s.footer}>
      <div className={`${s.wrap} ${s.footGrid}`}>
        <div className={s.footBrand}>
          <Image src="/brand/logo-dark.png" alt={SITE.name} width={973} height={1079} className={s.footLogo} />
          <p>{SITE.description}</p>
        </div>
        <div>
          <h3>Projects</h3>
          <ul>
            {PROJECTS.map((p) => (
              <li key={p.slug}>
                <Link href={projectHref(p)}>{p.name}</Link>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3>Explore</h3>
          <ul>
            {EXPLORE.map((n) => (
              <li key={n.href}>
                <Link href={n.href}>{n.label}</Link>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3>Booking office</h3>
          <ul>
            <li>{OFFICE}</li>
            <li>
              <a href={SITE.phoneHref}>{SITE.phone}</a>
            </li>
            <li>
              <a href={`mailto:${SITE.email}`}>{SITE.email}</a>
            </li>
            <li>
              <a href={SITE.whatsappHref} target="_blank" rel="noopener noreferrer">
                WhatsApp
              </a>
            </li>
            <li>{SITE.hours}</li>
          </ul>
        </div>
      </div>
      <div className={`${s.wrap} ${s.footBar}`}>
        <span>
          © {year} {SITE.name} · Registered {SITE.registered} · ABAD · PEC · <Link href={TT}>Ali&apos;s Twin Tower site</Link>
        </span>
        <span className={c.footLegal}>
          <Link href="/privacy">Privacy</Link>
          <Link href="/terms">Terms</Link>
          <span>Renders and plans are for illustration and may change.</span>
        </span>
      </div>
    </footer>
  );
}

/**
 * Frame for every company page: the Ali's Twin Tower site's header, footer, mobile contact bar, WhatsApp button
 * and scroll reveal, in the company's black-and-gold theme (see company.module.css) with the company logo.
 */
export default function CompanyShell({ children }: { children: React.ReactNode }) {
  return (
    <div className={c.theme}>
      <Header nav={CO_NAV} cta={{ label: "Book a site visit", href: "/contact" }} />
      <main id="main">{children}</main>
      <CompanyFooter />
      <MobileBar cta={{ label: "Book a visit", href: "/contact" }} />
      {SHOW_ASSISTANT && <TowerAssistant />}
      <Reveal />
    </div>
  );
}

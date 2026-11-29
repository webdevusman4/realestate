import Link from "next/link";
import { ArrowRight } from "lucide-react";
import CompanyShell from "@/components/company/Shell";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { SITE } from "@/lib/site";

export const metadata = { title: "Page not found", robots: { index: false } };

export default function NotFound() {
  return (
    <CompanyShell>
      <section className={`${s.pageHero} ${s.pageHeroTower}`}>
        <div className={s.wrap}>
          <p className={c.lostNum} aria-hidden="true">
            404
          </p>
          <h1 className={s.pageTitle}>This page does not exist.</h1>
          <p className={s.lead}>The link may be old or mistyped. Try our projects, or call the booking office on {SITE.phone}.</p>
          <div className={s.ctaRow}>
            <Link className={`${s.btn} ${s.btnGold}`} href="/projects">
              See our projects
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
            <Link className={`${s.btn} ${s.btnGhost}`} href="/">
              Go to the home page
            </Link>
          </div>
        </div>
      </section>
    </CompanyShell>
  );
}

import type { Metadata } from "next";
import { ArrowRight } from "lucide-react";
import Link from "next/link";
import CompanyShell from "@/components/company/Shell";
import ProjectTiles from "@/components/company/ProjectTiles";
import StepRail from "@/components/company/StepRail";
import {
  CompanyCta,
  CompanyHero,
  CompanyStory,
  FaqSection,
  JsonLd,
  SecHead,
  ServiceCards,
  TowerPlans,
  VisitSection,
  WhyUs,
} from "@/components/company/Parts";
import { ProjectTeaser } from "@/components/PageParts";
import { Marquee } from "@/components/Sections";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { BUY_STEPS } from "@/lib/company";
import { KEYWORDS, SITE } from "@/lib/site";
import { companyLd, pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: `${SITE.name} | ${SITE.tagline}, ${SITE.area}`,
  description: SITE.description,
  path: "/",
});

/** First sentence of each buying step, for the short rail on the home page. */
const SHORT_STEPS = BUY_STEPS.map((b) => ({ title: b.title, text: b.text.split(". ")[0].replace(/\.$/, "") + "." }));

/** Company home page, laid out like the Ali's Twin Tower home page. */
export default function Home() {
  return (
    <CompanyShell>
      <CompanyHero />
      <Marquee items={KEYWORDS} navy />
      <CompanyStory />

      <section className={`${s.sec} ${s.secDark}`} aria-labelledby="proj-title">
        <div className={s.wrap}>
          <SecHead eyebrow="Projects" title="Every project, finished and coming." dark id="proj-title">
            <Link className={`${s.textLink} ${c.linkOnDark}`} href="/projects">
              All projects
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </SecHead>
          <ProjectTiles />
        </div>
      </section>

      <WhyUs />
      <ProjectTeaser />
      <TowerPlans />

      <section className={s.sec}>
        <div className={s.wrap}>
          <SecHead eyebrow="What we do" title="Build it. Develop it. Sell it.">
            <p className={s.body}>One company for commercial buildings, real estate development and apartment sales, from the plot to the keys.</p>
          </SecHead>
          <ServiceCards />
        </div>
      </section>

      <section className={`${s.sec} ${s.secTint}`}>
        <div className={s.wrap}>
          <SecHead eyebrow="How buying works" title="Five steps from first visit to keys.">
            <Link className={s.textLink} href="/buying-guide">
              Read the buying guide
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </SecHead>
          <StepRail steps={SHORT_STEPS} />
        </div>
      </section>

      <VisitSection />
      <FaqSection limit={6} />
      <CompanyCta />
      <JsonLd data={companyLd()} />
    </CompanyShell>
  );
}

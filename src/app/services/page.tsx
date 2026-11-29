import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import StepRail from "@/components/company/StepRail";
import { CompanyCta, CompanyPageHero, SecHead, ServiceCards, Tag, VisitSection } from "@/components/company/Parts";
import s from "@/components/site.module.css";
import { PROCESS } from "@/lib/site";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Services",
  description: "Commercial buildings, real estate development, residential apartments and booking support from Ali Zeeshan Enterprises.",
  path: "/services",
});

export default function ServicesPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/services"
        image="/photos/plaza-glass-sunset.jpg"
        imagePos="50% 50%"
        eyebrow="Services"
        title="Build it. Develop it. Sell it."
        text="We build the building, develop the project and sell the apartments, so you deal with one company."
        crumbs={[{ label: "Home", href: "/" }, { label: "Services" }]}
      />
      <section className={s.sec}>
        <div className={s.wrap}>
          <h2 className={s.srOnly}>Our services</h2>
          <ServiceCards />
        </div>
      </section>
      <section className={`${s.sec} ${s.secTint}`}>
        <div className={s.wrap}>
          <SecHead eyebrow="How a project runs" title="From plot to keys in five steps.">
            <p className={s.sampleNote}>
              <Tag>Sample steps</Tag> The exact stages for each project are confirmed by the booking office.
            </p>
          </SecHead>
          <StepRail steps={PROCESS} />
        </div>
      </section>
      <VisitSection />
      <CompanyCta />
    </CompanyShell>
  );
}

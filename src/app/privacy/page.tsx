import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import { CompanyPageHero } from "@/components/company/Parts";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { LEGAL_DRAFT } from "@/lib/company";
import { SITE } from "@/lib/site";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({ title: "Privacy", description: "How Ali Zeeshan Enterprises handles the details you send through this website.", path: "/privacy", noindex: true });

export default function Page() {
  return (
    <CompanyShell>
      <CompanyPageHero path="/privacy" eyebrow="Legal" title="Privacy" crumbs={[{ label: "Home", href: "/" }, { label: "Privacy" }]} />
      <section className={s.sec}>
        <div className={s.wrap}>
          <p className={c.draftBar}>{LEGAL_DRAFT}</p>
          <div className={c.prose}>
            <h2>What we collect</h2>
            <p>When you send a form we receive the details you type: your name, phone number, optional email, project interest, preferred visit time and message.</p>
            <h2>How we use it</h2>
            <p>We use these details only to contact you about your enquiry or site visit. We do not sell them.</p>
            <h2>Where it goes</h2>
            <p>Form entries are received through our website host&apos;s form service and read by {SITE.name} staff.</p>
            <h2>Your choices</h2>
            <p>
              To see or delete your details, call {SITE.phone} or write to {SITE.email}.
            </p>
          </div>
        </div>
      </section>
    </CompanyShell>
  );
}

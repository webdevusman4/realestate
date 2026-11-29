import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import { CompanyPageHero, ContactCard } from "@/components/company/Parts";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { SITE } from "@/lib/site";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Careers",
  description: "Work with Ali Zeeshan Enterprises. No roles are listed yet. Send your details to the booking office.",
  path: "/careers",
});

export default function CareersPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/careers"
        image="/photos/structure-concrete.jpg"
        imagePos="50% 40%"
        eyebrow="Careers"
        title="Work with us."
        text="We have no open roles listed right now."
        crumbs={[{ label: "Home", href: "/" }, { label: "Careers" }]}
      />
      <section className={`${s.sec} ${s.secContact}`}>
        <div className={`${s.wrap} ${c.split}`}>
          <div className={c.splitCopy} data-r>
            <p className={s.eyebrow}>Join the team</p>
            <h2 className={s.h2}>Send us your details.</h2>
            <div className={c.prose}>
              <p>
                We hire engineers, site supervisors, sales staff and office staff as projects grow. If you want to be considered, call the booking office or email your
                CV and the role you want.
              </p>
              <p>
                <a href={`mailto:${SITE.email}?subject=Careers`}>{SITE.email}</a>
              </p>
            </div>
          </div>
          <div data-r>
            <ContactCard title="Ask about working with us." />
          </div>
        </div>
      </section>
    </CompanyShell>
  );
}

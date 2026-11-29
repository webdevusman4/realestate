import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import CompanyForm from "@/components/company/Form";
import { CompanyPageHero, ContactCard, OfficeCard, Tag } from "@/components/company/Parts";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { SITE, TOWER_OFFICE } from "@/lib/site";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Contact and site visits",
  description: "Call, WhatsApp or request a site visit at the Ali Zeeshan Enterprises booking office in Scheme-33, Karachi. Open 10 am to 8 pm.",
  path: "/contact",
});

export default function ContactPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/contact"
        image="/photos/interior-window.jpg"
        imagePos="50% 50%"
        eyebrow="Contact"
        title="Book a site visit."
        text="Pick a day and time, call us, or send a message. We reply within one working day."
        crumbs={[{ label: "Home", href: "/" }, { label: "Contact" }]}
      />
      <section className={`${s.sec} ${s.secContact}`}>
        <div className={`${s.wrap} ${s.contactGrid}`}>
          <div data-r>
            <ContactCard />
          </div>
          <div data-r>
            <CompanyForm />
          </div>
        </div>
      </section>
      <section className={`${s.sec} ${s.secTint}`}>
        <div className={s.wrap} data-r>
          <div className={`${s.mapFrame} ${c.map}`}>
            <iframe
              title="Map of the booking office in Scheme-33, Karachi"
              src={TOWER_OFFICE.mapEmbed}
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
              allowFullScreen
            />
          </div>
          <OfficeCard />
          <p className={s.sampleNote}>
            Open {SITE.hours}. <Tag>Confirm days</Tag>
          </p>
        </div>
      </section>
    </CompanyShell>
  );
}

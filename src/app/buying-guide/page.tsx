import type { Metadata } from "next";
import { ArrowRight, Check } from "lucide-react";
import Link from "next/link";
import CompanyShell from "@/components/company/Shell";
import StepRail from "@/components/company/StepRail";
import { CompanyCta, CompanyPageHero, FaqSection, PaymentBasicsCards, SecHead, Tag } from "@/components/company/Parts";
import s from "@/components/site.module.css";
import c from "@/components/company/company.module.css";
import { BUY_STEPS, DOCUMENTS } from "@/lib/company";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Buying guide",
  description: "How to buy an apartment from Ali Zeeshan Enterprises: booking steps, documents, payment plan basics and possession.",
  path: "/buying-guide",
});

export default function BuyingGuide() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/buying-guide"
        image="/photos/interior-lounge.jpg"
        imagePos="50% 55%"
        eyebrow="Buying guide"
        title="How to buy an apartment."
        text="The steps, the payment basics and what to bring. Examples use Ali's Twin Tower."
        crumbs={[{ label: "Home", href: "/" }, { label: "Buying guide" }]}
      />

      <section className={s.sec}>
        <div className={s.wrap}>
          <SecHead eyebrow="Booking steps" title="Five steps from first visit to keys.">
            <p className={s.body}>Seeing the plans in person is the best first step. The amounts for each step are in the payment schedules.</p>
          </SecHead>
          <StepRail steps={BUY_STEPS} />
        </div>
      </section>

      <section className={`${s.sec} ${s.secTint}`}>
        <div className={s.wrap}>
          <SecHead eyebrow="Payment plan basics" title="What you pay, and when.">
            <Link className={s.textLink} href="/payment-plans">
              Compare payment plans
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </SecHead>
          <PaymentBasicsCards />
        </div>
      </section>

      <section className={s.sec}>
        <div className={`${s.wrap} ${c.split}`}>
          <div className={c.splitCopy} data-r>
            <p className={s.eyebrow}>Documents</p>
            <h2 className={s.h2}>What to bring.</h2>
            <p className={s.body}>A typical checklist. The booking office will confirm exactly what you need for your booking.</p>
            <p className={s.sampleNote}>
              <Tag>Confirm with the office</Tag>
            </p>
          </div>
          <ul className={s.checks} data-r>
            {DOCUMENTS.map((d) => (
              <li key={d}>
                <span className={s.checkIcon}>
                  <Check size={16} strokeWidth={2.8} aria-hidden="true" />
                </span>
                <b>{d}</b>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className={`${s.sec} ${s.secDark}`}>
        <div className={`${s.wrap} ${c.split}`}>
          <div className={c.splitCopy} data-r>
            <p className={`${s.eyebrow} ${s.eyebrowDark}`}>Possession</p>
            <h2 className={s.h2}>How finishing and possession work.</h2>
          </div>
          <div className={c.splitCopy} data-r>
            <p className={s.body}>The last two payments fall on finishing and on possession. Your unit stays provisional until the company receives full and final payment, as the payment schedule states.</p>
            <p className={s.body}>We do not publish a handover date until it is confirmed. Please ask the booking office for the current timeline.</p>
          </div>
        </div>
      </section>

      <FaqSection limit={6} title="Common questions." />
      <CompanyCta />
    </CompanyShell>
  );
}

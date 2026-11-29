import type { Metadata } from "next";
import { ArrowRight } from "lucide-react";
import Link from "next/link";
import CompanyShell from "@/components/company/Shell";
import { CompanyBookBand, CompanyCta, CompanyPageHero, CompareSection, PaymentBasicsCards, SecHead, Tag, TowerPlans } from "@/components/company/Parts";
import { PaymentNotes } from "@/components/PageParts";
import s from "@/components/site.module.css";
import { TT } from "@/lib/site";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Payment plans for Ali's Twin Tower and how our plans work",
  description:
    "Payment plans from Ali Zeeshan Enterprises: booking amount, 60 monthly instalments, bank loan option and 10% cash discount for Ali's Twin Tower.",
  path: "/payment-plans",
});

export default function PaymentPlansPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/payment-plans"
        image="/heroes/payment.jpg"
        imagePos="50% 40%"
        eyebrow="Payment plans"
        title="Plans you can read before you book."
        text="Real figures from the Ali's Twin Tower schedules: booking, 60 monthly instalments, a bank loan option and 10% off for cash. Other projects announce plans at launch."
        crumbs={[{ label: "Home", href: "/" }, { label: "Payment plans" }]}
      />

      <section className={s.sec}>
        <div className={s.wrap}>
          <SecHead eyebrow="How it works" title="Six things to know before you book.">
            <p className={s.body}>The same rules apply to every Ali&apos;s Twin Tower apartment type. Only the amounts change.</p>
          </SecHead>
          <PaymentBasicsCards />
        </div>
      </section>

      <CompareSection />
      <TowerPlans compareLink={false} />

      <section className={s.sec}>
        <div className={s.wrap}>
          <SecHead eyebrow="Extra charges and terms" title="What is extra, and what is not included.">
            <Link className={s.textLink} href={`${TT}/payment-plans`}>
              Every payment, type by type
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </SecHead>
          <div data-r>
            <PaymentNotes />
          </div>
          <p className={s.sampleNote} data-r>
            <Tag>Confirm with the office</Tag> Prices and schedules are confirmed only in writing by the booking office.
          </p>
          <div data-r>
            <CompanyBookBand title="Want a plan that fits your budget?" message="Hello, I would like to know more about the payment plans." />
          </div>
        </div>
      </section>

      <CompanyCta title={<>See the full schedule <span className={s.goldText}>at the office.</span></>} />
    </CompanyShell>
  );
}

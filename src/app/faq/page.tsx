import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import { CompanyCta, CompanyPageHero, FaqSection, JsonLd } from "@/components/company/Parts";
import { FAQ } from "@/lib/company";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Questions and answers",
  description: "Answers about buying from Ali Zeeshan Enterprises: booking, payment plans, bank loans, cash discount and possession.",
  path: "/faq",
});

export default function FaqPage() {
  const ld = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: FAQ.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/faq"
        image="/photos/planning-desk.jpg"
        imagePos="50% 50%"
        eyebrow="FAQ"
        title="Questions and answers."
        text="About the company, buying an apartment and the payment plans."
        crumbs={[{ label: "Home", href: "/" }, { label: "FAQ" }]}
      />
      <FaqSection groups tint={false} title="Good to know before you visit." />
      <CompanyCta />
      <JsonLd data={ld} />
    </CompanyShell>
  );
}

import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import { AboutStory, CompanyCta, CompanyPageHero, PeopleSection, TimelineSection, ValuesSection, VisitSection } from "@/components/company/Parts";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "About us",
  description: "Ali Zeeshan Enterprises: a Karachi-based builder and real estate developer with 15+ years of experience, member of ABAD and PEC.",
  path: "/about",
});

export default function AboutPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/about"
        image="/photos/residential-facade-dusk.jpg"
        imagePos="50% 45%"
        eyebrow="About us"
        title="A builder and developer in Karachi."
        text="Commercial buildings and residential projects, built and sold by one company."
        crumbs={[{ label: "Home", href: "/" }, { label: "About" }]}
      />
      <AboutStory />
      <ValuesSection />
      <PeopleSection />
      <TimelineSection />
      <VisitSection title="Meet the team at the booking office." />
      <CompanyCta />
    </CompanyShell>
  );
}

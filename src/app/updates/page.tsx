import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import { CompanyCta, CompanyPageHero, SecHead, Tag, UpdateCards } from "@/components/company/Parts";
import s from "@/components/site.module.css";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Project updates",
  description: "Booking and construction updates from Ali Zeeshan Enterprises, starting with Ali's Twin Tower.",
  path: "/updates",
});

export default function UpdatesPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/updates"
        image="/photos/structure-crane.jpg"
        imagePos="50% 40%"
        eyebrow="Updates"
        title="Project updates."
        text="Booking news and construction progress, newest first."
        crumbs={[{ label: "Home", href: "/" }, { label: "Updates" }]}
      />
      <section className={s.sec}>
        <div className={s.wrap}>
          <SecHead eyebrow="Latest" title="News from our sites.">
            <p className={s.sampleNote}>
              <Tag>Example posts</Tag> Posts marked as examples show the format. Real progress posts and dates will replace them.
            </p>
          </SecHead>
          <UpdateCards />
        </div>
      </section>
      <CompanyCta />
    </CompanyShell>
  );
}

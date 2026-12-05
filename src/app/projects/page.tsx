import type { Metadata } from "next";
import CompanyShell from "@/components/company/Shell";
import ProjectTiles from "@/components/company/ProjectTiles";
import { CompanyCta, CompanyPageHero, VisitSection } from "@/components/company/Parts";
import { ProjectTeaser } from "@/components/PageParts";
import s from "@/components/site.module.css";
import { pageMeta } from "@/lib/seo";

export const metadata: Metadata = pageMeta({
  title: "Projects",
  description: "Ali's Twin Tower, now booking in Scheme-33, our completed projects Ali's Tower, Ali's Heights and Jiwani Heights, and our upcoming project Ali's Bridge View.",
  path: "/projects",
});

export default function ProjectsPage() {
  return (
    <CompanyShell>
      <CompanyPageHero
        path="/projects"
        image="/photos/cranes-golden-hour.jpg"
        imagePos="50% 45%"
        eyebrow="Projects"
        title="Every project, finished and coming."
        text="The project open for booking now, our finished buildings and what comes next. Filter by status or type."
        crumbs={[{ label: "Home", href: "/" }, { label: "Projects" }]}
      />
      <section className={s.sec}>
        <div className={s.wrap}>
          <h2 className={s.srOnly}>All projects</h2>
          <ProjectTiles dark={false} />
        </div>
      </section>
      <ProjectTeaser />
      <VisitSection />
      <CompanyCta />
    </CompanyShell>
  );
}

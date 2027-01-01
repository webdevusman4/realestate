import type { Metadata } from "next";
import { BookBand } from "@/components/PageParts";
import { towerMeta } from "@/lib/seo";
import { TT, TWIN_TOWER } from "@/lib/site";
import { SETS, SET_KEYS, tourPath, type SetKey } from "@/lib/tour3d";
import s from "@/components/site.module.css";
import t from "@/components/tour3d/tour3d.module.css";

/** No part: Type A, the page's own address. */
type Params = { set?: string[] };

export const dynamicParams = false;

export function generateStaticParams(): Params[] {
  return SET_KEYS.map((k) => ({ set: k === "type-a" ? [] : [k] }));
}

const keyOf = ({ set }: Params) => (set?.[0] ?? "type-a") as SetKey;

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const key = keyOf(await params);
  const { name, about } = SETS[key];
  return towerMeta({
    title: key === "type-a" ? "3D tour of the apartments" : `${name}: 3D tour`,
    description:
      key === "type-a"
        ? `See the furnished apartments and the rooftop of ${TWIN_TOWER.name} before you visit: a film through every room, a free walk and a 3D view.`
        : key === "rooftop"
          ? `${about} See the first concept as a film, or walk around it yourself. Artist's impression.`
          : `${about} See it furnished: a film, a free walk and a 3D view. Artist's impression.`,
    path: tourPath(key).slice(TT.length),
  });
}

export default async function Tour3DPage({ params }: { params: Promise<Params> }) {
  const key = keyOf(await params);
  const { name } = SETS[key];
  return (
    <section className={`${s.sec} ${t.book}`}>
      <div className={s.wrap}>
        {key === "rooftop" ? (
          <BookBand title="Like what you see?" />
        ) : (
          <BookBand title={`Interested in ${name}?`} message={`Hello, I saw the 3D tour of ${name} at Ali's Twin Tower and would like to visit.`} />
        )}
      </div>
    </section>
  );
}

import Tour3D from "@/components/tour3d/Tour3D";

/** The tour itself stays in place while the visitor changes from one apartment type to the next; each has its own address and title. */
export default function Tour3DLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Tour3D />
      {children}
    </>
  );
}

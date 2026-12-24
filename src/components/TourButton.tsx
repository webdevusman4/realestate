"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Box, X } from "lucide-react";
import s from "./site.module.css";

/**
 * "3D view" button. Opens the furnished dollhouse + 360° tour for one apartment type in a dialog.
 * The tour page (public/tour3d) is only loaded once the dialog is opened.
 */
export default function TourButton({ type, label, variant = "gold" }: { type: "a" | "b" | "c"; label: string; variant?: "gold" | "ghost" }) {
  const [open, setOpen] = useState(false);
  const opener = useRef<HTMLButtonElement>(null);
  const closeBtn = useRef<HTMLButtonElement>(null);

  const close = useCallback(() => {
    setOpen(false);
    opener.current?.focus();
  }, []);

  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeBtn.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    const onMsg = (e: MessageEvent) => {
      if (e.origin === window.location.origin && e.data === "tour3d-close") close();
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("message", onMsg);
    return () => {
      window.removeEventListener("message", onMsg);
      document.body.style.overflow = prev;
      window.removeEventListener("keydown", onKey);
    };
  }, [open, close]);

  return (
    <>
      <button ref={opener} type="button" className={`${s.btn} ${variant === "gold" ? s.btnGold : s.btnGhost}`} onClick={() => setOpen(true)} aria-haspopup="dialog">
        <Box size={18} aria-hidden="true" />
        3D view
      </button>
      {open && (
        <div className={s.tourOverlay} role="dialog" aria-modal="true" aria-label={`${label} 3D view`}>
          <div className={s.tourBar}>
            <strong>{label}: 3D view</strong>
            <button ref={closeBtn} type="button" className={s.tourClose} onClick={close} aria-label="Close 3D view">
              <X size={20} aria-hidden="true" />
              Close
            </button>
          </div>
          <iframe className={s.tourFrame} title={`${label} 3D apartment tour`} src={`/tour3d/index.html?type=${type}&embed=1`} allow="fullscreen" />
        </div>
      )}
    </>
  );
}

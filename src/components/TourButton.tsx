"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Box, X } from "lucide-react";
import s from "./site.module.css";

/**
 * "3D view" button. Opens the furnished dollhouse + 360° tour for one apartment type in a dialog.
 * The tour page (public/tour3d) is only loaded once the dialog is opened.
 */
export default function TourButton({
  type,
  label,
  variant = "gold",
  className,
  children,
  onOpenChange,
}: {
  type: "a" | "b" | "c";
  label: string;
  variant?: "gold" | "ghost";
  /** Own look instead of the gold or ghost button (used with children). */
  className?: string;
  children?: React.ReactNode;
  onOpenChange?: (open: boolean) => void;
}) {
  const [open, setOpen] = useState(false);
  const [ready, setReady] = useState(false);
  const opener = useRef<HTMLAnchorElement>(null);
  const closeBtn = useRef<HTMLButtonElement>(null);

  const close = useCallback(() => {
    setOpen(false);
    setReady(false);
    onOpenChange?.(false);
    opener.current?.focus();
  }, [onOpenChange]);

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
      {/* A real link, so it still works (opens the standalone tour) if clicked before the page has finished loading its scripts. */}
      <a
        ref={opener}
        href={`/tour3d/index.html?type=${type}`}
        target="_blank"
        rel="noopener"
        className={className ?? `${s.btn} ${variant === "gold" ? s.btnGold : s.btnGhost}`}
        onClick={(e) => {
          e.preventDefault();
          setOpen(true);
          onOpenChange?.(true);
        }}
        aria-haspopup="dialog"
      >
        {children ?? (
          <>
            <Box size={18} aria-hidden="true" />
            3D view
          </>
        )}
      </a>
      {/* At the end of the page, so that nothing around the button (a banner, a card) can keep the header or the chat buttons above it. */}
      {open && createPortal(
        <div className={s.tourOverlay} role="dialog" aria-modal="true" aria-label={`${label} 3D view`}>
          <div className={s.tourBar}>
            <strong>{label}: 3D view</strong>
            <button ref={closeBtn} type="button" className={s.tourClose} onClick={close} aria-label="Close 3D view">
              <X size={20} aria-hidden="true" />
              Close
            </button>
          </div>
          <div className={s.tourBody}>
            {/* The still of the apartment sits behind the tour while it opens; the loader line only appears if it takes more than ~0.3 s. */}
            <div className={`${s.tourWait} ${ready ? s.tourWaitDone : ""}`} aria-hidden={ready}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img className={s.tourWaitImg} src={`/tour3d/media/${type}/poster-800.webp`} alt="" width={800} height={450} />
              <div className={s.tourWaitMsg} role="status">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/tour3d/logo.webp" alt="" width={120} height={94} />
                <span>Loading the apartment</span>
                <i className={s.tourWaitBar} />
              </div>
            </div>
            <iframe className={s.tourFrame} title={`${label} 3D apartment tour`} src={`/tour3d/index.html?type=${type}&embed=1`} allow="fullscreen" onLoad={() => setReady(true)} />
          </div>
        </div>,
        document.body
      )}
    </>
  );
}

"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowRight, CircleCheck, LoaderCircle } from "lucide-react";
import { PROJECT_TYPES, SITE } from "@/lib/site";
import s from "@/components/site.module.css";
import c from "./company.module.css";

type Status = "idle" | "sending" | "sent" | "error";
type Errors = Partial<Record<"name" | "phone" | "email", string>>;

const SLOTS = ["10:00 am", "11:00 am", "12:00 pm", "1:00 pm", "2:00 pm", "3:00 pm", "4:00 pm", "5:00 pm", "6:00 pm", "7:00 pm"];

/** Pakistani numbers: 03XX XXXXXXX, +92 3XX XXXXXXX, or a landline with area code. Accepts spaces and dashes. */
export function validPhone(v: string) {
  const d = v.replace(/[\s\-()]/g, "");
  return /^(\+92|0092|0)?[1-9]\d{8,10}$/.test(d);
}

function validate(f: FormData): Errors {
  const e: Errors = {};
  if (String(f.get("name") ?? "").trim().length < 2) e.name = "Enter your full name.";
  if (!validPhone(String(f.get("phone") ?? ""))) e.phone = "Enter a phone number like 0320 9281567.";
  const mail = String(f.get("email") ?? "").trim();
  if (mail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)) e.email = "Enter an email like name@example.com, or leave it empty.";
  return e;
}

/**
 * Site-visit and enquiry form in the Twin Tower form style. Validates name, phone and email before sending,
 * posts to Netlify Forms (public/__forms.html, form "estimate") and points to phone and WhatsApp if sending fails.
 */
export default function CompanyForm({
  source = "Company site",
  project,
  title = "Book a site visit",
  visit = true,
}: {
  source?: string;
  project?: string;
  title?: string;
  visit?: boolean;
}) {
  const [status, setStatus] = useState<Status>("idle");
  const [errors, setErrors] = useState<Errors>({});
  const dateRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const d = new Date();
    if (dateRef.current) dateRef.current.min = new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  }, [status]);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const el = e.currentTarget;
    const data = new FormData(el);
    const errs = validate(data);
    setErrors(errs);
    const first = (["name", "phone", "email"] as const).find((k) => errs[k]);
    if (first) {
      el.querySelector<HTMLElement>(`[name="${first}"]`)?.focus();
      return;
    }
    data.set("form-name", "company-visit");
    setStatus("sending");
    try {
      const res = await fetch("/__forms.html", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams(data as unknown as Record<string, string>).toString(),
      });
      if (!res.ok) throw new Error(String(res.status));
      setStatus("sent");
      el.reset();
    } catch {
      setStatus("error");
    }
  }

  if (status === "sent") {
    return (
      <div className={`${s.form} ${c.formDone}`} role="status">
        <CircleCheck size={44} strokeWidth={1.6} aria-hidden="true" />
        <h3>Thank you. We have your details.</h3>
        <p>The booking office will call you within one working day to confirm your visit and share the floor plans.</p>
        <p>
          Need an answer now? Call{" "}
          <a className={c.formLink} href={SITE.phoneHref}>
            {SITE.phone}
          </a>{" "}
          {SITE.hours}.
        </p>
        <button type="button" className={`${s.btn} ${s.btnDark}`} onClick={() => setStatus("idle")}>
          Send another enquiry
        </button>
      </div>
    );
  }

  const err = (k: keyof Errors) => (errors[k] ? { "aria-invalid": true, "aria-describedby": `err-${k}` } : {});
  const msg = (k: keyof Errors) =>
    errors[k] ? (
      <span id={`err-${k}`} className={c.fieldErr}>
        {errors[k]}
      </span>
    ) : null;

  return (
    <form className={`${s.form} ${c.form}`} onSubmit={onSubmit} name="estimate" noValidate>
      <h3>{title}</h3>
      <p className={s.formNote}>Fields marked * are required. We reply within one working day.</p>
      <input type="hidden" name="source" value={source} />
      {project && <input type="hidden" name="project" value={project} />}
      <p hidden>
        <label>
          Leave this empty: <input name="company" tabIndex={-1} autoComplete="off" />
        </label>
      </p>
      <div className={s.fields}>
        <label>
          <span>Full name *</span>
          <input name="name" required autoComplete="name" placeholder="Your name" {...err("name")} />
          {msg("name")}
        </label>
        <label>
          <span>Phone / WhatsApp *</span>
          <input name="phone" required type="tel" inputMode="tel" autoComplete="tel" placeholder="03XX XXXXXXX" {...err("phone")} />
          {msg("phone")}
        </label>
        <label>
          <span>Email (optional)</span>
          <input name="email" type="email" autoComplete="email" placeholder="name@example.com" {...err("email")} />
          {msg("email")}
        </label>
        <label>
          <span>I am interested in</span>
          <select name="type" defaultValue="">
            <option value="">Not sure yet</option>
            {PROJECT_TYPES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        {visit && (
          <>
            <label>
              <span>Preferred visit date</span>
              <input name="visit_date" type="date" ref={dateRef} />
            </label>
            <label>
              <span>Preferred time</span>
              <select name="visit_time" defaultValue="">
                <option value="">Any time ({SITE.hoursOnly})</option>
                {SLOTS.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
            </label>
          </>
        )}
        <label className={s.fieldWide}>
          <span>Message</span>
          <textarea name="message" rows={4} placeholder="Which project or apartment type, your budget, when you can visit: anything that helps." />
        </label>
      </div>
      <div aria-live="polite">
        {status === "error" && (
          <p className={s.formError} role="alert">
            We could not send the form right now. Please call <a href={SITE.phoneHref}>{SITE.phone}</a> or{" "}
            <a href={SITE.whatsappHref} target="_blank" rel="noopener noreferrer">
              message us on WhatsApp
            </a>
            .
          </p>
        )}
        {Object.keys(errors).length > 0 && status !== "error" && (
          <p className={s.formError} role="alert">
            Please fix the highlighted fields and send again.
          </p>
        )}
      </div>
      <p className={s.formNote}>
        We use your details only to contact you about your enquiry. See our{" "}
        <a className={c.formLink} href="/privacy">
          privacy page
        </a>
        .
      </p>
      <button type="submit" className={`${s.btn} ${s.btnGold} ${s.btnBlock}`} disabled={status === "sending"}>
        {status === "sending" ? (
          <>
            <LoaderCircle size={18} className={s.spin} aria-hidden="true" />
            Sending
          </>
        ) : (
          <>
            {visit ? "Book a site visit" : "Register interest"}
            <ArrowRight size={18} aria-hidden="true" />
          </>
        )}
      </button>
    </form>
  );
}

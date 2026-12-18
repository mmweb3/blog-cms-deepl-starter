// Cloudflare Pages Function: POST /api/check
// Env vars (Cloudflare Pages > Settings > Variables, as secrets):
//   TELEGRAM_BOT_TOKEN  token from @BotFather
//   TELEGRAM_CHAT_ID    id of the 0iq work chat (negative number for groups)
//   TURNSTILE_SECRET    Turnstile secret key
//   TELEGRAM_THREAD_ID  (optional) topic id inside the group, e.g. the "Leads" topic
const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

const MSG = {
  en: {
    bad: "Bad request.",
    fill: "Please fill in your contact and your website.",
    spam: "Spam check failed. Please try again.",
    send: "Could not send. Please email hello@example.com.",
  },
  fr: {
    bad: "Requête invalide.",
    fill: "Merci d'indiquer votre contact et votre site web.",
    spam: "La vérification anti-spam a échoué. Merci de réessayer.",
    send: "Envoi impossible. Écrivez-nous à hello@example.com.",
  },
};

const clean = (v, max) => String(v || "").replace(/[<>]/g, "").trim().slice(0, max);

export async function onRequestPost({ request, env }) {
  let form;
  try {
    form = await request.formData();
  } catch {
    return json({ ok: false, error: MSG.en.bad }, 400);
  }
  const website = clean(form.get("website"), 200);
  const contact = clean(form.get("contact"), 200);
  const goal = clean(form.get("goal"), 200);
  const questions = clean(form.get("questions"), 1500); // older form field, kept for compatibility
  const source = clean(form.get("source"), 40);
  const lang = form.get("lang") === "fr" ? "fr" : "en";
  const m = MSG[lang];
  if (!website || !contact) {
    return json({ ok: false, error: m.fill }, 400);
  }

  if (env.TURNSTILE_SECRET) {
    const v = new FormData();
    v.append("secret", env.TURNSTILE_SECRET);
    v.append("response", form.get("cf-turnstile-response") || "");
    v.append("remoteip", request.headers.get("CF-Connecting-IP") || "");
    const r = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: v });
    const out = await r.json();
    if (!out.success) return json({ ok: false, error: m.spam }, 400);
  }

  const country = request.cf?.country || "?";
  const text =
    `🆕 Free AI check request\n\n` +
    `Contact: ${contact}\nWebsite: ${website}\nGoal: ${goal || "—"}\nPage: ${source} (${lang.toUpperCase()})\nCountry: ${country}` +
    (questions ? `\n\nQuestions:\n${questions}` : "");

  const tg = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      chat_id: env.TELEGRAM_CHAT_ID,
      ...(env.TELEGRAM_THREAD_ID ? { message_thread_id: Number(env.TELEGRAM_THREAD_ID) } : {}),
      text,
      disable_web_page_preview: true,
    }),
  });
  if (!tg.ok) return json({ ok: false, error: m.send }, 502);
  return json({ ok: true });
}

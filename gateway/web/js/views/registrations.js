import { listMine } from "../api.js";
import { el, formatDate } from "../dom.js";

function registrationCard(registration) {
  return el(
    "article",
    { className: "card row" },
    el(
      "div",
      {},
      el("h2", {}, registration.titulo),
      el("p", {}, formatDate(registration.inicio)),
    ),
    el(
      "p",
      { className: "good" },
      `Confirmada el ${formatDate(registration.confirmada_en)}`,
    ),
  );
}

export async function registrationsView() {
  const { inscripciones: registrations } = await listMine();
  const cards = registrations.map(registrationCard);
  return el(
    "section",
    {},
    el("h1", {}, "Mis inscripciones"),
    ...(cards.length ? cards : [el("p", {}, "Todavía no tienes inscripciones")]),
  );
}

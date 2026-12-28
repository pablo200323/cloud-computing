import { confirmPlace, listMine } from "../api.js";
import {
  actionButton,
  countdown,
  el,
  formatDate,
  showNotice,
} from "../dom.js";

function holdCard(hold) {
  const status = el("p");
  const action = el("div");

  const showExpired = () => {
    status.replaceChildren(
      el("span", { className: "bad" }, "La reserva ha caducado"),
    );
    action.replaceChildren(
      el(
        "a",
        {
          className: "button secondary",
          href: `#/actividades/${hold.actividad_id}`,
        },
        "Volver a reservar",
      ),
    );
  };

  action.append(
    actionButton("Confirmar", async () => {
      await confirmPlace(hold.actividad_id);
      showNotice("Inscripción confirmada");
      location.hash = "#/inscripciones";
    }),
  );
  status.append("Caduca en ", countdown(hold.expira_en, showExpired));

  return el(
    "article",
    { className: "card row" },
    el(
      "div",
      {},
      el("h2", {}, hold.titulo),
      el("p", {}, formatDate(hold.inicio)),
      status,
    ),
    action,
  );
}

export async function holdsView() {
  const { retenciones: holds } = await listMine();
  const cards = holds.map(holdCard);
  return el(
    "section",
    {},
    el("h1", {}, "Mis reservas"),
    ...(cards.length ? cards : [el("p", {}, "No tienes reservas pendientes")]),
  );
}

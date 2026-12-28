import { getActivity, getAvailability, holdPlace, listMine } from "../api.js";
import { actionButton, el, formatDate, showNotice } from "../dom.js";
import { getUser } from "../session.js";

async function participantAction(activity, freePlaces) {
  const mine = await listMine();
  const isThis = (item) => item.actividad_id === activity.id;
  if (mine.inscripciones.some(isThis)) {
    return el("p", { className: "good" }, "Ya estás inscrito");
  }
  if (mine.retenciones.some(isThis)) {
    return el(
      "a",
      { className: "button", href: "#/reservas" },
      "Confirmar mi reserva",
    );
  }

  const now = new Date();
  if (now < new Date(activity.apertura_inscripcion)) {
    return el("p", {}, "Las inscripciones todavía no se han abierto");
  }
  if (now >= new Date(activity.cierre_inscripcion)) {
    return el("p", {}, "Las inscripciones ya se han cerrado");
  }
  if (freePlaces === 0) return el("p", {}, "No quedan plazas libres");

  return actionButton("Reservar plaza", async () => {
    await holdPlace(activity.id);
    showNotice("Plaza reservada. Confírmala antes de que caduque");
    location.hash = "#/reservas";
  });
}

export async function activityView(id) {
  const [activity, availability] = await Promise.all([
    getActivity(id),
    getAvailability(id),
  ]);
  const free = availability.plazas_libres;
  const details = [
    ["Categoría", activity.categoria],
    ["Lugar", activity.lugar],
    ["Inicio", formatDate(activity.inicio)],
    ["Fin", formatDate(activity.fin)],
    ["Apertura de inscripciones", formatDate(activity.apertura_inscripcion)],
    ["Cierre de inscripciones", formatDate(activity.cierre_inscripcion)],
    ["Plazas libres", `${free} de ${activity.aforo}`],
  ];
  return el(
    "section",
    {},
    el("p", {}, el("a", { href: "#/actividades" }, "← Actividades")),
    el("h1", {}, activity.titulo),
    el(
      "div",
      { className: "card" },
      el("p", {}, activity.descripcion),
      el(
        "dl",
        {},
        ...details.flatMap(([name, value]) => [
          el("dt", {}, name),
          el("dd", {}, value),
        ]),
      ),
      getUser().rol === "PARTICIPANTE"
        ? await participantAction(activity, free)
        : null,
    ),
  );
}

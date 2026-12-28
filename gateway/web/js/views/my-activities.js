import { listMyActivities, publishActivity } from "../api.js";
import { actionButton, el, formatDate, showNotice } from "../dom.js";

const STATUS = {
  BORRADOR: "Borrador",
  PUBLICADA: "Publicada",
  CANCELADA: "Cancelada",
};

function activityCard(activity, reload) {
  const publish = async () => {
    if (!confirm("Una actividad publicada no puede volver a borrador. ¿Publicar?")) {
      return;
    }
    await publishActivity(activity.id);
    showNotice("Actividad publicada");
    await reload();
  };
  return el(
    "article",
    { className: "card row" },
    el(
      "div",
      {},
      el("h2", {}, activity.titulo),
      el("p", {}, `${formatDate(activity.inicio)} · ${activity.lugar}`),
      el(
        "p",
        { className: "muted" },
        `${STATUS[activity.estado]} · Aforo: ${activity.aforo}`,
      ),
    ),
    activity.estado === "BORRADOR" ? actionButton("Publicar", publish) : null,
  );
}

export async function myActivitiesView() {
  const list = el("div");

  async function load() {
    const activities = await listMyActivities();
    const cards = activities.map((activity) => activityCard(activity, load));
    list.replaceChildren(
      ...(cards.length ? cards : [el("p", {}, "Todavía no has creado ninguna")]),
    );
  }

  await load();
  return el("section", {}, el("h1", {}, "Mis actividades"), list);
}

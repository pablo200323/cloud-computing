import { getAvailability, listActivities } from "../api.js";
import { el, field, formatDate, run } from "../dom.js";

async function describePlaces(activity) {
  try {
    const { plazas_libres: free } = await getAvailability(activity.id);
    return `Plazas libres: ${free} de ${activity.aforo}`;
  } catch {
    // The rest of the list is still useful without this number
    return "Plazas no disponibles ahora";
  }
}

async function activityCard(activity) {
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
        `${activity.categoria} · ${await describePlaces(activity)}`,
      ),
    ),
    el(
      "a",
      { className: "button secondary", href: `#/actividades/${activity.id}` },
      "Ver detalle",
    ),
  );
}

function readFilters(form) {
  const { categoria, desde, hasta } = form.elements;
  const filters = {};
  if (categoria.value.trim()) filters.categoria = categoria.value.trim();
  // The whole day counts, in the user's time zone
  if (desde.value) {
    filters.desde = new Date(`${desde.value}T00:00:00`).toISOString();
  }
  if (hasta.value) {
    filters.hasta = new Date(`${hasta.value}T23:59:59`).toISOString();
  }
  return filters;
}

export async function activitiesView() {
  const list = el("div");
  const button = el("button", {}, "Filtrar");
  const errorBox = el("p", { className: "bad", role: "alert" });
  const form = el(
    "form",
    { className: "card" },
    el(
      "div",
      { className: "fields" },
      field("Categoría", { type: "text", name: "categoria" }),
      field("Desde", { type: "date", name: "desde" }),
      field("Hasta", { type: "date", name: "hasta" }),
    ),
    errorBox,
    el("div", {}, button),
  );

  async function load() {
    const activities = await listActivities(readFilters(form));
    const cards = await Promise.all(activities.map(activityCard));
    list.replaceChildren(
      ...(cards.length ? cards : [el("p", {}, "No hay actividades")]),
    );
  }

  form.onsubmit = (event) => {
    event.preventDefault();
    run(button, errorBox, load);
  };
  await load();
  return el("section", {}, el("h1", {}, "Actividades"), form, list);
}

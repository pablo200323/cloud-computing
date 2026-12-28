import { createActivity } from "../api.js";
import { el, field, run, showNotice } from "../dom.js";

const DATES = ["inicio", "fin", "apertura_inscripcion", "cierre_inscripcion"];

function readActivity(form) {
  const activity = Object.fromEntries(new FormData(form));
  activity.aforo = Number(activity.aforo);
  for (const name of DATES) {
    // The form has the local time, and the API needs the time zone too
    activity[name] = new Date(activity[name]).toISOString();
  }
  return activity;
}

export function newActivityView() {
  const text = (name) => ({ type: "text", name, required: true });
  const date = (name) => ({ type: "datetime-local", name, required: true });
  const button = el("button", {}, "Guardar borrador");
  const errorBox = el("p", { className: "bad", role: "alert" });
  const form = el(
    "form",
    { className: "card" },
    field("Título", text("titulo")),
    field("Descripción", { name: "descripcion", required: true, rows: 3 }),
    el(
      "div",
      { className: "fields" },
      field("Categoría", text("categoria")),
      field("Lugar", text("lugar")),
      field("Aforo", { type: "number", name: "aforo", min: 1, required: true }),
    ),
    el(
      "div",
      { className: "fields" },
      field("Inicio", date("inicio")),
      field("Fin", date("fin")),
    ),
    el(
      "div",
      { className: "fields" },
      field("Apertura de inscripciones", date("apertura_inscripcion")),
      field("Cierre de inscripciones", date("cierre_inscripcion")),
    ),
    errorBox,
    el("div", {}, button),
  );
  form.onsubmit = (event) => {
    event.preventDefault();
    run(button, errorBox, async () => {
      await createActivity(readActivity(form));
      showNotice("Borrador guardado. Publícalo para que se pueda reservar");
      location.hash = "#/mis-actividades";
    });
  };
  return el("section", {}, el("h1", {}, "Crear actividad"), form);
}

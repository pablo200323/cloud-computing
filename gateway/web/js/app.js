import { el, showNotice } from "./dom.js";
import { clearUser, getUser } from "./session.js";
import { activitiesView } from "./views/activities.js";
import { activityView } from "./views/activity.js";
import { holdsView } from "./views/holds.js";
import { loginView } from "./views/login.js";
import { myActivitiesView } from "./views/my-activities.js";
import { newActivityView } from "./views/new-activity.js";
import { noticesView } from "./views/notices.js";
import { registrationsView } from "./views/registrations.js";
import { usersView } from "./views/users.js";

const activities = ["actividades", "Actividades", activitiesView];
const MENUS = {
  PARTICIPANTE: [
    activities,
    ["reservas", "Mis reservas", holdsView],
    ["inscripciones", "Mis inscripciones", registrationsView],
    ["avisos", "Avisos", noticesView],
  ],
  ORGANIZADOR: [
    activities,
    ["mis-actividades", "Mis actividades", myActivitiesView],
    ["crear", "Crear actividad", newActivityView],
  ],
  ADMINISTRADOR: [activities, ["usuarios", "Usuarios", usersView]],
};
const ROLES = {
  PARTICIPANTE: "Participante",
  ORGANIZADOR: "Organizador",
  ADMINISTRADOR: "Administrador",
};

const view = document.querySelector("#view");

async function show(createView) {
  const content = el("div", {}, el("p", { className: "muted" }, "Cargando…"));
  view.replaceChildren(content);
  try {
    // If the user moves on before it loads, content is no longer on the page
    content.replaceChildren(await createView());
  } catch (error) {
    const retry = el("button", { type: "button" }, "Reintentar");
    retry.onclick = () => show(createView);
    const message = el("p", { className: "bad", role: "alert" }, error.message);
    content.replaceChildren(
      el("div", { className: "card row" }, message, retry),
    );
  }
}

function drawHeader(user, current) {
  document.querySelector("#header").hidden = !user;
  if (!user) return;
  document.querySelector("#user").textContent =
    `${user.nombre} · ${ROLES[user.rol]}`;
  const links = MENUS[user.rol].map(([path, label]) => {
    const link = el("a", { href: `#/${path}` }, label);
    if (path === current) link.setAttribute("aria-current", "page");
    return link;
  });
  document.querySelector("#menu").replaceChildren(...links);
}

function route() {
  const user = getUser();
  const [path, id] = location.hash.replace("#/", "").split("/");
  drawHeader(user, path);
  if (!user) return show(loginView);

  const entry = MENUS[user.rol].find(([name]) => name === path);
  if (!entry) {
    location.replace("#/actividades");
    return;
  }
  const isDetail = path === "actividades" && id;
  return show(isDetail ? () => activityView(id) : entry[2]);
}

window.addEventListener("hashchange", () => {
  route();
  window.scrollTo(0, 0);
});
// A notice belongs to one view, so the next click removes it
document.addEventListener("click", () => showNotice(""), { capture: true });
document.querySelector("#log-out").onclick = () => {
  clearUser();
  location.hash = "";
};
route();

import { changeRole, listUsers } from "../api.js";
import { actionButton, el, showNotice } from "../dom.js";

const ROLES = {
  PARTICIPANTE: "Participante",
  ORGANIZADOR: "Organizador",
  ADMINISTRADOR: "Administrador",
};

function roleButton(user, reload) {
  if (user.rol === "ADMINISTRADOR") return null;
  const isOrganizer = user.rol === "ORGANIZADOR";
  const change = async () => {
    await changeRole(user.id, isOrganizer ? "PARTICIPANTE" : "ORGANIZADOR");
    showNotice(`Rol de ${user.nombre} actualizado`);
    await reload();
  };
  return actionButton(
    isOrganizer ? "Quitar organizador" : "Hacer organizador",
    change,
    "secondary",
  );
}

export async function usersView() {
  const list = el("div");

  async function load() {
    const cards = (await listUsers()).map((user) =>
      el(
        "article",
        { className: "card row" },
        el(
          "div",
          {},
          el("h2", {}, user.nombre),
          el("p", { className: "muted" }, `${user.email} · ${ROLES[user.rol]}`),
        ),
        roleButton(user, load),
      ),
    );
    list.replaceChildren(...cards);
  }

  await load();
  return el("section", {}, el("h1", {}, "Usuarios"), list);
}

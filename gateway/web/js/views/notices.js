import { listNotices } from "../api.js";
import { actionButton, el, formatDate } from "../dom.js";

function noticeCard(notice) {
  return el(
    "article",
    { className: "card" },
    el("p", {}, notice.mensaje),
    el("p", { className: "muted" }, formatDate(notice.fecha)),
  );
}

export async function noticesView() {
  const list = el("div");

  async function load() {
    const cards = (await listNotices()).map(noticeCard);
    list.replaceChildren(
      ...(cards.length ? cards : [el("p", {}, "No tienes avisos")]),
    );
  }

  await load();
  return el(
    "section",
    {},
    el(
      "div",
      { className: "row" },
      el("h1", {}, "Avisos"),
      actionButton("Actualizar", load, "secondary"),
    ),
    list,
  );
}

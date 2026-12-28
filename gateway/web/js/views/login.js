import { logIn } from "../api.js";
import { el, field, run } from "../dom.js";
import { saveUser } from "../session.js";

export function loginView() {
  const email = field("Email", {
    type: "email",
    name: "email",
    required: true,
    autocomplete: "email",
  });
  const button = el("button", {}, "Entrar");
  const errorBox = el("p", { className: "bad", role: "alert" });
  const form = el(
    "form",
    { className: "card login" },
    el("h1", {}, "Inscripciones"),
    email,
    errorBox,
    button,
  );
  form.onsubmit = (event) => {
    event.preventDefault();
    run(button, errorBox, async () => {
      saveUser(await logIn(form.elements.email.value));
      location.hash = "#/actividades";
    });
  };
  return form;
}

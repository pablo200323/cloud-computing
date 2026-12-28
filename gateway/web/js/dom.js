// Strings are added as text, never as HTML, so users can't inject code
export function el(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  Object.assign(element, attributes);
  element.append(...children.filter((child) => child != null));
  return element;
}

const dateFormat = new Intl.DateTimeFormat("es", {
  dateStyle: "medium",
  timeStyle: "short",
});

export const formatDate = (date) => dateFormat.format(new Date(date));

export function field(label, attributes) {
  const tag = attributes.type ? "input" : "textarea";
  return el("label", {}, label, el(tag, attributes));
}

export function showNotice(message) {
  const notice = document.querySelector("#notice");
  notice.textContent = message;
  notice.hidden = !message;
}

// Runs an action once at a time and shows its error next to the button
export async function run(button, errorBox, action) {
  button.disabled = true;
  errorBox.textContent = "";
  try {
    await action();
  } catch (error) {
    errorBox.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

export function actionButton(label, action, className = "") {
  const errorBox = el("span", { className: "bad", role: "alert" });
  const button = el("button", { type: "button", className }, label);
  button.onclick = () => run(button, errorBox, action);
  return el("div", { className: "row" }, errorBox, button);
}

export function countdown(until, onEnd) {
  const text = el("span");
  const update = () => {
    const seconds = Math.ceil((new Date(until) - Date.now()) / 1000);
    if (seconds <= 0) {
      clearInterval(timer);
      onEnd();
      return;
    }
    const rest = String(seconds % 60).padStart(2, "0");
    text.textContent = `${Math.floor(seconds / 60)}:${rest}`;
  };
  const timer = setInterval(() => {
    // The view is gone, so there is nothing left to update
    if (text.isConnected) update();
    else clearInterval(timer);
  }, 1000);
  update();
  return text;
}

import { getUser } from "./session.js";

async function request(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  const user = getUser();
  if (user) headers["X-Usuario-Id"] = user.id;

  let response;
  let data;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers,
      body: body && JSON.stringify(body),
    });
    data = await response.json();
  } catch {
    throw new Error("No se puede conectar con el sistema");
  }
  if (!response.ok) throw new Error(data.error.mensaje);
  return data;
}

export const logIn = (email) => request("POST", "/sesiones", { email });

export const listActivities = (filters) =>
  request("GET", `/actividades?${new URLSearchParams(filters)}`);
export const getActivity = (id) => request("GET", `/actividades/${id}`);
export const getAvailability = (id) =>
  request("GET", `/actividades/${id}/disponibilidad`);

export const listMyActivities = () => request("GET", "/mis-actividades");
export const createActivity = (activity) =>
  request("POST", "/actividades", activity);
export const publishActivity = (id) =>
  request("POST", `/actividades/${id}/publicar`);

export const holdPlace = (id) =>
  request("POST", `/actividades/${id}/retenciones`);
export const confirmPlace = (id) =>
  request("POST", `/actividades/${id}/inscripciones`);
export const listMine = () => request("GET", "/inscripciones");
export const listNotices = () => request("GET", "/notificaciones");

export const listUsers = () => request("GET", "/usuarios");
export const changeRole = (id, rol) =>
  request("PATCH", `/usuarios/${id}/rol`, { rol });

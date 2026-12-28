const KEY = "user";

// sessionStorage is separate in each tab, so two users can be open at once
export function getUser() {
  return JSON.parse(sessionStorage.getItem(KEY));
}

export function saveUser(user) {
  sessionStorage.setItem(KEY, JSON.stringify(user));
}

export function clearUser() {
  sessionStorage.removeItem(KEY);
}

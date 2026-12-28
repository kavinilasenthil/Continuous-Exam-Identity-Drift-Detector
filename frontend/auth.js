const API_BASE = 'https://127.0.0.1:5000';

function saveSession(token, role, name) {
  sessionStorage.setItem('token', token);
  sessionStorage.setItem('role', role);
  sessionStorage.setItem('name', name);
}

function clearSession() {
  sessionStorage.clear();
}

function logout() {
  clearSession();
  window.location.href = 'login.html';
}

// Sends the user to the login page unless they are logged in with the right role.
function requireRole(role) {
  if (sessionStorage.getItem('token') === null || sessionStorage.getItem('role') !== role) {
    window.location.href = 'login.html';
  }
}

// Like fetch(), but adds the login token and handles an expired login.
async function authFetch(path, options = {}) {
  const token = sessionStorage.getItem('token');
  if (token === null) {
    window.location.href = 'login.html';
    throw new Error('Not logged in');
  }
  const headers = Object.assign({}, options.headers, { 'Authorization': 'Bearer ' + token });
  const response = await fetch(API_BASE + path, Object.assign({}, options, { headers: headers }));
  if (response.status === 401) {
    clearSession();
    window.location.href = 'login.html';
    throw new Error('Session expired');
  }
  return response;
}
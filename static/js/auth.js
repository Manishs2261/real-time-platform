let refreshPromise = null;

function getAccessToken() {
  return localStorage.getItem("access_token");
}

function getRefreshToken() {
  return localStorage.getItem("refresh_token");
}

function logout() {
  localStorage.clear();
  window.location.href = "/login/";
}

async function refreshAccessToken() {
  // Agar pehle se refresh chal raha hai, toh usi ka wait karo (duplicate calls roko)
  if (refreshPromise) {
    return refreshPromise;
  }

  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    logout();
    return null;
  }

  refreshPromise = (async () => {
    try {
      const res = await fetch("/api/account/token/refresh/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh: refreshToken }),
      });

      if (!res.ok) {
        logout();
        return null;
      }

      const data = await res.json();
      localStorage.setItem("access_token", data.access);
      if (data.refresh) {
        localStorage.setItem("refresh_token", data.refresh);
      }
      return data.access;
    } catch {
      logout();
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

async function fetchWithAuth(url, options = {}) {
  const token = getAccessToken();
  if (!token) {
    logout();
    throw new Error("No access token");
  }

  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
    "Authorization": `Bearer ${token}`,
  };

  let res = await fetch(url, { ...options, headers });

  // Agar access token expire (401) ho gaya, toh silently refresh karke retry karo
  if (res.status === 401) {
    const newToken = await refreshAccessToken();
    if (!newToken) return res;

    headers["Authorization"] = `Bearer ${newToken}`;
    res = await fetch(url, { ...options, headers });
  }

  return res;
}
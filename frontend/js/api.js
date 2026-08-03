const API_URL = "http://localhost:8000";

async function request(path, options = {}) {
    const token = localStorage.getItem("authToken");
    const headers = {
        ...(options.headers || {}),
    };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    const response = await fetch(`${API_URL}${path}`, {
        ...options,
        headers,
    });

    if (!response.ok) {
        const errorText = await response.text();
        throw new Error(errorText || "Request failed");
    }

    return response.headers.get("content-type")?.includes("application/json")
        ? response.json()
        : response.text();
}

async function login(username, password) {
    return request("/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
    });
}

async function getDashboardData() {
    return request("/api/dashboard/summary");
}

async function getConversations() {
    return request("/api/conversations");
}

async function getOrders() {
    return request("/api/orders");
}

async function getBookings() {
    return request("/api/bookings");
}

async function getAnalytics() {
    return request("/api/analytics");
}

async function checkAPI() {
    try {
        return request("/api/whatsapp/health");
    } catch (error) {
        return { status: "error", message: error.message };
    }
}

window.login = login;
window.getDashboardData = getDashboardData;
window.getConversations = getConversations;
window.getOrders = getOrders;
window.getBookings = getBookings;
window.getAnalytics = getAnalytics;
window.checkAPI = checkAPI;
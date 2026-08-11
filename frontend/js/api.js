// ============================================================
// AI ASSISTANT PRO
// API CLIENT
// ============================================================

(function () {

    "use strict";


    function getBaseUrl() {

        if (
            window.CONFIG &&
            window.CONFIG.API_BASE_URL
        ) {

            return window.CONFIG.API_BASE_URL;

        }

        return "http://127.0.0.1:8000/api";
    }


    function getToken() {

        return (
            localStorage.getItem("authToken") ||
            localStorage.getItem("token") ||
            ""
        );
    }


    async function request(
        endpoint,
        options = {}
    ) {

        const token = getToken();

        const headers = {
            "Content-Type": "application/json",
            ...(options.headers || {})
        };


        if (token) {

            headers["Authorization"] =
                `Bearer ${token}`;

        }

        let cleanEndpoint = endpoint;
        if (cleanEndpoint.startsWith("/api/")) {
            cleanEndpoint = cleanEndpoint.substring(4);
        } else if (cleanEndpoint === "/api") {
            cleanEndpoint = "";
        }

        if (!cleanEndpoint.startsWith("/")) {
            cleanEndpoint = "/" + cleanEndpoint;
        }

        const url =
            `${getBaseUrl()}${cleanEndpoint}`;


        let response;


        try {

            response = await fetch(
                url,
                {
                    ...options,
                    headers
                }
            );

        } catch (error) {

            console.error(
                "Backend connection failed:",
                error
            );

            throw new Error(
                "Could not connect to the backend."
            );
        }


        let data = null;


        try {

            data = await response.json();

        } catch {

            data = null;

        }


        if (response.status === 401) {

            localStorage.removeItem(
                "authToken"
            );

            localStorage.removeItem(
                "token"
            );

            localStorage.removeItem(
                "user"
            );

            if (
                !window.location.pathname
                    .toLowerCase()
                    .includes("login")
            ) {

                window.location.href =
                    "login.html";

            }

            throw new Error(
                "Authentication required."
            );
        }


        if (!response.ok) {

            const message =
                data?.detail ||
                data?.message ||
                `Request failed (${response.status})`;

            throw new Error(message);
        }


        return data;
    }


    // ========================================================
    // LOGIN
    // ========================================================

    async function login(
        username,
        password
    ) {

        return request(
            "/login",
            {
                method: "POST",

                body: JSON.stringify({
                    username,
                    password
                })
            }
        );
    }


    // ========================================================
    // DASHBOARD
    // ========================================================

    async function getDashboardSummary() {

        return request(
            "/dashboard/summary"
        );
    }


    // ========================================================
    // CONVERSATIONS
    // ========================================================

    async function getConversations() {

        return request(
            "/conversations"
        );
    }


    // ========================================================
    // ORDERS
    // ========================================================

    async function getOrders() {

        return request(
            "/orders"
        );
    }


    // ========================================================
    // BOOKINGS
    // ========================================================

    async function getBookings() {

        return request(
            "/bookings"
        );
    }


    // ========================================================
    // CUSTOMERS
    // ========================================================

    async function getCustomers() {

        return request(
            "/customers"
        );
    }


    async function getCustomer(
        customerId
    ) {

        return request(
            `/customers/${customerId}`
        );
    }


    // ========================================================
    // SETTINGS
    // ========================================================

    async function getSettings() {

        return request(
            "/settings"
        );
    }

    async function updateSettings(settingsData) {

        return request(
            "/settings",
            {
                method: "POST",
                body: JSON.stringify(settingsData)
            }
        );
    }


    // ========================================================
    // ANALYTICS
    // ========================================================

    async function getAnalytics() {

        return request(
            "/analytics"
        );
    }


    // ========================================================
    // HEALTH
    // ========================================================

    async function getHealth() {

        const base =
            window.CONFIG?.API_URL ||
            "http://127.0.0.1:8000";

        const response =
            await fetch(
                `${base}/health`
            );

        return response.json();
    }


    // ========================================================
    // EXPORT
    // ========================================================

    window.apiRequest = request;

    window.api = {

        request,

        login,

        getDashboardSummary,

        getConversations,

        getOrders,

        getBookings,

        getCustomers,

        getCustomer,

        getSettings,

        updateSettings,

        getAnalytics,

        getHealth

    };


})();
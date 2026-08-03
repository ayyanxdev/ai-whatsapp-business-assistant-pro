document.addEventListener("DOMContentLoaded", async () => {
    if (!localStorage.getItem("authToken")) {
        window.location.href = "login.html";
        return;
    }

    const user = JSON.parse(localStorage.getItem("user") || "null");
    const profileName = document.getElementById("profileName");
    if (profileName) {
        profileName.textContent = user?.username ? user.username.toUpperCase() : "Admin";
    }

    const logoutButton = document.getElementById("logoutButton");
    if (logoutButton) {
        logoutButton.addEventListener("click", () => {
            localStorage.removeItem("user");
            localStorage.removeItem("authToken");
            window.location.href = "login.html";
        });
    }

    const businessName = document.getElementById("businessName");
    if (businessName) {
        businessName.textContent = user?.business_name || "AI assistant ready";
    }

    try {
        const data = await window.getDashboardData();
        document.getElementById("messagesValue").textContent = data.messages;
        document.getElementById("responsesValue").textContent = data.responses;
        document.getElementById("ordersValue").textContent = data.orders;
        document.getElementById("bookingsValue").textContent = data.bookings;
        document.getElementById("customersValue").textContent = data.customers;
        document.getElementById("conversationsValue").textContent = data.conversations;
        if (businessName) {
            businessName.textContent = data.business_name;
        }
    } catch (error) {
        console.error("Dashboard error:", error);
    }
});

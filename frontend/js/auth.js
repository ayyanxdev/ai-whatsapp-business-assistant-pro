document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("loginForm");
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const errorBox = document.getElementById("error");

    if (!form) {
        return;
    }

    form.addEventListener("submit", async function (event) {
        event.preventDefault();

        const username = usernameInput.value.trim();
        const password = passwordInput.value.trim();

        errorBox.textContent = "";

        if (!username || !password) {
            errorBox.textContent = "Please enter both username and password.";
            return;
        }

        try {
            const data = await window.login(username, password);
            localStorage.setItem("user", JSON.stringify(data.user));
            localStorage.setItem("authToken", data.token);
            window.location.href = "dashboard.html";
        } catch (error) {
            errorBox.textContent = error.message.includes("401") || error.message.includes("Invalid")
                ? "Invalid username or password."
                : "Could not connect to the backend. Make sure FastAPI is running on localhost:8000.";
        }
    });
});

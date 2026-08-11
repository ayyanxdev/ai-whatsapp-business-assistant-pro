"use strict";

(function () {

    document.addEventListener("DOMContentLoaded", function () {

        // ============================================================
        // GLOBAL AUTH CHECK
        // ============================================================

        const currentPage =
            window.location.pathname
                .split("/")
                .pop()
                .toLowerCase();

        const publicPages = [
            "",
            "index.html",
            "login.html"
        ];

        if (
            !publicPages.includes(currentPage) &&
            typeof window.requireAuth === "function"
        ) {
            if (!window.requireAuth()) {
                return;
            }
        }


        // ============================================================
        // GLOBAL LOGOUT BUTTONS
        // ============================================================

        const logoutButtons =
            document.querySelectorAll(
                "[data-action='logout'], #logoutBtn, .logout-btn"
            );

        logoutButtons.forEach(function (button) {

            button.addEventListener(
                "click",
                function (event) {

                    event.preventDefault();

                    if (
                        typeof window.logout === "function"
                    ) {
                        window.logout();
                    }

                }
            );

        });


        // ============================================================
        // DISPLAY CURRENT USER
        // ============================================================

        const userData =
            localStorage.getItem("user");

        if (userData) {

            try {

                const user =
                    JSON.parse(userData);

                const userName =
                    user?.name ||
                    user?.username ||
                    user?.email ||
                    "User";

                const userElements =
                    document.querySelectorAll(
                        "[data-user-name], #userName, .user-name"
                    );

                userElements.forEach(function (element) {

                    element.textContent =
                        userName;

                });

            } catch (error) {

                console.error(
                    "Could not read stored user data:",
                    error
                );

            }

        }

    });

})();
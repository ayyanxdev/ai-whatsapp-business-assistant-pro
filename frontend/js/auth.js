// ============================================================
// AI ASSISTANT PRO
// AUTHENTICATION
// ============================================================

(function () {

    "use strict";


    // ========================================================
    // LOGIN PAGE
    // ========================================================

    document.addEventListener(
        "DOMContentLoaded",
        function () {

            const form =
                document.getElementById(
                    "loginForm"
                );


            if (!form) {

                return;

            }


            const usernameInput =
                document.getElementById(
                    "username"
                );


            const passwordInput =
                document.getElementById(
                    "password"
                );


            const errorBox =
                document.getElementById(
                    "error"
                );


            const submitButton =
                form.querySelector(
                    "button[type='submit']"
                );


            form.addEventListener(
                "submit",
                async function (event) {

                    event.preventDefault();


                    const username =
                        usernameInput.value.trim();


                    const password =
                        passwordInput.value.trim();


                    errorBox.textContent =
                        "";


                    if (
                        !username ||
                        !password
                    ) {

                        errorBox.textContent =
                            "Please enter both username and password.";

                        return;

                    }


                    const originalText =
                        submitButton
                            ? submitButton.textContent
                            : "";


                    if (submitButton) {

                        submitButton.disabled =
                            true;

                        submitButton.textContent =
                            "Connecting...";

                    }


                    try {

                        const data =
                            await window.api.login(
                                username,
                                password
                            );


                        localStorage.setItem(
                            "authToken",
                            data.token
                        );


                        localStorage.setItem(
                            "user",
                            JSON.stringify(
                                data.user
                            )
                        );


                        window.location.href =
                            "dashboard.html";


                    } catch (error) {

                        console.error(
                            "Login error:",
                            error
                        );


                        errorBox.textContent =
                            error.message ||
                            "Unable to connect to the backend.";


                    } finally {

                        if (submitButton) {

                            submitButton.disabled =
                                false;

                            submitButton.textContent =
                                originalText ||
                                "Enter Dashboard";

                        }

                    }

                }
            );

        }
    );


    // ========================================================
    // AUTH GUARD
    // ========================================================

    window.requireAuth =
        function () {

            const token =
                localStorage.getItem(
                    "authToken"
                );


            if (!token) {

                window.location.href =
                    "login.html";

                return false;

            }


            return true;
        };


    // ========================================================
    // LOGOUT
    // ========================================================

    window.logout =
        function () {

            localStorage.removeItem(
                "authToken"
            );

            localStorage.removeItem(
                "token"
            );

            localStorage.removeItem(
                "user"
            );


            window.location.href =
                "login.html";
        };


})();
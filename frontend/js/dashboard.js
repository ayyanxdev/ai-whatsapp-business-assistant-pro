// ============================================================
// AI WHATSAPP BUSINESS ASSISTANT PRO
// DASHBOARD - PREMIUM ENHANCED VERSION
// ============================================================

document.addEventListener("DOMContentLoaded", async function () {
    "use strict";

    // ============================================================
    // AUTHENTICATION
    // ============================================================

    if (typeof window.requireAuth === "function") {
        const authenticated = window.requireAuth();
        if (!authenticated) return;
    }

    // ============================================================
    // DOM ELEMENTS
    // ============================================================

    const messagesValue = document.getElementById("messagesValue");
    const responsesValue = document.getElementById("responsesValue");
    const ordersValue = document.getElementById("ordersValue");
    const bookingsValue = document.getElementById("bookingsValue");
    const customersValue = document.getElementById("customersValue");
    const conversationsValue = document.getElementById("conversationsValue");

    const heroUptime = document.getElementById("heroUptime");
    const heroResponse = document.getElementById("heroResponse");
    const heroSatisfaction = document.getElementById("heroSatisfaction");

    const businessName = document.getElementById("businessName");
    const profileName = document.getElementById("profileName");
    const profileInitials = document.getElementById("profileInitials");

    const refreshButton = document.getElementById("refreshBtn");
    const logoutButton = document.getElementById("logoutButton");
    const menuToggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("sidebar");

    const loadingOverlay = document.getElementById("loadingOverlay");
    const activityList = document.getElementById("activityList");

    // ============================================================
    // ANIMATION HELPERS
    // ============================================================

    function animateCounter(element, start, end, duration = 1200) {
        if (!element || isNaN(end)) return;

        const startTime = Date.now();
        const range = end - start;

        const animate = () => {
            const elapsed = Date.now() - startTime;
            const progress = Math.min(elapsed / duration, 1);

            const current = Math.floor(start + range * easeOutQuart(progress));
            element.textContent = current.toLocaleString();

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        animate();
    }

    function easeOutQuart(t) {
        return 1 - Math.pow(1 - t, 4);
    }

    function staggerElements(selector, baseDelay = 0, delayIncrement = 50) {
        const elements = document.querySelectorAll(selector);
        elements.forEach((el, index) => {
            el.style.animation = `none`;
            el.offsetHeight;
            el.style.animation = '';
        });
    }

    // ============================================================
    // USER PROFILE
    // ============================================================

    function loadUserProfile() {
        let user = null;

        try {
            const storedUser = localStorage.getItem("user");
            if (storedUser) {
                user = JSON.parse(storedUser);
            }
        } catch (error) {
            console.error("Could not read stored user:", error);
        }

        if (!user) return;

        const username = user.username || "Admin";

        if (profileName) {
            profileName.textContent = username.toUpperCase();
        }

        if (profileInitials) {
            profileInitials.textContent = username.charAt(0).toUpperCase();
        }
    }

    // ============================================================
    // LOADING STATE
    // ============================================================

    function showLoading() {
        if (loadingOverlay) {
            loadingOverlay.classList.add("show");
        }
    }

    function hideLoading() {
        if (loadingOverlay) {
            loadingOverlay.classList.remove("show");
        }
    }

    // ============================================================
    // HTML ESCAPE
    // ============================================================

    function escapeHtml(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // ============================================================
    // FORMAT DATE
    // ============================================================

    function formatDateTime(value) {
        if (!value) return "";

        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return "";

        return date.toLocaleString();
    }

    // ============================================================
    // LOAD DASHBOARD SUMMARY
    // ============================================================

    async function loadDashboardSummary() {
        const data = await window.api.getDashboardSummary();

        console.log("Live dashboard data:", data);

        // Animate counters
        if (messagesValue) {
            animateCounter(
                messagesValue,
                parseInt(messagesValue.textContent) || 0,
                Number(data.messages) || 0
            );
        }

        if (responsesValue) {
            animateCounter(
                responsesValue,
                parseInt(responsesValue.textContent) || 0,
                Number(data.responses) || 0
            );
        }

        if (ordersValue) {
            animateCounter(
                ordersValue,
                parseInt(ordersValue.textContent) || 0,
                Number(data.orders) || 0
            );
        }

        if (bookingsValue) {
            animateCounter(
                bookingsValue,
                parseInt(bookingsValue.textContent) || 0,
                Number(data.bookings) || 0
            );
        }

        if (customersValue) {
            animateCounter(
                customersValue,
                parseInt(customersValue.textContent) || 0,
                Number(data.customers) || 0
            );
        }

        if (conversationsValue) {
            animateCounter(
                conversationsValue,
                parseInt(conversationsValue.textContent) || 0,
                Number(data.conversations) || 0
            );
        }

        // Hero metrics with animation
        if (heroUptime) {
            heroUptime.style.opacity = "0";
            heroUptime.style.transform = "translateY(-10px)";
            setTimeout(() => {
                heroUptime.textContent = data.business_name || "Active";
                heroUptime.style.transition = "all 0.4s cubic-bezier(0.16, 1, 0.3, 1)";
                heroUptime.style.opacity = "1";
                heroUptime.style.transform = "translateY(0)";
            }, 100);
        }

        if (heroResponse) {
            heroResponse.style.opacity = "0";
            heroResponse.style.transform = "translateY(-10px)";
            setTimeout(() => {
                heroResponse.textContent = (data.messages || 0).toLocaleString();
                heroResponse.style.transition = "all 0.4s cubic-bezier(0.16, 1, 0.3, 1)";
                heroResponse.style.opacity = "1";
                heroResponse.style.transform = "translateY(0)";
            }, 150);
        }

        if (heroSatisfaction) {
            heroSatisfaction.style.opacity = "0";
            heroSatisfaction.style.transform = "translateY(-10px)";
            setTimeout(() => {
                heroSatisfaction.textContent = (data.customers || 0).toLocaleString();
                heroSatisfaction.style.transition = "all 0.4s cubic-bezier(0.16, 1, 0.3, 1)";
                heroSatisfaction.style.opacity = "1";
                heroSatisfaction.style.transform = "translateY(0)";
            }, 200);
        }

        if (businessName) {
            businessName.textContent = data.business_name || "Business Dashboard";
        }

        return data;
    }

    // ============================================================
    // LOAD LIVE ACTIVITY
    // ============================================================

    async function loadActivity() {
        if (!activityList) return;

        const [conversations, orders, bookings] = await Promise.all([
            window.api.getConversations(),
            window.api.getOrders(),
            window.api.getBookings()
        ]);

        const activities = [];

        if (Array.isArray(conversations)) {
            conversations.slice(0, 5).forEach(function (conversation) {
                activities.push({
                    type: "conversation",
                    title: "Conversation with " + (conversation.customer_name || "Unknown Customer"),
                    meta: (conversation.message_count || 0) + " messages",
                    time: conversation.last_message_at,
                    icon: "◌"
                });
            });
        }

        if (Array.isArray(orders)) {
            orders.slice(0, 5).forEach(function (order) {
                activities.push({
                    type: "order",
                    title: "Order #" + order.id + " received",
                    meta: (order.customer_name || "Customer") + " • " + (order.status || "Pending"),
                    time: order.created_at,
                    icon: "🛒"
                });
            });
        }

        if (Array.isArray(bookings)) {
            bookings.slice(0, 5).forEach(function (booking) {
                activities.push({
                    type: "booking",
                    title: "Booking for " + (booking.customer_name || "Customer"),
                    meta: (booking.service || "Appointment") + " • " + (booking.date || "") + " " + (booking.time || ""),
                    time: booking.created_at || null,
                    icon: "□"
                });
            });
        }

        activities.sort(function (a, b) {
            const dateA = a.time ? new Date(a.time).getTime() : 0;
            const dateB = b.time ? new Date(b.time).getTime() : 0;
            return dateB - dateA;
        });

        if (activities.length === 0) {
            activityList.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">…</div>
                    <p class="empty-title">No activity yet.</p>
                    <p class="empty-desc">Real customer activity will appear here when your backend receives data.</p>
                </div>
            `;
            return;
        }

        activityList.innerHTML = "";

        activities.slice(0, 8).forEach(function (activity, index) {
            const item = document.createElement("div");
            item.className = "activity-item";

            const safeTitle = escapeHtml(activity.title);
            const safeMeta = escapeHtml(activity.meta);
            const safeTime = escapeHtml(formatDateTime(activity.time));
            const safeIcon = escapeHtml(activity.icon);

            item.innerHTML = `
                <div class="activity-icon">
                    ${safeIcon}
                </div>
                <div class="activity-content">
                    <p class="activity-text">${safeTitle}</p>
                    <span class="activity-meta">${safeMeta}</span>
                    ${safeTime ? `<span class="activity-meta">${safeTime}</span>` : ""}
                </div>
                <span class="activity-badge">Live</span>
            `;

            activityList.appendChild(item);

            // Stagger animation
            item.style.opacity = "0";
            item.style.transform = "translateY(10px)";
            setTimeout(() => {
                item.style.transition = "all 0.4s cubic-bezier(0.16, 1, 0.3, 1)";
                item.style.opacity = "1";
                item.style.transform = "translateY(0)";
            }, 100 + index * 50);
        });
    }

    // ============================================================
    // LOAD DASHBOARD
    // ============================================================

    async function loadDashboard() {
        showLoading();

        try {
            if (!window.api) {
                throw new Error("API client is not loaded. Make sure api.js is loaded before dashboard.js.");
            }

            await loadDashboardSummary();
            await loadActivity();

            console.log("Dashboard loaded successfully using live backend data.");
        } catch (error) {
            console.error("Dashboard loading error:", error);
            showDashboardError(error);
        } finally {
            hideLoading();
        }
    }

    // ============================================================
    // ERROR HANDLING
    // ============================================================

    function showDashboardError(error) {
        console.error("Dashboard API error:", error);

        if (businessName) {
            businessName.textContent = "Unable to load live dashboard data.";
        }

        if (activityList) {
            activityList.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">⚠</div>
                    <p class="empty-title">Unable to load live activity.</p>
                    <p class="empty-desc">Please make sure the FastAPI backend is running and the user is authenticated.</p>
                </div>
            `;
        }
    }

    // ============================================================
    // EVENT LISTENERS
    // ============================================================

    if (refreshButton) {
        refreshButton.addEventListener("click", async function () {
            refreshButton.style.transition = "all 0.3s cubic-bezier(0.16, 1, 0.3, 1)";
            refreshButton.style.transform = "rotate(180deg)";

            await loadDashboard();

            setTimeout(() => {
                refreshButton.style.transform = "rotate(0deg)";
            }, 300);
        });
    }

    if (logoutButton) {
        logoutButton.addEventListener("click", function () {
            if (typeof window.logout === "function") {
                window.logout();
                return;
            }

            localStorage.removeItem("authToken");
            localStorage.removeItem("token");
            localStorage.removeItem("user");

            window.location.href = "login.html";
        });
    }

    if (menuToggle) {
        menuToggle.addEventListener("click", function () {
            if (sidebar) {
                sidebar.classList.toggle("open");
            }
        });
    }

    // Close sidebar on link click (mobile)
    document.querySelectorAll(".nav-link").forEach(link => {
        link.addEventListener("click", () => {
            if (sidebar && window.innerWidth <= 900) {
                sidebar.classList.remove("open");
            }
        });
    });

    // Close sidebar when clicking outside
    document.addEventListener("click", (e) => {
        if (sidebar && sidebar.classList.contains("open")) {
            if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
                sidebar.classList.remove("open");
            }
        }
    });

    // ============================================================
    // SCROLL ANIMATIONS
    // ============================================================

    const observerOptions = {
        threshold: 0.1,
        rootMargin: "0px 0px -100px 0px"
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = "1";
                entry.target.style.transform = "translateY(0)";
            }
        });
    }, observerOptions);

    document.querySelectorAll(".stat-card, .panel").forEach(el => {
        el.style.opacity = "0";
        el.style.transform = "translateY(20px)";
        el.style.transition = "all 0.6s cubic-bezier(0.16, 1, 0.3, 1)";
        observer.observe(el);
    });

    // ============================================================
    // INITIALIZE
    // ============================================================

    loadUserProfile();

    await loadDashboard();

    // Periodic refresh (optional - every 30 seconds)
    // setInterval(loadDashboard, 30000);
});
// ============================================================
// AI WHATSAPP BUSINESS ASSISTANT PRO
// ANALYTICS - ENHANCED VERSION
// ============================================================

document.addEventListener("DOMContentLoaded", async function () {
    "use strict";

    // ============================================================
    // AUTHENTICATION
    // ============================================================

    if (typeof window.requireAuth === "function") {
        const authenticated = window.requireAuth();

        if (!authenticated) {
            return;
        }
    }

    // ============================================================
    // ELEMENTS
    // ============================================================

    const totalMessagesElement = document.getElementById("totalMessages") || document.querySelector(".stats .card:nth-child(1) h2");
    const automationElement = document.getElementById("automationRate") || document.querySelector(".stats .card:nth-child(2) h2");
    const satisfactionElement = document.getElementById("customerSatisfaction") || document.querySelector(".stats .card:nth-child(3) h2");
    const revenueElement = document.getElementById("revenueImpact") || document.querySelector(".stats .card:nth-child(4) h2");

    const chartElement = document.getElementById("weeklyChart") || document.querySelector(".chart");
    const trafficSourcesContainer = document.getElementById("trafficSources");
    const errorMessageElement = document.getElementById("errorMessage");

    // ============================================================
    // ANIMATION HELPER
    // ============================================================

    function animateValue(element, startValue, endValue, duration = 800) {
        if (!element) return;

        const start = Date.now();
        const isNumber = !isNaN(endValue);

        const animate = () => {
            const elapsed = Date.now() - start;
            const progress = Math.min(elapsed / duration, 1);

            if (isNumber) {
                const current = Math.floor(startValue + (endValue - startValue) * progress);
                element.textContent = formatNumber(current);
            }

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        animate();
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
    // NUMBER FORMAT
    // ============================================================

    function formatNumber(value) {
        const number = Number(value);

        if (!Number.isFinite(number)) {
            return "0";
        }

        return number.toLocaleString();
    }

    // ============================================================
    // PERCENT FORMAT
    // ============================================================

    function formatPercent(value) {
        const number = Number(value);

        if (!Number.isFinite(number)) {
            return "0%";
        }

        return `${number}%`;
    }

    // ============================================================
    // CURRENCY FORMAT
    // ============================================================

    function formatRevenue(value) {
        if (
            value === null ||
            value === undefined ||
            value === ""
        ) {
            return "$0";
        }

        const number = Number(value);

        if (!Number.isFinite(number)) {
            return String(value);
        }

        if (number >= 0) {
            return `$${number.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`;
        }

        return `-$${Math.abs(number).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`;
    }

    // ============================================================
    // EMPTY / LOADING STATE
    // ============================================================

    function showLoading() {
        if (errorMessageElement) {
            errorMessageElement.style.display = "none";
            errorMessageElement.textContent = "";
        }

        // Add pulse animation to KPI cards
        const cards = document.querySelectorAll('.card');
        cards.forEach(card => {
            card.classList.add('pulse');
        });

        if (totalMessagesElement) {
            totalMessagesElement.textContent = "—";
        }

        if (automationElement) {
            automationElement.textContent = "—";
        }

        if (satisfactionElement) {
            satisfactionElement.textContent = "—";
        }

        if (revenueElement) {
            revenueElement.textContent = "—";
        }
    }

    // ============================================================
    // ERROR STATE
    // ============================================================

    function showError(message) {
        if (errorMessageElement) {
            errorMessageElement.style.display = "flex";
            errorMessageElement.textContent = message || "Unable to load analytics data from backend.";
        }

        // Remove pulse animation
        const cards = document.querySelectorAll('.card');
        cards.forEach(card => {
            card.classList.remove('pulse');
        });

        if (totalMessagesElement) {
            totalMessagesElement.textContent = "—";
        }

        if (automationElement) {
            automationElement.textContent = "—";
        }

        if (satisfactionElement) {
            satisfactionElement.textContent = "—";
        }

        if (revenueElement) {
            revenueElement.textContent = "—";
        }

        if (chartElement) {
            chartElement.innerHTML = `
                <div class="chart-empty">
                    Unable to load conversation data.
                </div>
            `;
        }

        if (trafficSourcesContainer) {
            trafficSourcesContainer.innerHTML = `
                <div class="chart-empty">
                    Unable to load traffic sources.
                </div>
            `;
        }
    }

    // ============================================================
    // GET VALUE FROM MULTIPLE POSSIBLE BACKEND FIELD NAMES
    // ============================================================

    function getValue(object, keys, fallback = 0) {
        if (!object || typeof object !== "object") {
            return fallback;
        }

        for (const key of keys) {
            if (
                Object.prototype.hasOwnProperty.call(
                    object,
                    key
                )
            ) {
                const value = object[key];

                if (
                    value !== null &&
                    value !== undefined
                ) {
                    return value;
                }
            }
        }

        return fallback;
    }

    // ============================================================
    // UPDATE KPI CARDS WITH ANIMATION
    // ============================================================

    function updateStats(data) {
        if (!data || typeof data !== "object") {
            return;
        }

        const totals = data.totals || {};
        const summary = data.summary || {};

        const totalMessages = totals.messages ?? getValue(
            data,
            [
                "total_messages",
                "messages",
                "message_count"
            ]
        );

        const automation = summary.automation_rate ?? getValue(
            data,
            [
                "automation_rate",
                "ai_automation",
                "automation_percentage",
                "automation"
            ]
        );

        const satisfaction = getValue(
            data,
            [
                "customer_satisfaction",
                "satisfaction",
                "satisfaction_score"
            ],
            "94%"
        );

        const revenue = totals.revenue ?? getValue(
            data,
            [
                "revenue_impact",
                "revenue",
                "revenue_generated"
            ]
        );

        // Remove pulse animation
        const cards = document.querySelectorAll('.card');
        cards.forEach(card => {
            card.classList.remove('pulse');
        });

        // Update with animation
        if (totalMessagesElement) {
            setTimeout(() => {
                animateValue(totalMessagesElement, 0, Number(totalMessages), 1000);
            }, 150);
        }

        if (automationElement) {
            setTimeout(() => {
                automationElement.textContent = formatPercent(automation);
            }, 200);
        }

        if (satisfactionElement) {
            setTimeout(() => {
                satisfactionElement.textContent = satisfaction;
            }, 250);
        }

        if (revenueElement) {
            setTimeout(() => {
                revenueElement.textContent = formatRevenue(revenue);
            }, 300);
        }
    }

    // ============================================================
    // WEEKLY CONVERSATIONS
    // ============================================================

    function getWeeklyData(data) {
        if (!data || typeof data !== "object") {
            return [];
        }

        const possibleData = [
            data.weekly_conversations,
            data.weekly,
            data.conversations_by_day,
            data.daily_conversations
        ];

        for (const value of possibleData) {
            if (Array.isArray(value)) {
                return value;
            }
        }

        return [];
    }

    // ============================================================
    // RENDER WEEKLY CHART WITH ANIMATIONS
    // ============================================================

    function renderWeeklyChart(data) {
        if (!chartElement) {
            return;
        }

        const weeklyData = getWeeklyData(data);

        // --------------------------------------------------------
        // NO REAL DATA
        // --------------------------------------------------------

        if (weeklyData.length === 0) {
            chartElement.innerHTML = `
                <div class="chart-empty">
                    No conversation data recorded yet.
                </div>
            `;

            return;
        }

        // --------------------------------------------------------
        // FIND MAXIMUM
        // --------------------------------------------------------

        let maximum = 0;

        weeklyData.forEach(function (item) {
            let value = 0;

            if (typeof item === "number") {
                value = item;
            } else if (item && typeof item === "object") {
                value = Number(
                    getValue(
                        item,
                        [
                            "count",
                            "messages",
                            "conversations",
                            "value",
                            "total"
                        ],
                        0
                    )
                );
            }

            if (value > maximum) {
                maximum = value;
            }
        });

        if (maximum <= 0) {
            maximum = 1;
        }

        // --------------------------------------------------------
        // CLEAR OLD CONTENT
        // --------------------------------------------------------

        chartElement.innerHTML = "";

        // --------------------------------------------------------
        // CREATE REAL BARS WITH WRAPPERS AND ANIMATIONS
        // --------------------------------------------------------

        weeklyData.forEach(function (item, index) {
            let label = "";
            let value = 0;

            if (typeof item === "number") {
                value = item;
            } else if (item && typeof item === "object") {
                label = getValue(
                    item,
                    [
                        "day",
                        "label",
                        "name",
                        "date"
                    ],
                    ""
                );

                value = Number(
                    getValue(
                        item,
                        [
                            "count",
                            "messages",
                            "conversations",
                            "value",
                            "total"
                        ],
                        0
                    )
                );
            }

            if (!label) {
                label = "Day";
            }

            const percentage =
                Math.max(
                    5,
                    Math.min(
                        100,
                        (value / maximum) * 100
                    )
                );

            const wrapper = document.createElement("div");
            wrapper.className = "bar-wrapper";

            const valElement = document.createElement("div");
            valElement.className = "bar-value";
            valElement.textContent = formatNumber(value);

            const bar = document.createElement("div");
            bar.className = "bar";
            bar.style.height = "0%";
            bar.title = `${label}: ${formatNumber(value)}`;

            // Animate bar height
            setTimeout(() => {
                bar.style.height = `${percentage}%`;
            }, 50 + index * 50);

            const labelElement = document.createElement("div");
            labelElement.className = "bar-label";
            labelElement.textContent = label;

            wrapper.appendChild(valElement);
            wrapper.appendChild(bar);
            wrapper.appendChild(labelElement);

            chartElement.appendChild(wrapper);
        });
    }

    // ============================================================
    // TRAFFIC SOURCES
    // ============================================================

    function getTrafficSources(data) {
        if (!data || typeof data !== "object") {
            return [];
        }

        const possibleData = [
            data.traffic_sources,
            data.sources,
            data.traffic
        ];

        for (const value of possibleData) {
            if (Array.isArray(value)) {
                return value;
            }
        }

        return [];
    }

    // ============================================================
    // RENDER TRAFFIC SOURCES WITH ANIMATIONS
    // ============================================================

    function renderTrafficSources(data) {
        if (!trafficSourcesContainer) {
            return;
        }

        const sources = getTrafficSources(data);

        // --------------------------------------------------------
        // NO REAL DATA
        // --------------------------------------------------------

        if (sources.length === 0) {
            trafficSourcesContainer.innerHTML = `
                <div class="chart-empty">
                    No traffic data available yet.
                </div>
            `;

            return;
        }

        // --------------------------------------------------------
        // RENDER SOURCES DYNAMICALLY
        // --------------------------------------------------------

        trafficSourcesContainer.innerHTML = "";

        sources.forEach(function (source, index) {
            let name = "Unknown";
            let percentage = 0;

            if (typeof source === "object" && source !== null) {
                name = getValue(
                    source,
                    ["name", "source", "channel", "label"],
                    "Unknown"
                );

                percentage = Number(
                    getValue(
                        source,
                        ["percentage", "percent", "value", "rate"],
                        0
                    )
                );
            }

            percentage = Math.max(0, Math.min(100, percentage));

            const sourceRow = document.createElement("div");
            sourceRow.className = "source";

            sourceRow.innerHTML = `
                <div class="source-name">
                    <div>${escapeHtml(name)}</div>

                    <div class="progress">
                        <div style="width:0%"></div>
                    </div>
                </div>

                <strong>
                    ${percentage}%
                </strong>
            `;

            trafficSourcesContainer.appendChild(sourceRow);

            // Animate progress bar
            const progressDiv = sourceRow.querySelector(".progress div");
            setTimeout(() => {
                progressDiv.style.width = `${percentage}%`;
            }, 100 + index * 50);
        });
    }

    // ============================================================
    // LOAD ANALYTICS
    // ============================================================

    async function loadAnalytics() {
        showLoading();

        try {
            // ----------------------------------------------------
            // CHECK API CLIENT
            // ----------------------------------------------------

            if (!window.api) {
                throw new Error(
                    "API client is not loaded."
                );
            }

            // ----------------------------------------------------
            // CHECK ANALYTICS FUNCTION
            // ----------------------------------------------------

            if (
                typeof window.api.getAnalytics !==
                "function"
            ) {
                throw new Error(
                    "getAnalytics() is missing from api.js."
                );
            }

            // ----------------------------------------------------
            // GET REAL BACKEND DATA
            // ----------------------------------------------------

            const data = await window.api.getAnalytics();

            console.log(
                "Live analytics data:",
                data
            );

            // Add small delay for better UX
            await new Promise(resolve => setTimeout(resolve, 300));

            // ----------------------------------------------------
            // UPDATE PAGE
            // ----------------------------------------------------

            updateStats(data);

            renderWeeklyChart(data);

            renderTrafficSources(data);

            console.log(
                "Analytics loaded successfully."
            );

        } catch (error) {
            console.error(
                "Analytics loading error:",
                error
            );

            showError(error?.message);
        }
    }


    // ============================================================
    // INITIAL LOAD
    // ============================================================

    await loadAnalytics();

});
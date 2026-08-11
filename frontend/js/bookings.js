// =====================================================
// AI Assistant Pro - Bookings Controller (Futuristic Edition)
// =====================================================

"use strict";

document.addEventListener("DOMContentLoaded", function () {
    loadBookings();
    setupBookingFilters();
});


// =====================================================
// Load bookings from FastAPI backend
// =====================================================

async function loadBookings() {
    try {
        console.log("Loading bookings...");

        if (typeof apiRequest !== "function") {
            throw new Error("apiRequest function is not available.");
        }

        const response = await apiRequest("/api/bookings");

        console.log("Bookings API response:", response);

        let bookings = [];

        if (Array.isArray(response)) {
            bookings = response;
        } else if (response && Array.isArray(response.bookings)) {
            bookings = response.bookings;
        } else if (response && Array.isArray(response.data)) {
            bookings = response.data;
        }

        renderBookings(bookings);
        updateBookingStats(bookings);

    } catch (error) {
        console.error("Failed to load bookings:", error);
        showBookingError();
    }
}


// =====================================================
// Render bookings table
// =====================================================

function renderBookings(bookings) {
    const tableBody = document.getElementById("bookingTable");

    if (!tableBody) {
        console.error("Element #bookingTable was not found.");
        return;
    }

    tableBody.innerHTML = "";

    if (!Array.isArray(bookings) || bookings.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" style="
                    text-align: center;
                    padding: 60px 20px;
                    color: #94a3b8;
                ">
                    <div style="font-size: 32px; margin-bottom: 12px; filter: drop-shadow(0 0 10px rgba(16, 185, 129, 0.3));">📅</div>
                    <div style="font-weight: 700; color: #f8fafc; font-size: 16px;">No bookings found</div>
                    <div style="font-size: 13.5px; margin-top: 4px; color: #64748b;">Scheduled appointments will display here automatically.</div>
                </td>
            </tr>
        `;
        return;
    }

    bookings.forEach(function (booking, index) {
        const row = document.createElement("tr");
        
        // Add smooth staggered fade-in transition
        row.style.animation = `fadeIn 0.3s ease-out ${index * 0.05}s forwards`;
        row.style.opacity = '0';

        const id = booking.id ?? booking.booking_id ?? "-";
        const customer =
            booking.customer_name ??
            booking.customer ??
            "Customer";

        const service =
            booking.service ??
            booking.service_name ??
            "Appointment";

        const date =
            booking.date ??
            booking.booking_date ??
            booking.created_at ??
            null;

        const time =
            booking.time ??
            booking.booking_time ??
            "-";

        const status =
            booking.status ??
            "pending";

        const normalizedStatus = String(status).toLowerCase();

        let statusClass = "pending";

        if (normalizedStatus === "confirmed") {
            statusClass = "confirmed";
        } else if (normalizedStatus === "cancelled") {
            statusClass = "cancelled";
        }

        row.innerHTML = `
            <td><span class="booking-id">#BK-${escapeHTML(String(id))}</span></td>

            <td><span class="customer-name">${escapeHTML(String(customer))}</span></td>

            <td><span class="service-title">${escapeHTML(String(service))}</span></td>

            <td style="color:#94a3b8; font-size:13.5px;">${escapeHTML(formatDate(date))}</td>

            <td style="font-weight:600; font-family: 'JetBrains Mono', monospace; color: #38bdf8;">${escapeHTML(String(time))}</td>

            <td>
                <span class="badge ${statusClass}">
                    ${escapeHTML(capitalizeStatus(status))}
                </span>
            </td>
        `;

        tableBody.appendChild(row);
    });

    if (window.lucide) lucide.createIcons();
}


// =====================================================
// Update statistics
// =====================================================

function updateBookingStats(bookings) {
    if (!Array.isArray(bookings)) {
        bookings = [];
    }

    const total = bookings.length;

    const confirmed = bookings.filter(function (booking) {
        return String(booking.status ?? "").toLowerCase() === "confirmed";
    }).length;

    const pending = bookings.filter(function (booking) {
        return String(booking.status ?? "").toLowerCase() === "pending";
    }).length;

    const cancelled = bookings.filter(function (booking) {
        return String(booking.status ?? "").toLowerCase() === "cancelled";
    }).length;

    updateElement("totalBookings", total);
    updateElement("confirmedBookings", confirmed);
    updateElement("pendingBookings", pending);

    const today = new Date();

    const todayCount = bookings.filter(function (booking) {
        const bookingDate =
            booking.date ??
            booking.booking_date ??
            booking.created_at;

        if (!bookingDate) {
            return false;
        }

        const date = new Date(bookingDate);

        return (
            date.getFullYear() === today.getFullYear() &&
            date.getMonth() === today.getMonth() &&
            date.getDate() === today.getDate()
        );
    }).length;

    updateElement("todayBookings", todayCount);
}


// =====================================================
// Search + Filter
// =====================================================

function setupBookingFilters() {
    const searchInput = document.getElementById("search");
    const filterSelect = document.getElementById("filter");

    if (searchInput) {
        searchInput.addEventListener("input", function () {
            filterBookings();
        });
    }

    if (filterSelect) {
        filterSelect.addEventListener("change", function () {
            filterBookings();
        });
    }
}


// =====================================================
// Filter booking rows
// =====================================================

function filterBookings() {
    const searchInput = document.getElementById("search");
    const filterSelect = document.getElementById("filter");
    const tableBody = document.getElementById("bookingTable");

    if (!tableBody) {
        return;
    }

    const searchText = searchInput
        ? searchInput.value.toLowerCase().trim()
        : "";

    const selectedFilter = filterSelect
        ? filterSelect.value.toLowerCase()
        : "all";

    const rows = tableBody.querySelectorAll("tr");

    rows.forEach(function (row) {
        const rowText = row.innerText.toLowerCase();
        const badge = row.querySelector(".badge");

        let rowStatus = "";

        if (badge) {
            if (badge.classList.contains("confirmed")) {
                rowStatus = "confirmed";
            } else if (badge.classList.contains("pending")) {
                rowStatus = "pending";
            } else if (badge.classList.contains("cancelled")) {
                rowStatus = "cancelled";
            }
        }

        const matchesSearch =
            searchText === "" ||
            rowText.includes(searchText);

        const matchesFilter =
            selectedFilter === "all" ||
            rowStatus === selectedFilter;

        if (matchesSearch && matchesFilter) {
            row.style.display = "";
        } else {
            row.style.display = "none";
        }
    });
}


// =====================================================
// Helpers
// =====================================================

function updateElement(id, value) {
    const element = document.getElementById(id);
    if (element) {
        element.textContent = value;
    }
}

function formatDate(date) {
    if (!date) return "-";
    const parsedDate = new Date(date);
    if (Number.isNaN(parsedDate.getTime())) return String(date);

    return parsedDate.toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric"
    });
}

function capitalizeStatus(status) {
    if (!status) return "Pending";
    const text = String(status);
    return text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();
}

function escapeHTML(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// =====================================================
// Error state
// =====================================================

function showBookingError() {
    const tableBody = document.getElementById("bookingTable");
    if (!tableBody) return;

    tableBody.innerHTML = `
        <tr>
            <td colspan="6" style="
                text-align: center;
                padding: 50px 20px;
                color: #f87171;
            ">
                <div style="font-weight: 700; font-size: 16px;">Failed to load bookings data</div>
                <small style="color:#64748b; margin-top: 6px; display: block;">
                    Verify server status or check backend connectivity.
                </small>
            </td>
        </tr>
    `;
}
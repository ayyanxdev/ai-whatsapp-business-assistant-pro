// =====================================================
// AI Assistant Pro - Orders Controller (Futuristic Edition)
// =====================================================

"use strict";

document.addEventListener("DOMContentLoaded", function () {
    loadOrders();
    setupOrderFilters();
});


// =====================================================
// Fetch Orders from FastAPI backend
// =====================================================

async function loadOrders() {
    try {
        console.log("Loading orders...");

        if (typeof apiRequest !== "function") {
            throw new Error("apiRequest function is not defined.");
        }

        const response = await apiRequest("/api/orders");

        console.log("Orders API response:", response);

        let orders = [];

        if (Array.isArray(response)) {
            orders = response;
        } else if (response && Array.isArray(response.orders)) {
            orders = response.orders;
        } else if (response && Array.isArray(response.data)) {
            orders = response.data;
        }

        renderOrders(orders);
        updateOrderStats(orders);

    } catch (error) {
        console.error("Failed to load orders:", error);
        showOrderError();
    }
}


// =====================================================
// Render Orders Table
// =====================================================

function renderOrders(orders) {
    const tableBody = document.getElementById("orderTable");

    if (!tableBody) {
        console.error("Element #orderTable not found.");
        return;
    }

    tableBody.innerHTML = "";

    if (!Array.isArray(orders) || orders.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="8" style="
                    text-align: center;
                    padding: 60px 20px;
                    color: #94a3b8;
                ">
                    <div style="font-size: 36px; margin-bottom: 12px; filter: drop-shadow(0 0 10px rgba(16, 185, 129, 0.3));">🛒</div>
                    <div style="font-weight: 700; color: #f8fafc; font-size: 18px;">No orders found</div>
                    <div style="font-size: 14px; margin-top: 6px; color: #64748b;">Customer purchases will reflect here in real-time.</div>
                </td>
            </tr>
        `;
        return;
    }

    orders.forEach(function (order, index) {
        const row = document.createElement("tr");

        row.style.animation = `fadeIn 0.3s ease-out ${index * 0.05}s forwards`;
        row.style.opacity = '0';

        const id = order.id ?? order.order_id ?? "-";
        const customerName = order.customer_name ?? order.customer ?? "Guest Customer";
        const customerPhone = order.customer_phone ?? "";
        const items = order.items_summary ?? order.items ?? order.details ?? "1x Product Service";
        const quantity = order.quantity ?? parseQuantityFromSummary(items);
        const amount = order.total_amount ?? order.amount ?? order.price ?? 0;
        const paymentStatus = order.payment_status ?? "unpaid";
        const status = order.status ?? "pending";
        const date = order.created_at ?? order.date ?? null;

        const normalizedPayment = String(paymentStatus).toLowerCase();
        let payStatusClass = "pay-unpaid";
        if (normalizedPayment === "paid") {
            payStatusClass = "pay-paid";
        } else if (normalizedPayment === "failed") {
            payStatusClass = "pay-failed";
        } else if (normalizedPayment === "refunded") {
            payStatusClass = "pay-refunded";
        }

        const normalizedStatus = String(status).toLowerCase();
        let statusClass = "processing";
        if (normalizedStatus === "completed" || normalizedStatus === "confirmed") {
            statusClass = "completed";
        } else if (normalizedStatus === "cancelled") {
            statusClass = "cancelled";
        }

        const customerDisplay = customerPhone
            ? `<div class="customer-name">${escapeHTML(String(customerName))}</div><div style="font-size:12px; color:#64748b;">${escapeHTML(String(customerPhone))}</div>`
            : `<div class="customer-name">${escapeHTML(String(customerName))}</div>`;

        const markPaidBtn = (normalizedPayment !== "paid")
            ? `<button onclick="markOrderPaid(${id})" style="
                margin-left: 6px;
                background: rgba(16, 185, 129, 0.2);
                color: #34d399;
                border: 1px solid rgba(16, 185, 129, 0.4);
                padding: 3px 8px;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s;
            ">Mark Paid</button>`
            : "";

        row.innerHTML = `
            <td><span class="order-id">#ORD-${escapeHTML(String(id))}</span></td>
            <td>${customerDisplay}</td>
            <td><span class="items-count">${escapeHTML(String(items))}</span></td>
            <td><span style="font-weight:600; color:#cbd5e1;">${escapeHTML(String(quantity))}</span></td>
            <td><span class="amount-value" style="font-weight:700; color:#34d399;">${formatCurrency(amount)}</span></td>
            <td>
                <span class="badge ${payStatusClass}">
                    ${escapeHTML(capitalizeStatus(paymentStatus))}
                </span>
                ${markPaidBtn}
            </td>
            <td>
                <span class="badge ${statusClass}">
                    ${escapeHTML(capitalizeStatus(status))}
                </span>
            </td>
            <td style="color:#94a3b8; font-size:13px;">${escapeHTML(formatDate(date))}</td>
        `;

        tableBody.appendChild(row);
    });

    if (window.lucide) lucide.createIcons();
}

async function markOrderPaid(orderId) {
    try {
        if (typeof apiRequest !== "function") {
            throw new Error("apiRequest function is not defined.");
        }
        await apiRequest(`/api/orders/${orderId}/pay`, {
            method: "PUT"
        });
        await loadOrders();
    } catch (error) {
        console.error("Failed to mark order as paid:", error);
        alert("Failed to update payment status: " + error.message);
    }
}

function parseQuantityFromSummary(summary) {
    if (!summary || typeof summary !== "string") return 1;
    let total = 0;
    const matches = summary.match(/\b(\d+)\s*x\b/gi);
    if (matches) {
        matches.forEach(m => {
            const num = parseInt(m, 10);
            if (!isNaN(num)) total += num;
        });
    }
    return total > 0 ? total : 1;
}


// =====================================================
// Update Statistics
// =====================================================

function updateOrderStats(orders) {
    if (!Array.isArray(orders)) {
        orders = [];
    }

    const total = orders.length;

    const completed = orders.filter(function (order) {
        const s = String(order.status ?? "").toLowerCase();
        return s === "completed" || s === "paid";
    }).length;

    const processing = orders.filter(function (order) {
        const s = String(order.status ?? "").toLowerCase();
        return s === "processing" || s === "pending";
    }).length;

    const revenue = orders.reduce(function (sum, order) {
        const amt = parseFloat(order.total_amount ?? order.amount ?? order.price ?? 0);
        return sum + (isNaN(amt) ? 0 : amt);
    }, 0);

    updateElement("totalOrders", total);
    updateElement("completedOrders", completed);
    updateElement("processingOrders", processing);
    updateElement("totalRevenue", formatCurrency(revenue));
}


// =====================================================
// Search & Filter Listeners
// =====================================================

function setupOrderFilters() {
    const searchInput = document.getElementById("search");
    const filterSelect = document.getElementById("filter");

    if (searchInput) {
        searchInput.addEventListener("input", filterOrders);
    }

    if (filterSelect) {
        filterSelect.addEventListener("change", filterOrders);
    }
}


// =====================================================
// Filter Logic
// =====================================================

function filterOrders() {
    const searchInput = document.getElementById("search");
    const filterSelect = document.getElementById("filter");
    const tableBody = document.getElementById("orderTable");

    if (!tableBody) return;

    const searchText = searchInput ? searchInput.value.toLowerCase().trim() : "";
    const selectedFilter = filterSelect ? filterSelect.value.toLowerCase() : "all";

    const rows = tableBody.querySelectorAll("tr");

    rows.forEach(function (row) {
        const rowText = row.innerText.toLowerCase();
        const badge = row.querySelector(".badge");

        let rowStatus = "";

        if (badge) {
            if (badge.classList.contains("completed")) {
                rowStatus = "completed";
            } else if (badge.classList.contains("processing") || badge.classList.contains("pending")) {
                rowStatus = "processing";
            } else if (badge.classList.contains("cancelled")) {
                rowStatus = "cancelled";
            }
        }

        const matchesSearch = searchText === "" || rowText.includes(searchText);
        const matchesFilter = selectedFilter === "all" || rowStatus === selectedFilter;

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

function formatCurrency(amount) {
    const num = parseFloat(amount);
    if (isNaN(num)) return "$0.00";
    return "$" + num.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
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
    if (!status) return "Processing";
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
// Error State Rendering
// =====================================================

function showOrderError() {
    const tableBody = document.getElementById("orderTable");
    if (!tableBody) return;

    tableBody.innerHTML = `
        <tr>
            <td colspan="8" style="
                text-align: center;
                padding: 50px 20px;
                color: #f87171;
            ">
                <div style="font-weight: 700; font-size: 17px;">Failed to load order records</div>
                <small style="color:#64748b; margin-top: 6px; display: block; font-size: 14px;">
                    Please check backend server connection or API endpoints.
                </small>
            </td>
        </tr>
    `;
}
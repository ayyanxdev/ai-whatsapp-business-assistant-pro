// =====================================================
// AI Assistant Pro - Customers Controller (Futuristic Edition)
// =====================================================

"use strict";

document.addEventListener("DOMContentLoaded", function () {
    loadCustomers();

    const searchInput = document.getElementById("search");
    if (searchInput) {
        searchInput.addEventListener("input", searchCustomers);
    }
});


// =====================================================
// Global state
// =====================================================

let allCustomers = [];


// =====================================================
// Load customers from FastAPI
// =====================================================

async function loadCustomers() {
    try {
        console.log("Loading customers directory...");
        showCustomerLoading();

        if (typeof apiRequest !== "function") {
            throw new Error("apiRequest function is not defined.");
        }

        const response = await apiRequest("/api/customers");

        console.log("Customers response:", response);

        if (Array.isArray(response)) {
            allCustomers = response;
        } else if (response && Array.isArray(response.customers)) {
            allCustomers = response.customers;
        } else if (response && Array.isArray(response.data)) {
            allCustomers = response.data;
        } else {
            allCustomers = [];
        }

        renderCustomers(allCustomers);
        updateCustomerStats(allCustomers);

    } catch (error) {
        console.error("Failed to load customers:", error);
        showCustomerError();
    }
}


// =====================================================
// Render Customers Table
// =====================================================

function renderCustomers(customers) {
    const tableBody = document.getElementById("customersTableBody");

    if (!tableBody) {
        console.error("customersTableBody element not found.");
        return;
    }

    tableBody.innerHTML = "";

    if (!Array.isArray(customers) || customers.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" style="
                    text-align: center;
                    padding: 60px 20px;
                    color: #94a3b8;
                ">
                    <div style="font-size: 36px; margin-bottom: 12px; filter: drop-shadow(0 0 10px rgba(16, 185, 129, 0.3));">👤</div>
                    <div style="font-weight: 700; color: #f8fafc; font-size: 18px;">No customers found</div>
                    <div style="font-size: 14px; margin-top: 6px; color: #64748b;">Active customer records will display here automatically.</div>
                </td>
            </tr>
        `;
        return;
    }

    customers.forEach(function (customer, index) {
        const row = document.createElement("tr");

        // Staggered fade-in transition
        row.style.animation = `fadeIn 0.3s ease-out ${index * 0.05}s forwards`;
        row.style.opacity = '0';

        const name = customer.name || customer.customer_name || "Customer";
        const phone = customer.phone || customer.phone_number || "-";
        const email = customer.email || "";

        const conversationsCount = customer.conversations ?? customer.conversations_count ?? 0;
        const totalOrders = customer.orders ?? customer.total_orders ?? customer.orders_count ?? 0;
        const bookingsCount = customer.bookings ?? customer.bookings_count ?? 0;

        const createdAt = customer.created_at || customer.createdAt || customer.date_created || null;

        row.innerHTML = `
            <td>
                <div class="customer-cell">
                    <div class="customer-avatar">
                        ${escapeHtml(getInitials(name))}
                    </div>
                    <div>
                        <div class="customer-name">${escapeHtml(name)}</div>
                        ${email ? `<div style="font-size: 13px; color: #64748b; margin-top: 2px;">${escapeHtml(email)}</div>` : ''}
                    </div>
                </div>
            </td>

            <td>
                <span class="phone-text">${escapeHtml(String(phone))}</span>
            </td>

            <td>
                <span class="metric-badge">${escapeHtml(String(conversationsCount))}</span>
            </td>

            <td>
                <span class="metric-badge" style="color: #34d399; background: rgba(16, 185, 129, 0.1); border-color: rgba(16, 185, 129, 0.2);">${escapeHtml(String(totalOrders))}</span>
            </td>

            <td>
                <span class="metric-badge" style="color: #c084fc; background: rgba(168, 85, 247, 0.1); border-color: rgba(168, 85, 247, 0.2);">${escapeHtml(String(bookingsCount))}</span>
            </td>

            <td style="color:#94a3b8; font-size:14px;">
                ${escapeHtml(formatDate(createdAt))}
            </td>
        `;

        tableBody.appendChild(row);
    });

    if (window.lucide) lucide.createIcons();
}


// =====================================================
// Update Statistics
// =====================================================

function updateCustomerStats(customers) {
    const count = Array.isArray(customers) ? customers.length : 0;

    updateElement("totalCustomers", count);
    updateElement("customerCount", count);
}


// =====================================================
// Search Filter
// =====================================================

function searchCustomers() {
    const searchInput = document.getElementById("search");
    if (!searchInput) return;

    const searchText = searchInput.value.trim().toLowerCase();

    if (!searchText) {
        renderCustomers(allCustomers);
        return;
    }

    const filteredCustomers = allCustomers.filter(function (customer) {
        const name = String(customer.name || customer.customer_name || "").toLowerCase();
        const phone = String(customer.phone || customer.phone_number || "").toLowerCase();
        const email = String(customer.email || "").toLowerCase();

        return (
            name.includes(searchText) ||
            phone.includes(searchText) ||
            email.includes(searchText)
        );
    });

    renderCustomers(filteredCustomers);
}


// =====================================================
// Get Customer Initials
// =====================================================

function getInitials(name) {
    const cleanName = String(name || "Customer").trim();
    if (!cleanName) return "C";

    const words = cleanName.split(/\s+/);
    if (words.length === 1) {
        return words[0].substring(0, 2).toUpperCase();
    }

    return (words[0].charAt(0) + words[1].charAt(0)).toUpperCase();
}


// =====================================================
// Format Date
// =====================================================

function formatDate(date) {
    if (!date) return "-";

    const parsedDate = new Date(date);
    if (Number.isNaN(parsedDate.getTime())) return "-";

    return parsedDate.toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric"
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

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


// =====================================================
// Loading & Error States
// =====================================================

function showCustomerLoading() {
    const tableBody = document.getElementById("customersTableBody");
    if (!tableBody) return;

    tableBody.innerHTML = `
        <tr>
            <td colspan="6">
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding: 50px 20px; color: #94a3b8;">
                    <div style="width: 30px; height: 30px; border: 3px solid rgba(16,185,129,0.2); border-top-color: #10b981; border-radius: 50%; animation: spin 0.8s linear infinite; margin-bottom: 12px;"></div>
                    <div style="font-weight: 600; font-size: 15px;">Loading customer directory...</div>
                </div>
            </td>
        </tr>
        <style>
            @keyframes spin { to { transform: rotate(360deg); } }
        </style>
    `;
}

function showCustomerError() {
    const tableBody = document.getElementById("customersTableBody");
    if (!tableBody) return;

    tableBody.innerHTML = `
        <tr>
            <td colspan="6" style="text-align: center; padding: 50px 20px;">
                <div style="color: #f87171; font-weight: 700; font-size: 16px; margin-bottom: 6px;">Failed to load customer records</div>
                <div style="color: #64748b; font-size: 14px; margin-bottom: 16px;">Verify server connectivity or FastAPI backend status.</div>
                <button class="retry-btn" type="button" onclick="loadCustomers()">
                    Retry Connection
                </button>
            </td>
        </tr>
    `;
}
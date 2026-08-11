// =====================================================
// AI Assistant Pro — Settings Controller (Enterprise Edition)
// =====================================================

"use strict";

document.addEventListener("DOMContentLoaded", function () {
    loadProfile();
    loadBackendSettings();
    setupLogout();
    setupSwitches();
    setupSaveSettings();
});


// =====================================================
// LOAD BACKEND SETTINGS FROM SQLITE
// =====================================================

async function loadBackendSettings() {
    try {
        if (window.api && typeof window.api.getSettings === "function") {
            const settings = await window.api.getSettings();
            if (settings) {
                const nameEl = document.getElementById("settingBusinessName");
                const typeEl = document.getElementById("settingBusinessType");
                const phoneEl = document.getElementById("settingPhone");
                const emailEl = document.getElementById("settingEmail");
                const whatsappEl = document.getElementById("settingWhatsapp");

                if (nameEl && settings.name) nameEl.value = settings.name;
                if (typeEl && settings.business_type) typeEl.value = settings.business_type;
                if (phoneEl && settings.phone) phoneEl.value = settings.phone;
                if (emailEl && settings.email) emailEl.value = settings.email;
                if (whatsappEl && settings.whatsapp_number) whatsappEl.value = settings.whatsapp_number;
            }
        }
    } catch (error) {
        console.error("Could not load backend settings:", error);
    }
}


// =====================================================
// LOAD USER PROFILE
// =====================================================

function loadProfile() {
    let user = null;

    try {
        const storedUser = localStorage.getItem("user");
        if (storedUser) {
            user = JSON.parse(storedUser);
        }
    } catch (error) {
        console.error("Failed to read user profile:", error);
    }

    if (!user) return;

    const userName = user.name || user.username || "ADMIN";

    const nameElement = document.getElementById("profileName");
    const accountNameElement = document.getElementById("accountName");
    const initialsElement = document.getElementById("profileInitials");
    const avatarElement = document.getElementById("profileAvatar");

    if (nameElement) nameElement.textContent = userName;
    if (accountNameElement) accountNameElement.textContent = userName;

    const initials = getInitials(userName);
    if (initialsElement) initialsElement.textContent = initials;
    if (avatarElement) avatarElement.textContent = initials;
}


// =====================================================
// GET INITIALS
// =====================================================

function getInitials(name) {
    if (!name) return "AD";

    return String(name)
        .trim()
        .split(/\s+/)
        .map((word) => word.charAt(0))
        .join("")
        .substring(0, 2)
        .toUpperCase();
}


// =====================================================
// LOGOUT HANDLER
// =====================================================

function setupLogout() {
    const logoutButton = document.getElementById("logoutButton");
    if (!logoutButton) return;

    logoutButton.addEventListener("click", function () {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        window.location.href = "login.html";
    });
}


// =====================================================
// TOGGLE SWITCHES
// =====================================================

function setupSwitches() {
    const switches = document.querySelectorAll(".switch[data-setting]");

    switches.forEach(function (switchElement) {
        const settingName = switchElement.dataset.setting;
        const savedValue = localStorage.getItem("setting_" + settingName);

        if (savedValue === "false") {
            switchElement.classList.remove("on");
        }

        switchElement.addEventListener("click", function () {
            toggleSwitch(switchElement);
        });

        switchElement.addEventListener("keydown", function (event) {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                toggleSwitch(switchElement);
            }
        });
    });
}

function toggleSwitch(switchElement) {
    switchElement.classList.toggle("on");
}


// =====================================================
// SAVE SETTINGS
// =====================================================

function setupSaveSettings() {
    const saveButton = document.getElementById("saveSettings");
    if (!saveButton) return;

    saveButton.addEventListener("click", function () {
        saveSettings();
    });
}

async function saveSettings() {
    const switches = document.querySelectorAll(".switch[data-setting]");

    switches.forEach(function (switchElement) {
        const settingName = switchElement.dataset.setting;
        const enabled = switchElement.classList.contains("on");
        localStorage.setItem("setting_" + settingName, String(enabled));
    });

    const nameEl = document.getElementById("settingBusinessName");
    const typeEl = document.getElementById("settingBusinessType");
    const phoneEl = document.getElementById("settingPhone");
    const emailEl = document.getElementById("settingEmail");
    const whatsappEl = document.getElementById("settingWhatsapp");

    const payload = {};
    if (nameEl && nameEl.value.trim()) payload.name = nameEl.value.trim();
    if (typeEl && typeEl.value.trim()) payload.business_type = typeEl.value.trim();
    if (phoneEl && phoneEl.value.trim()) payload.phone = phoneEl.value.trim();
    if (emailEl && emailEl.value.trim()) payload.email = emailEl.value.trim();
    if (whatsappEl && whatsappEl.value.trim()) payload.whatsapp_number = whatsappEl.value.trim();

    try {
        if (window.api && typeof window.api.updateSettings === "function") {
            await window.api.updateSettings(payload);
        }
        showToast("Settings updated successfully");
    } catch (error) {
        console.error("Failed to save settings:", error);
        showToast("Failed to update backend settings");
    }
}


// =====================================================
// ENTERPRISE TOAST NOTIFICATION
// =====================================================

function showToast(message) {
    const oldToast = document.querySelector(".settings-toast");
    if (oldToast) oldToast.remove();

    const toast = document.createElement("div");
    toast.className = "settings-toast";
    
    // Add check icon structure
    toast.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="20 6 9 17 4 12"></polyline>
        </svg>
        <span>${escapeHtml(message)}</span>
    `;

    document.body.appendChild(toast);

    setTimeout(function () {
        if (toast) toast.remove();
    }, 2800);
}

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
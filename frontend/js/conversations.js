// ============================================================
// AI ASSISTANT PRO
// CONVERSATIONS CONTROLLER (SaaS $20k Edition)
// ============================================================

"use strict";

document.addEventListener("DOMContentLoaded", () => {
    initConversationsPage();
});


// ============================================================
// INITIALIZE
// ============================================================

async function initConversationsPage() {

    console.log("Conversations page initialized.");

    // Make sure API client exists
    if (!window.api) {
        console.error("api.js is not loaded.");
        showConversationError(
            "API client not found. Make sure api.js is loaded before conversations.js."
        );
        return;
    }

    try {

        await loadConversations();

        setupSearch();

        setupFilters();

        setupRefresh();

        setupComposer();

        setupConversationSelection();

    } catch (error) {

        console.error(
            "Conversation page initialization failed:",
            error
        );

        showConversationError(
            error.message || "Failed to load conversations."
        );
    }
}


// ============================================================
// LOAD CONVERSATIONS
// ============================================================

async function loadConversations() {

    setLoadingState();

    try {

        console.log("Requesting conversations from backend...");

        // IMPORTANT:
        // api.getConversations() already uses /api/conversations
        const response = await window.api.getConversations();

        console.log("Backend conversations response:", response);

        const conversations = normalizeConversations(response);

        console.log(
            "Normalized conversations:",
            conversations
        );

        renderConversations(conversations);

        updateConversationStats(conversations);

        if (conversations.length > 0) {

            selectConversation(
                conversations[0],
                document.querySelector(
                    ".conversation-item"
                )
            );

        } else {

            showEmptyConversation();
        }

    } catch (error) {

        console.error(
            "Failed to load conversations:",
            error
        );

        showConversationError(
            error.message ||
            "Failed to load conversations."
        );

    }

}


// ============================================================
// NORMALIZE BACKEND RESPONSE
// ============================================================

function normalizeConversations(response) {

    if (Array.isArray(response)) {
        return response;
    }

    if (
        response &&
        Array.isArray(response.conversations)
    ) {
        return response.conversations;
    }

    if (
        response &&
        Array.isArray(response.data)
    ) {
        return response.data;
    }

    if (
        response &&
        Array.isArray(response.results)
    ) {
        return response.results;
    }

    console.warn(
        "Unexpected conversations response:",
        response
    );

    return [];
}


// ============================================================
// RENDER CONVERSATION LIST
// ============================================================

function renderConversations(conversations) {

    const container =
        document.getElementById(
            "conversationList"
        );

    if (!container) {

        console.error(
            "conversationList element not found."
        );

        return;
    }

    container.innerHTML = "";

    if (!conversations.length) {

        showEmptyConversation();

        return;
    }

    conversations.forEach(
        (conversation, index) => {

            const customer =
                getCustomerName(conversation);

            const message =
                getLastMessage(conversation);

            const time =
                getConversationTime(conversation);

            const channel =
                conversation.channel ||
                conversation.source ||
                "WhatsApp";

            const item =
                document.createElement("div");

            item.className =
                "conversation-item";

            item.dataset.conversationId =
                conversation.id ||
                conversation.conversation_id ||
                index;

            item.dataset.name =
                customer;

            if (index === 0) {

                item.classList.add("active");
            }

            const avatarColor =
                getAvatarColor(index);

            item.innerHTML = `

                <div class="customer-avatar ${avatarColor}">

                    ${escapeHTML(
                        getInitials(customer)
                    )}

                </div>


                <div class="conversation-preview">

                    <div class="conversation-name-row">

                        <span class="conversation-name">

                            ${escapeHTML(customer)}

                        </span>


                        <span class="conversation-time">

                            ${escapeHTML(time)}

                        </span>

                    </div>


                    <p class="conversation-message">

                        ${escapeHTML(message)}

                    </p>


                    <div class="conversation-bottom">

                        <span class="conversation-channel">

                            ${escapeHTML(channel)}

                        </span>

                    </div>

                </div>

            `;

            item.addEventListener(
                "click",
                () => {

                    selectConversation(
                        conversation,
                        item
                    );

                }
            );

            container.appendChild(item);

        }
    );
}


// ============================================================
// SELECT CONVERSATION
// ============================================================

function selectConversation(
    conversation,
    element
) {

    document
        .querySelectorAll(
            ".conversation-item"
        )
        .forEach(item => {

            item.classList.remove(
                "active"
            );

        });

    if (element) {

        element.classList.add(
            "active"
        );
    }

    const customer =
        getCustomerName(conversation);

    const avatar =
        document.querySelector(
            ".chat-user-avatar"
        );

    const name =
        document.querySelector(
            ".chat-user-name"
        );

    if (avatar) {

        avatar.textContent =
            getInitials(customer);
    }

    if (name) {

        name.textContent =
            customer;
    }

    console.log(
        "Selected conversation:",
        conversation
    );

    renderConversationMessages(
        conversation
    );
}


// ============================================================
// RENDER MESSAGES
// ============================================================

function renderConversationMessages(
    conversation
) {

    const container =
        document.getElementById(
            "chatMessages"
        );

    if (!container) {
        return;
    }

    let messages =
        conversation.messages ||
        conversation.message_history ||
        conversation.history ||
        [];

    if (!Array.isArray(messages)) {

        messages = [];
    }

    // If backend doesn't provide messages,
    // keep the existing demo messages.
    if (!messages.length) {

        return;
    }

    container.innerHTML = "";

    const divider =
        document.createElement("div");

    divider.className =
        "date-divider";

    divider.textContent =
        "Today";

    container.appendChild(divider);

    messages.forEach(message => {

        const role =
            message.role ||
            message.sender ||
            "customer";

        const text =
            message.content ||
            message.message ||
            message.text ||
            "";

        const time =
            formatTime(
                message.created_at ||
                message.timestamp ||
                message.time
            );

        const row =
            document.createElement("div");

        const isAI =
            role === "assistant" ||
            role === "ai" ||
            role === "bot";

        row.className =
            `message-row ${
                isAI ? "ai" : "customer"
            }`;

        row.innerHTML = `

            <div>

                ${
                    isAI
                        ? `
                            <div class="ai-label">
                                <span class="ai-label-dot"></span>
                                AI Assistant
                            </div>
                          `
                        : ""
                }

                <div class="message-bubble">

                    ${escapeHTML(text)}

                </div>

                <div class="message-meta">

                    ${
                        isAI
                            ? "AI Assistant"
                            : "Customer"
                    }

                    ${
                        time
                            ? ` • ${escapeHTML(time)}`
                            : ""
                    }

                </div>

            </div>

        `;

        container.appendChild(row);

    });

    container.scrollTop =
        container.scrollHeight;
}


// ============================================================
// STATS
// ============================================================

function updateConversationStats(
    conversations
) {

    const total =
        conversations.length;

    updateElement(
        "totalConversations",
        total
    );

    updateElement(
        "conversationCount",
        total
    );

    // We don't have a guaranteed resolved field
    // in your current backend response.
    const resolved =
        conversations.filter(
            conversation =>
                conversation.resolved === true ||
                conversation.status === "resolved" ||
                conversation.status === "closed"
        ).length;

    updateElement(
        "aiResolved",
        resolved
    );

    // Active conversations
    const active =
        conversations.filter(
            conversation =>
                conversation.active === true ||
                conversation.status === "active" ||
                conversation.status === "open"
        ).length;

    updateElement(
        "activeConversations",
        active
    );
}


// ============================================================
// SEARCH
// ============================================================

function setupSearch() {

    const input =
        document.getElementById(
            "conversationSearch"
        );

    if (!input) {
        return;
    }

    input.addEventListener(
        "input",
        () => {

            const search =
                input.value
                    .trim()
                    .toLowerCase();

            document
                .querySelectorAll(
                    ".conversation-item"
                )
                .forEach(item => {

                    const name =
                        (
                            item.dataset.name ||
                            ""
                        ).toLowerCase();

                    const text =
                        item.textContent
                            .toLowerCase();

                    const match =
                        !search ||
                        name.includes(search) ||
                        text.includes(search);

                    item.style.display =
                        match
                            ? ""
                            : "none";

                });

        }
    );
}


// ============================================================
// FILTERS
// ============================================================

function setupFilters() {

    const buttons =
        document.querySelectorAll(
            ".filter-btn"
        );

    buttons.forEach(button => {

        button.addEventListener(
            "click",
            () => {

                buttons.forEach(
                    btn =>
                        btn.classList.remove(
                            "active"
                        )
                );

                button.classList.add(
                    "active"
                );

                const filter =
                    button.textContent
                        .trim()
                        .toLowerCase();

                applyConversationFilter(
                    filter
                );

            }
        );

    });
}


function applyConversationFilter(
    filter
) {

    const items =
        document.querySelectorAll(
            ".conversation-item"
        );

    items.forEach(item => {

        if (filter === "all") {

            item.style.display = "";

            return;
        }

        const text =
            item.textContent.toLowerCase();

        if (filter === "orders") {

            item.style.display =
                text.includes("order")
                    ? ""
                    : "none";

        } else if (filter === "support") {

            item.style.display =
                text.includes("support") ||
                text.includes("payment") ||
                text.includes("delivery")
                    ? ""
                    : "none";

        } else if (filter === "unread") {

            const unread =
                item.querySelector(
                    ".unread-badge"
                );

            item.style.display =
                unread
                    ? ""
                    : "none";

        } else {

            item.style.display = "";
        }

    });
}


// ============================================================
// REFRESH
// ============================================================

function setupRefresh() {

    const button =
        document.getElementById(
            "refreshConversations"
        );

    if (!button) {
        return;
    }

    button.addEventListener(
        "click",
        async () => {

            button.disabled = true;

            try {

                await loadConversations();

            } finally {

                button.disabled = false;

            }

        }
    );
}


// ============================================================
// COMPOSER
// ============================================================

function setupComposer() {

    const input =
        document.getElementById(
            "messageInput"
        );

    const button =
        document.getElementById(
            "sendMessage"
        );

    if (!input || !button) {
        return;
    }

    button.addEventListener(
        "click",
        sendMessage
    );

    input.addEventListener(
        "keydown",
        event => {

            if (
                event.key === "Enter" &&
                !event.shiftKey
            ) {

                event.preventDefault();

                sendMessage();
            }

        }
    );
}


function sendMessage() {

    const input =
        document.getElementById(
            "messageInput"
        );

    const messages =
        document.getElementById(
            "chatMessages"
        );

    if (!input || !messages) {
        return;
    }

    const text =
        input.value.trim();

    if (!text) {
        return;
    }

    const row =
        document.createElement("div");

    row.className =
        "message-row ai";

    row.innerHTML = `

        <div>

            <div class="ai-label">

                <span class="ai-label-dot"></span>

                AI Assistant

            </div>

            <div class="message-bubble">

                ${escapeHTML(text)}

            </div>

            <div class="message-meta">

                AI Assistant • Just now

            </div>

        </div>

    `;

    messages.appendChild(row);

    input.value = "";

    messages.scrollTop =
        messages.scrollHeight;
}


// ============================================================
// CONVERSATION SELECTION
// ============================================================

function setupConversationSelection() {

    document
        .querySelectorAll(
            ".conversation-item"
        )
        .forEach(item => {

            item.addEventListener(
                "click",
                () => {

                    document
                        .querySelectorAll(
                            ".conversation-item"
                        )
                        .forEach(
                            other =>
                                other.classList.remove(
                                    "active"
                                )
                        );

                    item.classList.add(
                        "active"
                    );

                }
            );

        });
}


// ============================================================
// LOADING
// ============================================================

function setLoadingState() {

    const container =
        document.getElementById(
            "conversationList"
        );

    if (!container) {
        return;
    }

    container.innerHTML = `

        <div style="
            padding:60px 20px;
            text-align:center;
            color:#94a3b8;
            font-size:14px;
            font-weight:500;
        ">

            <div style="
                width:32px;
                height:32px;
                margin:0 auto 16px;
                border:3px solid rgba(255,255,255,0.1);
                border-top-color:#10b981;
                border-radius:50%;
                animation:conversationSpin 0.8s linear infinite;
            "></div>

            Loading conversations...

        </div>

    `;

    if (!document.getElementById(
        "conversationSpinStyle"
    )) {

        const style =
            document.createElement("style");

        style.id =
            "conversationSpinStyle";

        style.textContent = `

            @keyframes conversationSpin {

                to {
                    transform: rotate(360deg);
                }

            }

        `;

        document.head.appendChild(style);
    }
}


// ============================================================
// EMPTY STATE
// ============================================================

function showEmptyConversation() {

    const container =
        document.getElementById(
            "conversationList"
        );

    if (!container) {
        return;
    }

    container.innerHTML = `

        <div style="
            padding:60px 24px;
            text-align:center;
            color:#94a3b8;
        ">

            <strong style="
                display:block;
                color:#ffffff;
                font-size:16px;
                margin-bottom:8px;
            ">
                No conversations yet
            </strong>

            <p style="
                margin:0;
                font-size:13px;
                line-height:1.6;
                color:#64748b;
            ">
                Conversations will appear here when customers message your AI assistant.
            </p>

        </div>

    `;
}


// ============================================================
// ERROR
// ============================================================

function showConversationError(
    message
) {

    const container =
        document.getElementById(
            "conversationList"
        );

    if (!container) {
        return;
    }

    container.innerHTML = `

        <div style="
            padding:50px 24px;
            text-align:center;
            color:#f87171;
        ">

            <strong style="
                display:block;
                font-size:15px;
            ">
                Unable to load conversations
            </strong>

            <p style="
                margin:10px 0 18px;
                font-size:13px;
                line-height:1.6;
                color:#94a3b8;
            ">

                ${escapeHTML(message)}

            </p>

            <button
                id="retryConversations"
                style="
                    padding:10px 18px;
                    border:0;
                    border-radius:10px;
                    background:linear-gradient(135deg, #10b981, #059669);
                    color:white;
                    cursor:pointer;
                    font-size:13px;
                    font-weight:700;
                    box-shadow: 0 4px 12px rgba(16,185,129,0.3);
                "
            >
                Try Again
            </button>

        </div>

    `;

    const retry =
        document.getElementById(
            "retryConversations"
        );

    if (retry) {

        retry.addEventListener(
            "click",
            loadConversations
        );

    }
}


// ============================================================
// HELPERS
// ============================================================

function getCustomerName(
    conversation
) {

    return (
        conversation.customer_name ||
        conversation.customerName ||
        conversation.name ||
        conversation.customer?.name ||
        conversation.customer?.full_name ||
        "Customer"
    );
}


function getLastMessage(
    conversation
) {

    return (
        conversation.last_message ||
        conversation.lastMessage ||
        conversation.message ||
        conversation.preview ||
        conversation.messages?.[
            conversation.messages.length - 1
        ]?.content ||
        "No message"
    );
}


function getConversationTime(
    conversation
) {

    return formatTime(
        conversation.created_at ||
        conversation.updated_at ||
        conversation.timestamp ||
        conversation.createdAt
    );
}


function formatTime(value) {

    if (!value) {
        return "";
    }

    const date =
        new Date(value);

    if (Number.isNaN(
        date.getTime()
    )) {

        return String(value);
    }

    return date.toLocaleTimeString(
        [],
        {
            hour: "numeric",
            minute: "2-digit"
        }
    );
}


function getInitials(name) {

    if (!name) {
        return "CU";
    }

    return name
        .trim()
        .split(/\s+/)
        .map(
            word =>
                word.charAt(0)
        )
        .join("")
        .substring(0, 2)
        .toUpperCase();
}


function getAvatarColor(index) {

    const colors = [
        "green",
        "blue",
        "purple",
        "amber"
    ];

    return colors[
        index % colors.length
    ];
}


function updateElement(
    id,
    value
) {

    const element =
        document.getElementById(id);

    if (element) {

        element.textContent =
            value;

    }
}


function escapeHTML(value) {

    return String(value ?? "")
        .replace(
            /&/g,
            "&amp;"
        )
        .replace(
            /</g,
            "&lt;"
        )
        .replace(
            />/g,
            "&gt;"
        )
        .replace(
            /"/g,
            "&quot;"
        )
        .replace(
            /'/g,
            "&#039;"
        );
}
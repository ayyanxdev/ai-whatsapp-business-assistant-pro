"use strict";

const CONFIG = {
    API_URL: "http://127.0.0.1:8000",
    API_PREFIX: "/api",

    get API_BASE_URL() {
        return this.API_URL + this.API_PREFIX;
    }
};

window.CONFIG = CONFIG;

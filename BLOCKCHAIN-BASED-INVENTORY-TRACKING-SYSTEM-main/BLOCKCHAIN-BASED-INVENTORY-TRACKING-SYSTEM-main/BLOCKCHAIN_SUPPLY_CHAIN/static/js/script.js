
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    // -----------------------------------------
    // MOBILE NAVIGATION
    // -----------------------------------------
    const menuButton = document.querySelector(".menu-toggle");
    const navigation = document.querySelector(".nav-links");

    if (menuButton && navigation) {
        menuButton.addEventListener("click", () => {
            const isOpen = navigation.classList.toggle("open");

            menuButton.setAttribute("aria-expanded", String(isOpen));
            menuButton.setAttribute(
                "aria-label",
                isOpen ? "Close navigation" : "Open navigation"
            );

            menuButton.textContent = isOpen ? "✕" : "☰";
        });

        navigation.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => {
                navigation.classList.remove("open");
                menuButton.setAttribute("aria-expanded", "false");
                menuButton.setAttribute("aria-label", "Open navigation");
                menuButton.textContent = "☰";
            });
        });

        document.addEventListener("click", (event) => {
            if (
                !navigation.contains(event.target) &&
                !menuButton.contains(event.target)
            ) {
                navigation.classList.remove("open");
                menuButton.setAttribute("aria-expanded", "false");
                menuButton.textContent = "☰";
            }
        });
    }

    // -----------------------------------------
    // PRODUCT TABLE SEARCH
    // -----------------------------------------
    document.querySelectorAll("[data-table-search]").forEach((input) => {
        const table = document.getElementById(
            input.dataset.tableSearch
        );

        if (!table) return;

        input.addEventListener("input", () => {
            const query = input.value.trim().toLowerCase();

            table.querySelectorAll("tbody tr").forEach((row) => {
                const isMatch = row.textContent
                    .toLowerCase()
                    .includes(query);

                row.hidden = !isMatch;
            });
        });
    });

    // -----------------------------------------
    // PRODUCTION DATE RESTRICTION
    // -----------------------------------------
    const productionDate = document.getElementById("production_date");

    if (productionDate) {
        const now = new Date();
        const localToday = [
            now.getFullYear(),
            String(now.getMonth() + 1).padStart(2, "0"),
            String(now.getDate()).padStart(2, "0")
        ].join("-");

        productionDate.max = localToday;
    }

    // -----------------------------------------
    // PRODUCT ID NORMALIZATION
    // -----------------------------------------
    const productIdInput = document.getElementById("product_id");

    if (productIdInput) {
        productIdInput.addEventListener("input", () => {
            productIdInput.setCustomValidity("");

            if (
                productIdInput.value &&
                !/^[A-Za-z0-9_-]+$/.test(productIdInput.value)
            ) {
                productIdInput.setCustomValidity(
                    "Use letters, numbers, hyphens or underscores only."
                );
            }
        });
    }

    // -----------------------------------------
    // FORM VALIDATION AND LOADING STATE
    // -----------------------------------------
    document.querySelectorAll("form[data-validate-form]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!form.checkValidity()) {
                event.preventDefault();
                form.reportValidity();
                return;
            }

            const submitButton = form.querySelector(
                'button[type="submit"]'
            );

            if (submitButton) {
                // Avoid repeated clicks while a request is submitted.
                // This does not replace server-side validation.
                submitButton.disabled = true;
                submitButton.dataset.originalText =
                    submitButton.textContent.trim();
                submitButton.textContent = "Processing...";
                submitButton.setAttribute("aria-busy", "true");
            }
        });
    });

    // -----------------------------------------
    // FLASH MESSAGE AUTO-DISMISS
    // -----------------------------------------
    document.querySelectorAll(".flash-message").forEach((message) => {
        // Leave the message visible; do not use timers.
        message.setAttribute("role", "status");
    });

    // -----------------------------------------
    // HASH DISPLAY
    // -----------------------------------------
    document.querySelectorAll(".hash-box code").forEach((hash) => {
        hash.title = hash.textContent.trim();
    });

    console.info("ChainTrace frontend initialized.");
});

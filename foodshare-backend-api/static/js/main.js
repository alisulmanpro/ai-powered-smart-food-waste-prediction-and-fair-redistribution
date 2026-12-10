(function () {
    "use strict";

    let navigationInProgress = false;

    function getMain() {
        return document.querySelector(".fs-main");
    }

    function closeSidebar() {
        const sidebar = document.getElementById("sidebar");
        const overlay = document.getElementById("sidebarOverlay");

        if (sidebar) sidebar.classList.remove("open");
        if (overlay) overlay.classList.remove("show");
    }

    function initializeSidebarControls() {
        const sidebar = document.getElementById("sidebar");
        const overlay = document.getElementById("sidebarOverlay");
        const openButton = document.getElementById("openSidebar");
        const closeButton = document.getElementById("closeSidebar");

        if (openButton) {
            openButton.onclick = function () {
                if (sidebar) sidebar.classList.add("open");
                if (overlay) overlay.classList.add("show");
            };
        }

        if (closeButton) closeButton.onclick = closeSidebar;
        if (overlay) overlay.onclick = closeSidebar;
    }

    function initializePageFeatures() {
        const searchInput = document.getElementById("dashboardSearch");
        const exportButton = document.getElementById("exportButton");

        if (searchInput) {
            searchInput.oninput = function () {
                const term = this.value.toLowerCase().trim();

                document.querySelectorAll("#allocationTable tbody tr")
                    .forEach(function (row) {
                        row.style.display = row.textContent.toLowerCase()
                            .includes(term) ? "" : "none";
                    });
            };
        }

        if (exportButton) {
            exportButton.onclick = function () {
                const table = document.getElementById("allocationTable");
                if (!table) return;

                const rows = Array.from(table.querySelectorAll("tr"))
                    .filter(row => row.style.display !== "none");

                const csv = rows.map(row =>
                    Array.from(row.querySelectorAll("th, td"))
                        .map(cell => '"' + cell.innerText.replace(/"/g, '""') + '"')
                        .join(",")
                ).join("\n");

                const blob = new Blob([csv], {
                    type: "text/csv;charset=utf-8;"
                });

                const url = URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url;
                link.download = "foodshare-allocations.csv";
                document.body.appendChild(link);
                link.click();
                link.remove();
                URL.revokeObjectURL(url);
            };
        }
    }

    function updateActiveNavigation(url) {
        const currentPath = new URL(url, window.location.origin).pathname;

        const routes = [
            { key: "dashboard", test: path => path === "/dashboard/" },
            { key: "verify-users", test: path => path.startsWith("/verify-users/") || path.startsWith("/organizations/") },
            { key: "users", test: path => path.startsWith("/users/") },
            { key: "allocations", test: path => path.startsWith("/allocations/") },
            { key: "collections", test: path => path.startsWith("/collections/") },
            { key: "data-models", test: path => path === "/data-models/" },
            { key: "model-details", test: path => path.startsWith("/data-models/details/") },
            { key: "upload-data", test: path => path.startsWith("/upload-data/") },
            { key: "settings", test: path => path.startsWith("/settings/") },
            { key: "audit-log", test: path => path.startsWith("/audit-log/") }
        ];

        let activeKey = null;
        for (const route of routes) {
            if (route.test(currentPath)) {
                activeKey = route.key;
                break;
            }
        }

        document.querySelectorAll(".fs-nav-link[data-nav-key], .fs-subnav-link[data-nav-key]")
            .forEach(link => {
                link.classList.toggle("active", link.dataset.navKey === activeKey);
            });

        const group = document.getElementById("dataModelsGroup");
        const submenu = document.getElementById("dataModelsSubnav");
        const parent = document.querySelector('.fs-nav-parent[data-nav-key="data-models"]');

        const showSubmenu = activeKey === "data-models" || activeKey === "model-details";

        if (submenu) submenu.hidden = !showSubmenu;
        if (parent) {
            parent.setAttribute("aria-expanded", showSubmenu ? "true" : "false");
            parent.classList.toggle("active", activeKey === "data-models" || activeKey === "model-details");
        }
    }


    async function navigate(url, addHistory) {
        if (navigationInProgress) return;

        const currentMain = getMain();
        if (!currentMain) {
            window.location.href = url;
            return;
        }

        navigationInProgress = true;

        try {
            const response = await fetch(url, {
                method: "GET",
                credentials: "same-origin",
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (!response.ok || !response.headers.get("content-type")?.includes("text/html")) {
                window.location.href = url;
                return;
            }

            const html = await response.text();
            const parsed = new DOMParser().parseFromString(html, "text/html");

            // Refresh the persistent sidebar's live pending-user count.
            const incomingBadge = parsed.querySelector(".fs-nav-count");
            const currentBadge = document.querySelector(".fs-nav-count");
            if (incomingBadge && currentBadge) {
                currentBadge.textContent = incomingBadge.textContent.trim();
            }

            const nextMain = parsed.querySelector(".fs-main");

            if (!nextMain) {
                window.location.href = url;
                return;
            }

            // Keep the current sidebar and its logo mounted.
            currentMain.replaceWith(nextMain);
            document.title = parsed.title || document.title;

            if (addHistory) {
                window.history.pushState({ foodshare: true }, "", url);
            }

            closeSidebar();
            updateActiveNavigation(url);
            initializeSidebarControls();
            initializePageFeatures();

            const newMain = getMain();
            if (newMain) newMain.scrollTop = 0;

        } catch (error) {
            console.error("FoodShare navigation fallback:", error);
            window.location.href = url;
        } finally {
            navigationInProgress = false;
        }
    }



    // Notification panel: delegated events support SPA page changes.
    document.addEventListener("click", function fsNotificationPanelHandler(event) {
        const trigger = event.target.closest("#notificationButton");
        const panel = document.getElementById("notificationPanel");
        const notificationRoot = document.getElementById("fsNotification");
        const profileMenu = document.getElementById("adminProfileMenu");
        const profileTrigger = document.querySelector("[data-profile-toggle]");

        if (!panel) return;

        if (trigger) {
            const willOpen = panel.hidden;
            panel.hidden = !willOpen;
            trigger.setAttribute("aria-expanded", willOpen ? "true" : "false");

            if (profileMenu) profileMenu.hidden = true;
            if (profileTrigger) profileTrigger.setAttribute("aria-expanded", "false");
            return;
        }

        if (notificationRoot && !notificationRoot.contains(event.target)) {
            panel.hidden = true;
            const button = document.getElementById("notificationButton");
            if (button) button.setAttribute("aria-expanded", "false");
        }
    });

    // Admin profile dropdown: delegated handlers remain valid after SPA navigation.
    document.addEventListener("click", function (event) {
        const trigger = event.target.closest("[data-profile-toggle]");
        const openProfile = document.querySelector("#adminProfileMenu");
        const openTrigger = document.querySelector("[data-profile-toggle]");

        if (trigger) {
            const menu = document.getElementById("adminProfileMenu");
            const willOpen = menu && menu.hidden;

            if (menu) menu.hidden = !willOpen;
            if (trigger) trigger.setAttribute("aria-expanded", willOpen ? "true" : "false");
            return;
        }

        if (openProfile && !event.target.closest("#adminProfile")) {
            openProfile.hidden = true;
            if (openTrigger) openTrigger.setAttribute("aria-expanded", "false");
        }
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            const menu = document.getElementById("adminProfileMenu");
            const trigger = document.querySelector("[data-profile-toggle]");
            const notificationPanel = document.getElementById("notificationPanel");
            const notificationButton = document.getElementById("notificationButton");
            if (menu) menu.hidden = true;
            if (trigger) trigger.setAttribute("aria-expanded", "false");
            if (notificationPanel) notificationPanel.hidden = true;
            if (notificationButton) notificationButton.setAttribute("aria-expanded", "false");
        }
    });

    document.addEventListener("click", function (event) {
        const link = event.target.closest("a[href]");
        if (!link) return;

        if (
            event.defaultPrevented ||
            event.button !== 0 ||
            event.metaKey || event.ctrlKey || event.shiftKey || event.altKey ||
            link.target === "_blank" ||
            link.hasAttribute("download")
        ) return;

        const url = new URL(link.href, window.location.href);

        if (
            url.origin !== window.location.origin ||
            url.pathname === window.location.pathname && url.search === window.location.search ||
            link.getAttribute("href").startsWith("#")
        ) return;

        if (!getMain()) return;

        event.preventDefault();
        navigate(url.href, true);
    });

    window.addEventListener("popstate", function () {
        navigate(window.location.href, false);
    });

    document.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
            const search = document.getElementById("dashboardSearch");
            if (search) {
                event.preventDefault();
                search.focus();
            }
        }
    });

    function initialize() {
        initializeSidebarControls();
        initializePageFeatures();
        updateActiveNavigation(window.location.href);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialize);
    } else {
        initialize();
    }
})();


document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const openButton = document.getElementById("openSidebar");
    const closeButton = document.getElementById("closeSidebar");

    function openSidebar() {
        if (!sidebar || !overlay) return;
        sidebar.classList.add("open");
        overlay.classList.add("show");
    }

    function closeSidebar() {
        if (!sidebar || !overlay) return;
        sidebar.classList.remove("open");
        overlay.classList.remove("show");
    }

    if (openButton) {
        openButton.addEventListener("click", openSidebar);
    }

    if (closeButton) {
        closeButton.addEventListener("click", closeSidebar);
    }

    if (overlay) {
        overlay.addEventListener("click", closeSidebar);
    }

    // Search allocations table rows
    const searchInput = document.getElementById("dashboardSearch");
    const tableRows = document.querySelectorAll("#allocationTable tbody tr");

    if (searchInput) {
        searchInput.addEventListener("input", function () {
            const searchTerm = this.value.toLowerCase().trim();

            tableRows.forEach(function (row) {
                const rowText = row.textContent.toLowerCase();
                row.style.display = rowText.includes(searchTerm) ? "" : "none";
            });
        });
    }

    // Export visible allocation rows as CSV
    const exportButton = document.getElementById("exportButton");

    if (exportButton) {
        exportButton.addEventListener("click", function () {
            const table = document.getElementById("allocationTable");

            if (!table) return;

            const rows = Array.from(table.querySelectorAll("tr"))
                .filter(function (row) {
                    return row.style.display !== "none";
                });

            const csv = rows.map(function (row) {
                return Array.from(row.querySelectorAll("th, td"))
                    .map(function (cell) {
                        return '"' + cell.innerText.replace(/"/g, '""') + '"';
                    })
                    .join(",");
            }).join("\n");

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
        });
    }

    // Keyboard shortcut focuses dashboard search
    document.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
            if (searchInput) {
                event.preventDefault();
                searchInput.focus();
            }
        }
    });
});

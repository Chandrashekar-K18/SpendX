const form = document.getElementById("budget-form");
if (form) {
    const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;
    const currencySelect = document.getElementById("budget-currency");
    let budgets = [];
    const refreshBudgetAmount = () => {
        const current = budgets.find((budget) => budget.month === `${form.dataset.month}-01` && budget.currency === currencySelect.value);
        document.getElementById("budget-amount").value = current ? current.amount : "";
    };
    fetch("/api/budgets/").then((response) => response.ok ? response.json() : []).then((items) => {
        budgets = items;
        refreshBudgetAmount();
    });
    currencySelect.addEventListener("change", refreshBudgetAmount);
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const month = `${form.dataset.month}-01`;
        const amount = document.getElementById("budget-amount").value;
        const currency = currencySelect.value;
        const existing = budgets.find((budget) => budget.month === month && budget.currency === currency);
        const existingId = existing?.id;
        const response = await fetch(existingId ? `/api/budgets/${existingId}/` : "/api/budgets/", {
            method: existingId ? "PATCH" : "POST",
            headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
            body: JSON.stringify({ month, amount, currency })
        });
        if (response.ok) window.location.reload();
        else {
            const error = await response.json().catch(() => ({}));
            alert(Object.values(error).flat().join(" ") || "Could not save budget.");
        }
    });
}

document.querySelectorAll("[data-trend-tab]").forEach((tab) => {
    tab.addEventListener("click", () => {
        const currency = tab.dataset.trendTab;
        document.querySelectorAll("[data-trend-tab]").forEach((item) => {
            const active = item === tab;
            item.classList.toggle("is-active", active);
            item.setAttribute("aria-selected", String(active));
        });
        document.querySelectorAll("[data-trend-panel]").forEach((panel) => {
            panel.hidden = panel.dataset.trendPanel !== currency;
        });
    });
});

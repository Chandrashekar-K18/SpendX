// The session cookie identifies the user; Django's CSRF token protects write requests.
const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;
const expenseForm = document.getElementById("expense-form");
const expenseMessage = document.getElementById("form-message");
const listMessage = document.getElementById("list-message");
const expenseList = document.getElementById("expense-list");

function setBusy(button, busy, busyLabel) {
    if (!button) return;
    if (busy) {
        button.dataset.idleLabel = button.textContent;
        button.textContent = busyLabel;
        button.disabled = true;
    } else {
        button.textContent = button.dataset.idleLabel || button.textContent;
        button.disabled = false;
    }
}

function showMessage(element, message, success = false) {
    element.textContent = message;
    element.classList.toggle("success", success);
}

function escapeHtml(value) {
    // Escape user-controlled values before inserting them into table HTML.
    return String(value ?? "").replace(/[&<>"']/g, (character) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[character]);
}

async function apiRequest(url, options = {}) {
    // Keep API request setup centralized so JSON, CSRF, and errors behave
    // consistently across create, update, delete, and filter operations.
    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
            ...(options.headers || {})
        }
    });
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(Object.values(error).flat().join(" ") || `Request failed (${response.status}).`);
    }
    return response.status === 204 ? null : response.json();
}

async function loadExpenses() {
    listMessage.textContent = "";
    const parameters = new URLSearchParams();
    const category = document.getElementById("filter-category").value;
    const currency = document.getElementById("filter-currency").value;
    const month = document.getElementById("filter-month").value;
    const search = document.getElementById("filter-search").value.trim();
    const start = document.getElementById("filter-start").value;
    const end = document.getElementById("filter-end").value;
    const ordering = document.getElementById("filter-order").value;
    // URLSearchParams encodes filter values safely for the API query string.
    if (category) parameters.set("category", category);
    if (currency) parameters.set("currency", currency);
    if (month) parameters.set("month", month);
    if (search) parameters.set("search", search);
    if (start) parameters.set("start_date", start);
    if (end) parameters.set("end_date", end);
    parameters.set("ordering", ordering);
    try {
        const expenses = await apiRequest(`/api/expenses/?${parameters.toString()}`);
        if (!expenses.length) {
            expenseList.innerHTML = '<p class="muted">No expenses match these filters.</p>';
            return;
        }
        // Build the table from API data, escaping every user-controlled field.
        expenseList.innerHTML = `<table><thead><tr><th>Title</th><th>Category</th><th>Date</th><th>Amount</th><th>Note</th><th></th></tr></thead><tbody>${
            expenses.map((item) => `<tr>
                <td>${escapeHtml(item.title)}</td><td>${escapeHtml(item.category_name)}</td>
                <td>${escapeHtml(item.date)}</td><td><span data-money data-amount="${escapeHtml(item.amount)}" data-currency="${escapeHtml(item.currency || "INR")}"></span> (${escapeHtml(item.currency || "INR")})</td>
                <td>${escapeHtml(item.note)}</td>
                <td class="actions"><button type="button" data-edit="${item.id}">Edit</button>
                <button type="button" class="danger" data-delete="${item.id}">Delete</button></td>
            </tr>`).join("")
        }</tbody></table>`;
        renderMoneyElements(expenseList);
    } catch (error) {
        showMessage(listMessage, error.message);
    }
}

function resetForm() {
    // Reset both the form fields and edit-only UI state.
    expenseForm.reset();
    document.getElementById("expense-id").value = "";
    document.getElementById("form-heading").textContent = "Add an expense";
    document.getElementById("save-button").textContent = "Save expense";
    document.getElementById("cancel-edit").classList.add("hidden");
}

expenseForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const id = document.getElementById("expense-id").value;
    const saveButton = document.getElementById("save-button");
    // A hidden expense ID selects update mode; otherwise this creates a row.
    const data = {
        title: document.getElementById("title").value.trim(),
        amount: document.getElementById("amount").value,
        currency: document.getElementById("currency").value,
        category: document.getElementById("category").value,
        date: document.getElementById("date").value,
        note: document.getElementById("note").value
    };
    try {
        setBusy(saveButton, true, id ? "Updating…" : "Saving…");
        await apiRequest(id ? `/api/expenses/${id}/` : "/api/expenses/", {
            method: id ? "PUT" : "POST", body: JSON.stringify(data)
        });
        showMessage(expenseMessage, id ? "Expense updated." : "Expense added.", true);
        resetForm();
        await loadExpenses();
    } catch (error) {
        showMessage(expenseMessage, error.message);
    } finally {
        setBusy(saveButton, false);
    }
});

expenseList.addEventListener("click", async (event) => {
    const editId = event.target.dataset.edit;
    const deleteId = event.target.dataset.delete;
    if (editId) {
        // Fetch the full record before filling the form, because the list only
        // contains the fields needed for display.
        try {
            const item = await apiRequest(`/api/expenses/${editId}/`);
            document.getElementById("expense-id").value = item.id;
            document.getElementById("title").value = item.title;
            document.getElementById("amount").value = item.amount;
            document.getElementById("currency").value = item.currency || "INR";
            document.getElementById("category").value = item.category;
            document.getElementById("date").value = item.date;
            document.getElementById("note").value = item.note;
            document.getElementById("form-heading").textContent = "Edit expense";
            document.getElementById("save-button").textContent = "Update expense";
            document.getElementById("cancel-edit").classList.remove("hidden");
            expenseForm.scrollIntoView({ behavior: "smooth" });
        } catch (error) {
            showMessage(listMessage, error.message);
        }
    }
    if (deleteId && window.confirm("Delete this expense?")) {
        try {
            await apiRequest(`/api/expenses/${deleteId}/`, { method: "DELETE" });
            await loadExpenses();
        } catch (error) {
            showMessage(listMessage, error.message);
        }
    }
});

document.getElementById("cancel-edit").addEventListener("click", resetForm);
document.getElementById("filter-category").addEventListener("change", loadExpenses);
document.getElementById("filter-currency").addEventListener("change", loadExpenses);
document.getElementById("filter-month").addEventListener("change", loadExpenses);
document.getElementById("filter-start").addEventListener("change", loadExpenses);
document.getElementById("filter-end").addEventListener("change", loadExpenses);
document.getElementById("filter-order").addEventListener("change", loadExpenses);
document.getElementById("apply-filters").addEventListener("click", loadExpenses);
let searchTimer;
document.getElementById("filter-search").addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadExpenses, 250);
});
document.getElementById("clear-filters").addEventListener("click", () => {
    document.getElementById("filter-category").value = "";
    document.getElementById("filter-currency").value = "";
    document.getElementById("filter-month").value = "";
    document.getElementById("filter-search").value = "";
    document.getElementById("filter-start").value = "";
    document.getElementById("filter-end").value = "";
    document.getElementById("filter-order").value = "-date";
    loadExpenses();
});
loadExpenses();

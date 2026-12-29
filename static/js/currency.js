function formatMoney(amount, currency) {
    const symbols = { INR: "₹", USD: "$", EUR: "€" };
    const code = Object.hasOwn(symbols, currency) ? currency : "INR";
    const formattedAmount = new Intl.NumberFormat(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(Number(amount));
    return `${symbols[code]}${formattedAmount}`;
}

function renderMoneyElements(root = document) {
    root.querySelectorAll("[data-money]").forEach((element) => {
        element.textContent = formatMoney(element.dataset.amount, element.dataset.currency);
    });
}

document.addEventListener("DOMContentLoaded", () => renderMoneyElements());

function formatMoney(amount, currency) {
    const symbols = { INR: "₹", USD: "$", EUR: "€" };
    const code = Object.hasOwn(symbols, currency) ? currency : "INR";
    const formattedAmount = new Intl.NumberFormat(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(Number(amount));
    return `${symbols[code]}${formattedAmount}`;
}

document.addEventListener("DOMContentLoaded", () => {
    const textNodes = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const corruptedSeparator = String.fromCodePoint(0x00c2, 0x00b7);
    let node;
    while ((node = textNodes.nextNode())) node.nodeValue = node.nodeValue.replaceAll(corruptedSeparator, "·");
});

function renderMoneyElements(root = document) {
    root.querySelectorAll("[data-money]").forEach((element) => {
        element.textContent = formatMoney(element.dataset.amount, element.dataset.currency);
    });
}

document.addEventListener("DOMContentLoaded", () => {
    renderMoneyElements();
    const textNodes = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = textNodes.nextNode())) node.nodeValue = node.nodeValue.replaceAll("Â·", "·");
});

// Keep currency symbols encoded safely even if this file is served from a legacy checkout.
function formatMoney(amount, currency) {
    const symbols = { INR: String.fromCodePoint(0x20b9), USD: "$", EUR: String.fromCodePoint(0x20ac) };
    const code = Object.hasOwn(symbols, currency) ? currency : "INR";
    const formattedAmount = new Intl.NumberFormat(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(Number(amount));
    return `${symbols[code]}${formattedAmount}`;
}

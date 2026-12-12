/* =====================================================
   TenderIQ Compare JavaScript (Multi-Page Safe)
===================================================== */

document.addEventListener("DOMContentLoaded", function () {
    // ==========================================
    // Score Circle Animation & Counter
    // ==========================================
    const scoreCircle = document.querySelector(".score-circle");

    if (scoreCircle) {
        scoreCircle.animate(
            [
                { transform: "scale(0.5)", opacity: 0 },
                { transform: "scale(1)", opacity: 1 }
            ],
            {
                duration: 700,
                easing: "ease-out"
            }
        );

        const finalValue = parseFloat(scoreCircle.textContent.replace("%", ""));
        if (!isNaN(finalValue) && finalValue > 0) {
            const step = finalValue / 50;
            let current = 0;

            const interval = setInterval(function () {
                current += step;
                if (current >= finalValue) {
                    current = finalValue;
                    clearInterval(interval);
                }
                scoreCircle.textContent = current.toFixed(2) + "%";
            }, 20);
        }
    }

    // ==========================================
    // Progress Bar Animation
    // ==========================================
    const progressBar = document.getElementById("progressBar");

    if (progressBar) {
        const progress = progressBar.dataset.progress || "0";
        progressBar.style.width = "0%";

        setTimeout(() => {
            progressBar.style.width = progress + "%";
        }, 100);
    }

    // ==========================================
    // Clause Live Search (compare_clauses.html)
    // ==========================================
    const searchInput = document.getElementById("clauseSearch");

    if (searchInput) {
        searchInput.addEventListener("keyup", function () {
            const value = this.value.toLowerCase();
            const cards = document.querySelectorAll(".clause-card");

            cards.forEach((card) => {
                const text = card.innerText.toLowerCase();
                card.style.display = text.includes(value) ? "block" : "none";
            });
        });
    }

    // ==========================================
    // Critical Risk Pulse Animation
    // ==========================================
    document.querySelectorAll(".risk-box").forEach((card) => {
        if (card.dataset.risk === "Critical Risk") {
            card.animate(
                [
                    { transform: "translateX(-5px)" },
                    { transform: "translateX(5px)" },
                    { transform: "translateX(0px)" }
                ],
                { duration: 400 }
            );
        }
    });

    // ==========================================
    // Scroll To Top Button (if present)
    // ==========================================
    const topButton = document.getElementById("scrollTop");

    if (topButton) {
        window.addEventListener("scroll", () => {
            topButton.style.display = window.scrollY > 300 ? "block" : "none";
        });

        topButton.addEventListener("click", () => {
            window.scrollTo({
                top: 0,
                behavior: "smooth"
            });
        });
    }
});

// ==========================================
// Clause Expand / Collapse Toggle
// ==========================================
function toggleClause(button) {
    const details = button.nextElementSibling;
    if (!details) return;

    if (details.style.display === "block") {
        details.style.display = "none";
        button.textContent = "View Details";
    } else {
        details.style.display = "block";
        button.textContent = "Hide Details";
    }
}

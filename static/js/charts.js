/* ======================================
   TenderIQ Analytics Charts
====================================== */

document.addEventListener("DOMContentLoaded", function () {
    const chartDataEl = document.getElementById("chart-data");
    if (!chartDataEl) return;

    const chartData = JSON.parse(chartDataEl.textContent);

    const similarityCanvas = document.getElementById("similarityChart");
    if (similarityCanvas && chartData.similarity_chart) {
        new Chart(similarityCanvas, {
            type: "pie",
            data: {
                labels: chartData.similarity_chart.labels,
                datasets: [
                    {
                        data: chartData.similarity_chart.values,
                        backgroundColor: ["#22c55e", "#f59e0b", "#ef4444", "#3b82f6"]
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    const riskCanvas = document.getElementById("riskChart");
    if (riskCanvas && chartData.risk_chart) {
        new Chart(riskCanvas, {
            type: "pie",
            data: {
                labels: chartData.risk_chart.labels,
                datasets: [
                    {
                        data: chartData.risk_chart.values,
                        backgroundColor: ["#dc2626", "#f97316", "#eab308", "#16a34a", "#2563eb"]
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    const priorityCanvas = document.getElementById("priorityChart");
    if (priorityCanvas && chartData.priority_chart) {
        new Chart(priorityCanvas, {
            type: "bar",
            data: {
                labels: chartData.priority_chart.labels,
                datasets: [
                    {
                        label: "Priority",
                        data: chartData.priority_chart.values,
                        backgroundColor: "#2563eb",
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    const dashboardCanvas = document.getElementById("dashboardChart");
    if (dashboardCanvas && chartData.dashboard_chart) {
        new Chart(dashboardCanvas, {
            type: "bar",
            data: {
                labels: chartData.dashboard_chart.labels,
                datasets: [
                    {
                        label: "Score",
                        data: chartData.dashboard_chart.values,
                        backgroundColor: "#059669",
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }
});
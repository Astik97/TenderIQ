document.addEventListener("DOMContentLoaded", function () {
    const textArea = document.getElementById("tenderText");
    const copyBtn = document.getElementById("copyBtn");
    const downloadBtn = document.getElementById("downloadBtn");
    const toast = document.getElementById("toast");

    if (!textArea) return;

    function showToast() {
        if (!toast) return;
        toast.classList.add("show");
        setTimeout(() => {
            toast.classList.remove("show");
        }, 2000);
    }

    if (copyBtn) {
        copyBtn.addEventListener("click", function () {
            if (navigator.clipboard && window.isSecureContext) {
                navigator.clipboard.writeText(textArea.value).then(showToast);
            } else {
                textArea.select();
                document.execCommand("copy");
                showToast();
            }
        });
    }

    if (downloadBtn) {
        downloadBtn.addEventListener("click", function () {
            const blob = new Blob([textArea.value], { type: "text/plain;charset=utf-8" });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = "Extracted_Tender.txt";
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(url);
        });
    }

    const rawText = textArea.value || "";
    const trimmedText = rawText.trim();
    const wordCount = trimmedText ? trimmedText.split(/\s+/).length : 0;

    const charCountEl = document.getElementById("charCount");
    const wordCountEl = document.getElementById("wordCount");

    if (charCountEl) {
        charCountEl.textContent = "Characters : " + rawText.length;
    }
    if (wordCountEl) {
        wordCountEl.textContent = "Words : " + wordCount;
    }
});
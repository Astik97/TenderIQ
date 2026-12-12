/* ==========================================
   TenderIQ Dashboard JavaScript
========================================== */

document.addEventListener("DOMContentLoaded", function () {
    // ==========================================
    // Upload Form Handling
    // ==========================================
    const uploadForm = document.getElementById("uploadForm") || document.querySelector(".upload-form");
    const tenderFiles = document.getElementById("tenderFiles") || (uploadForm ? uploadForm.querySelector('input[type="file"]') : null);
    const uploadButton = document.getElementById("uploadButton") || (uploadForm ? uploadForm.querySelector('button[type="submit"]') : null);
    const selectedFiles = document.getElementById("selectedFiles");

    if (tenderFiles && selectedFiles) {
        tenderFiles.addEventListener("change", function () {
            if (this.files.length === 0) {
                selectedFiles.innerHTML = "";
                return;
            }

            let html = "<strong>Selected Files</strong><br><br>";
            for (const file of this.files) {
                html += "📄 " + file.name + "<br>";
            }
            selectedFiles.innerHTML = html;
        });
    }

    if (uploadForm) {
        uploadForm.addEventListener("submit", function (e) {
            if (tenderFiles && tenderFiles.files.length === 0) {
                e.preventDefault();
                alert("Please select at least one tender file.");
                return;
            }

            if (uploadButton) {
                uploadButton.disabled = true;
                uploadButton.textContent = "Uploading...";
            }
        });
    }

    // ==========================================
    // Compare Form Validation & Loading State
    // ==========================================
    const compareForm = document.getElementById("compareForm");

    if (compareForm) {
        compareForm.addEventListener("submit", function (e) {
            const checked = document.querySelectorAll('input[name="selected_tenders"]:checked');

            if (checked.length !== 2) {
                e.preventDefault();
                alert("Please select exactly TWO tenders to compare.");
                return;
            }

            const compareBtn = compareForm.querySelector('button[type="submit"]');
            if (compareBtn) {
                compareBtn.disabled = true;
                compareBtn.textContent = "Analyzing Tenders (AI)...";
            }
        });
    }

    // ==========================================
    // Delete Confirmation
    // ==========================================
    const deleteButtons = document.querySelectorAll(".delete-link");

    deleteButtons.forEach(function (button) {
        button.addEventListener("click", function (e) {
            if (!confirm("Do you really want to delete this tender?")) {
                e.preventDefault();
            }
        });
    });
});

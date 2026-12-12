/* ==========================================
   Show / Hide Password
========================================== */

function togglePassword(inputId, icon) {
    const input = document.getElementById(inputId);
    if (!input) return;

    const eye = icon.querySelector("i");
    if (input.type === "password") {
        input.type = "text";
        if (eye) {
            eye.classList.remove("fa-eye");
            eye.classList.add("fa-eye-slash");
        }
    } else {
        input.type = "password";
        if (eye) {
            eye.classList.remove("fa-eye-slash");
            eye.classList.add("fa-eye");
        }
    }
}

document.addEventListener("DOMContentLoaded", function () {
    /* ==========================================
       Password Strength Checker
    ========================================== */
    const passwordInput = document.getElementById("password");
    const strengthBox = document.getElementById("passwordStrength");

    if (passwordInput && strengthBox) {
        passwordInput.addEventListener("input", function () {
            const password = passwordInput.value;
            let strength = "";
            let color = "";

            if (password.length === 0) {
                strength = "";
            } else if (password.length < 6) {
                strength = "Weak Password (minimum 6 characters)";
                color = "#dc2626";
            } else if (
                /[A-Z]/.test(password) &&
                /[a-z]/.test(password) &&
                /[0-9]/.test(password)
            ) {
                strength = "Strong Password";
                color = "#16a34a";
            } else {
                strength = "Medium Password";
                color = "#f59e0b";
            }

            strengthBox.textContent = strength;
            strengthBox.style.color = color;
        });
    }

    /* ==========================================
       Register Form Validation + Loading State
    ========================================== */
    const registerForm = document.getElementById("registerForm");

    if (registerForm) {
        registerForm.addEventListener("submit", function (event) {
            const password = document.getElementById("password").value;
            const confirmPassword = document.getElementById("confirm_password").value;

            if (password !== confirmPassword) {
                event.preventDefault();
                alert("Passwords do not match.");
                return;
            }

            const button = registerForm.querySelector('button[type="submit"]');
            if (button) {
                button.disabled = true;
                button.textContent = "Creating Account...";
            }
        });
    }

    /* ==========================================
       Login Form Loading State
    ========================================== */
    const loginForm = document.getElementById("loginForm");

    if (loginForm) {
        loginForm.addEventListener("submit", function () {
            const button = loginForm.querySelector('button[type="submit"]');
            if (button) {
                button.disabled = true;
                button.textContent = "Logging in...";
            }
        });
    }
});
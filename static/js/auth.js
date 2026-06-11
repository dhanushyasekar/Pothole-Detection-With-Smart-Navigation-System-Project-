function openModal(id) {
    document.getElementById(id).style.display = "flex";
}

function closeModal(id) {
    document.getElementById(id).style.display = "none";
}

window.onclick = function(event) {
    const registerModal = document.getElementById("registerModal");
    const forgotModal = document.getElementById("forgotModal");

    if (event.target === registerModal) {
        registerModal.style.display = "none";
    }

    if (event.target === forgotModal) {
        forgotModal.style.display = "none";
    }
};

document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".toggle-password").forEach(icon => {
        icon.addEventListener("click", function () {
            const input = this.previousElementSibling;
            input.type = input.type === "password" ? "text" : "password";
        });
    });
});
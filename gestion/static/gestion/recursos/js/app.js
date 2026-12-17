var modalButtons = document.querySelectorAll("[data-open-modal]");
for (var modalIndex = 0; modalIndex < modalButtons.length; modalIndex += 1) {
  modalButtons[modalIndex].addEventListener("click", function () {
    var dialog = document.getElementById(this.dataset.openModal);
    if (dialog && typeof dialog.showModal === "function") {
      dialog.showModal();
    }
  });
}

var closeButtons = document.querySelectorAll("[data-close-modal]");
for (var closeIndex = 0; closeIndex < closeButtons.length; closeIndex += 1) {
  closeButtons[closeIndex].addEventListener("click", function () {
    var dialog = this.closest("dialog");
    if (dialog) {
      dialog.close();
    }
  });
}

var deleteDialog = document.getElementById("delete-confirmation-dialog");
var deleteTitle = document.getElementById("delete-confirmation-title");
var deleteMessage = document.getElementById("delete-confirmation-message");
var confirmDeleteButton = document.getElementById("confirm-delete-button");
var formToDelete = null;
var deleteButtons = document.querySelectorAll("[data-confirm-delete]");

for (var deleteIndex = 0; deleteIndex < deleteButtons.length; deleteIndex += 1) {
  deleteButtons[deleteIndex].addEventListener("click", function () {
    var form = this.closest("form");
    if (!form || !deleteDialog || typeof deleteDialog.showModal !== "function") {
      return;
    }

    formToDelete = form;
    deleteTitle.textContent = this.dataset.confirmTitle || "Confirmar eliminación";
    deleteMessage.textContent = this.dataset.confirmMessage || "Esta acción no se puede deshacer.";
    deleteDialog.showModal();
  });
}

if (deleteDialog) {
  deleteDialog.addEventListener("close", function () {
    formToDelete = null;
  });
}

if (confirmDeleteButton) {
  confirmDeleteButton.addEventListener("click", function () {
    var form = formToDelete;
    formToDelete = null;
    deleteDialog.close();

    if (form && typeof form.requestSubmit === "function") {
      form.requestSubmit();
    } else if (form) {
      form.submit();
    }
  });
}

var menuCuenta = document.querySelector(".account-dropdown");

if (menuCuenta) {
  document.addEventListener("click", function (evento) {
    if (menuCuenta.open && !menuCuenta.contains(evento.target)) {
      menuCuenta.open = false;
    }
  });
}
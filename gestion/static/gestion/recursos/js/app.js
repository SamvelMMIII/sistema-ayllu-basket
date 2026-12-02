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
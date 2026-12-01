var toast = document.querySelector(".toast");
var toastTimer;

function notify(message) {
  if (!toast) {
    return;
  }

  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () {
    toast.classList.remove("show");
  }, 2600);
}

function updatePaymentsTable() {
  var searchField = document.querySelector(
    '[data-filter-search="payments-table"]'
  );
  var statusFilter = document.querySelector(
    '[data-filter-select="payments-table"]'
  );
  var searchText = searchField ? searchField.value.trim().toLowerCase() : "";
  var selectedStatus = statusFilter ? statusFilter.value : "";
  var rows = document.querySelectorAll("#payments-table tbody tr");
  var visibleRows = 0;

  for (var rowIndex = 0; rowIndex < rows.length; rowIndex += 1) {
    var row = rows[rowIndex];
    var matchesSearch = row.textContent.toLowerCase().indexOf(searchText) !== -1;
    var matchesStatus = !selectedStatus || row.dataset.status === selectedStatus;

    row.hidden = !(matchesSearch && matchesStatus);
    if (!row.hidden) {
      visibleRows += 1;
    }
  }

  var emptyMessage = document.getElementById("payments-empty");
  if (emptyMessage) {
    emptyMessage.style.display = visibleRows ? "none" : "block";
  }
}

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

var searchField = document.querySelector('[data-filter-search="payments-table"]');
if (searchField) {
  searchField.addEventListener("input", updatePaymentsTable);
}

var statusFilter = document.querySelector('[data-filter-select="payments-table"]');
if (statusFilter) {
  statusFilter.addEventListener("change", updatePaymentsTable);
}

function updateAgenda() {
  var selectedDay = document.querySelector("[data-day-filter].selected");
  var categoryFilter = document.getElementById("event-category-filter");
  var selectedCategory = categoryFilter ? categoryFilter.value : "";
  var events = document.querySelectorAll("#event-list .event-card");
  var visibleEvents = 0;

  for (var eventIndex = 0; eventIndex < events.length; eventIndex += 1) {
    var activity = events[eventIndex];
    var matchesDay = !selectedDay ||
      activity.dataset.eventDay === selectedDay.dataset.dayFilter;
    var matchesCategory = !selectedCategory ||
      activity.dataset.category === selectedCategory ||
      activity.dataset.category === "Todas";

    activity.hidden = !(matchesDay && matchesCategory);
    if (!activity.hidden) {
      visibleEvents += 1;
    }
  }

  var emptyMessage = document.getElementById("events-empty");
  if (emptyMessage) {
    emptyMessage.style.display = visibleEvents ? "none" : "block";
  }

  var agendaLabel = document.getElementById("agenda-label");
  if (agendaLabel) {
    var activityText = visibleEvents === 1 ? "actividad" : "actividades";
    agendaLabel.textContent = visibleEvents + " " + activityText + " para este día";
  }
}

var dayButtons = document.querySelectorAll("[data-day-filter]");
for (var dayIndex = 0; dayIndex < dayButtons.length; dayIndex += 1) {
  dayButtons[dayIndex].addEventListener("click", function () {
    for (var selectedIndex = 0; selectedIndex < dayButtons.length; selectedIndex += 1) {
      dayButtons[selectedIndex].classList.remove("selected");
    }

    this.classList.add("selected");
    updateAgenda();
  });
}

var categoryFilter = document.getElementById("event-category-filter");
if (categoryFilter) {
  categoryFilter.addEventListener("change", updateAgenda);
}

var selectedDay = document.querySelector("[data-day-filter].selected");
if (selectedDay) {
  selectedDay.click();
}

var trainingForms = document.querySelectorAll('[data-form-action="event"]');
for (var formIndex = 0; formIndex < trainingForms.length; formIndex += 1) {
  trainingForms[formIndex].addEventListener("change", function (event) {
    if (event.target.name !== "type") {
      return;
    }

    var form = event.target.form;
    if (!form) {
      return;
    }

    var isTraining = event.target.value === "Entrenamiento";
    var objective = form.elements.objective;
    var description = form.elements.description;
    if (!objective || !description) {
      return;
    }

    objective.required = isTraining;
    description.required = isTraining;

    var objectiveField = objective.closest(".form-field");
    var descriptionField = description.closest(".form-field");
    var objectiveLabel = objectiveField
      ? objectiveField.querySelector("label")
      : null;
    var descriptionLabel = descriptionField
      ? descriptionField.querySelector("label")
      : null;

    if (objectiveLabel) {
      objectiveLabel.textContent = isTraining ? "Objetivo" : "Objetivo (opcional)";
    }
    if (descriptionLabel) {
      descriptionLabel.textContent = isTraining
        ? "Descripción"
        : "Descripción (opcional)";
    }
  });
}

var paymentButtons = document.querySelectorAll("[data-pay]");
for (var paymentIndex = 0; paymentIndex < paymentButtons.length; paymentIndex += 1) {
  paymentButtons[paymentIndex].addEventListener("click", function () {
    var playerInput = document.getElementById("payment-player");
    var dialog = document.getElementById("payment-modal");

    if (playerInput) {
      playerInput.value = this.dataset.pay;
    }
    if (dialog && typeof dialog.showModal === "function") {
      dialog.showModal();
    }
  });
}

var prototypeForms = document.querySelectorAll("[data-form-action]");
for (var prototypeIndex = 0; prototypeIndex < prototypeForms.length; prototypeIndex += 1) {
  prototypeForms[prototypeIndex].addEventListener("submit", function (event) {
    event.preventDefault();
    notify("Este formulario es de demostración; los datos todavía no se guardan.");
  });
}

updatePaymentsTable();
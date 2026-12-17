function escaparHtml(texto) {
  var caracteres = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  };

  return texto.replace(/[&<>"']/g, function (caracter) {
    return caracteres[caracter];
  });
}

var mensajesPendientes = document.querySelector("[data-notyf-messages]");

if (mensajesPendientes) {
  var mensajes = mensajesPendientes.querySelectorAll("[data-notyf-message]");

  if (typeof Notyf === "function") {
    var notyf = new Notyf({
      duration: 5000,
      dismissible: true,
      position: {
        x: "right",
        y: "top",
      },
      types: [
        {
          type: "warning",
          background: "#a65d23",
          icon: {
            className: "bi bi-exclamation-circle-fill",
            tagName: "i",
            color: "#fff",
          },
        },
        {
          type: "info",
          background: "#6b1e2d",
          icon: {
            className: "bi bi-info-circle-fill",
            tagName: "i",
            color: "#fff",
          },
        },
      ],
    });

    for (var indice = 0; indice < mensajes.length; indice += 1) {
      var nivel = mensajes[indice].dataset.notyfType.split(" ")[0];
      var texto = escaparHtml(mensajes[indice].dataset.notyfMessage);

      if (nivel !== "success" && nivel !== "error" && nivel !== "warning") {
        nivel = "info";
      }

      notyf.open({
        type: nivel,
        message: texto,
      });
    }

    mensajesPendientes.remove();
  } else {
    for (var indiceRespaldo = 0; indiceRespaldo < mensajes.length; indiceRespaldo += 1) {
      mensajes[indiceRespaldo].textContent =
        mensajes[indiceRespaldo].dataset.notyfMessage;
    }

    mensajesPendientes.hidden = false;
    mensajesPendientes.classList.add("mensajes-pendientes-fallback");
  }
}

var panelNotificaciones = document.querySelector(".notification-dropdown");

if (panelNotificaciones) {
  document.addEventListener("click", function (evento) {
    if (
      panelNotificaciones.open
      && !panelNotificaciones.contains(evento.target)
    ) {
      panelNotificaciones.open = false;
    }
  });
}
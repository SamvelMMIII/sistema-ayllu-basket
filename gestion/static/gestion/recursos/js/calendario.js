document.addEventListener("DOMContentLoaded", function () {
  const elemento = document.getElementById("calendario-deportivo");
  const datos = document.getElementById("eventos-calendario");
  const detalle = document.getElementById("detalle-actividad");
  const cerrarDetalle = document.getElementById("cerrar-detalle-actividad");

  if (!elemento || !datos || !window.FullCalendar) {
    return;
  }

  const eventos = JSON.parse(datos.textContent);
  const calendario = new FullCalendar.Calendar(elemento, {
    initialView: "dayGridMonth",
    locale: "es",
    firstDay: 1,
    height: "auto",
    dayMaxEvents: true,
    eventDisplay: "block",
    defaultTimedEventDuration: "00:00:01",
    eventTimeFormat: {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    },
    headerToolbar: {
      left: "prev,next today",
      center: "title",
      right: "dayGridMonth,listMonth",
    },
    eventClass: "evento-calendario",
    events: eventos,
    eventDidMount: function (info) {
      info.el.title = "Haz clic para ver detalles de " + info.event.title;
    },
    eventClick: function (info) {
      info.jsEvent.preventDefault();
      const evento = info.event;
      const propiedades = evento.extendedProps;
      const opcionesFecha = {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric",
      };
      const horaInicio = evento.start.toLocaleTimeString("es-CL", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      });
      const horaTermino = evento.end
        ? evento.end.toLocaleTimeString("es-CL", {
            hour: "2-digit",
            minute: "2-digit",
            hour12: false,
          })
        : "";
      const horario = horaTermino
        ? `${horaInicio} a ${horaTermino}`
        : horaInicio;

      document.getElementById("detalle-tipo").textContent = propiedades.tipo;
      document.getElementById("detalle-titulo").textContent = evento.title;
      document.getElementById("detalle-fecha").textContent = evento.start.toLocaleDateString(
        "es-CL",
        opcionesFecha,
      );
      document.getElementById("detalle-horario").textContent = horario;
      document.getElementById("detalle-categoria").textContent = propiedades.categoria || "";
      document.getElementById("detalle-liga").textContent = propiedades.liga || "";
      document.getElementById("detalle-recinto").textContent = propiedades.recinto || "";
      document.getElementById("fila-categoria").hidden = !propiedades.categoria;
      document.getElementById("fila-liga").hidden = !propiedades.liga;

      if (detalle && !detalle.open) {
        detalle.showModal();
      }
    },
  });

  if (cerrarDetalle) {
    cerrarDetalle.addEventListener("click", function () {
      detalle.close();
    });
  }

  if (detalle) {
    detalle.addEventListener("click", function (evento) {
      if (evento.target === detalle) {
        detalle.close();
      }
    });
  }

  calendario.render();
});
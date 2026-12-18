document.querySelectorAll('input[type="password"]').forEach((campo) => {
  const contenedor = document.createElement("span");
  contenedor.className = "password-toggle-wrap";
  campo.parentNode.insertBefore(contenedor, campo);
  contenedor.appendChild(campo);

  const boton = document.createElement("button");
  boton.type = "button";
  boton.className = "password-toggle-button";
  boton.setAttribute("aria-label", "Mostrar contraseña");
  boton.setAttribute("aria-pressed", "false");

  const mostrarAlEscribir = campo.dataset.togglePasswordOnInput === "true";
  if (mostrarAlEscribir) {
    boton.hidden = campo.value.length === 0;
    campo.addEventListener("input", () => {
      boton.hidden = campo.value.length === 0;
    });
  }

  const icono = document.createElement("i");
  icono.className = "bi bi-eye";
  icono.setAttribute("aria-hidden", "true");
  boton.appendChild(icono);
  contenedor.appendChild(boton);

  boton.addEventListener("click", () => {
    const mostrar = campo.type === "password";
    campo.type = mostrar ? "text" : "password";
    boton.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
    boton.setAttribute("aria-pressed", mostrar ? "true" : "false");
    icono.className = mostrar ? "bi bi-eye-slash" : "bi bi-eye";
  });
});
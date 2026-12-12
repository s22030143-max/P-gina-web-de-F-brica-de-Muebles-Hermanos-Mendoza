/* Fábrica de Muebles Hermanos Mendoza · Interacciones */

const cabecera = document.getElementById("cabecera");
const botonMenu = document.querySelector(".menu-btn");
const listaNav = document.getElementById("nav-lista");

// Menú móvil
if (botonMenu && listaNav) {
  botonMenu.addEventListener("click", () => {
    const abierto = listaNav.classList.toggle("abierta");
    botonMenu.setAttribute("aria-expanded", String(abierto));
    botonMenu.setAttribute("aria-label", abierto ? "Cerrar menú" : "Abrir menú");
  });

  listaNav.querySelectorAll("a").forEach((enlace) => {
    enlace.addEventListener("click", () => {
      listaNav.classList.remove("abierta");
      botonMenu.setAttribute("aria-expanded", "false");
      botonMenu.setAttribute("aria-label", "Abrir menú");
    });
  });
}

// Sombra de la cabecera al hacer scroll
if (cabecera) {
  const actualizarCabecera = () => {
    cabecera.classList.toggle("cabecera--scroll", window.scrollY > 8);
  };
  actualizarCabecera();
  window.addEventListener("scroll", actualizarCabecera, { passive: true });
}

// Animación de aparición
const elementos = document.querySelectorAll("[data-reveal]");

if ("IntersectionObserver" in window) {
  const observador = new IntersectionObserver(
    (entradas) => {
      entradas.forEach((entrada) => {
        if (entrada.isIntersecting) {
          entrada.target.classList.add("revelado");
          observador.unobserve(entrada.target);
        }
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
  );

  elementos.forEach((elemento) => observador.observe(elemento));
} else {
  elementos.forEach((elemento) => elemento.classList.add("revelado"));
}

// Avisos: desaparecen solos
document.querySelectorAll(".aviso").forEach((aviso) => {
  window.setTimeout(() => aviso.classList.add("aviso--oculto"), 6500);
  window.setTimeout(() => aviso.remove(), 7000);
});

// Resumen dinámico del pedido
const selectorProducto = document.getElementById("producto_id");
const campoCantidad = document.getElementById("cantidad");

if (selectorProducto && campoCantidad) {
  const resumenImagen = document.getElementById("resumen-imagen");
  const resumenImg = document.getElementById("resumen-img");
  const resumenImagenTexto = document.getElementById("resumen-imagen-texto");
  const resumenNombre = document.getElementById("resumen-nombre");
  const resumenCategoria = document.getElementById("resumen-categoria");
  const resumenUnitario = document.getElementById("resumen-unitario");
  const resumenCantidad = document.getElementById("resumen-cantidad");
  const resumenTotal = document.getElementById("resumen-total");

  const formatear = (valor) =>
    "$ " + Math.round(valor).toLocaleString("es-CO");

  const actualizarResumen = () => {
    const opcion = selectorProducto.options[selectorProducto.selectedIndex];
    const precio = Number(opcion?.dataset.precio || 0);
    const cantidad = Math.min(20, Math.max(1, parseInt(campoCantidad.value, 10) || 1));
    const tieneProducto = Boolean(selectorProducto.value);

    resumenCantidad.textContent = cantidad;

    if (!tieneProducto) {
      resumenNombre.textContent = "Sin seleccionar";
      resumenCategoria.textContent = "—";
      resumenUnitario.textContent = "—";
      resumenTotal.textContent = "—";
      resumenImg.hidden = true;
      resumenImg.removeAttribute("src");
      resumenImagenTexto.hidden = false;
      return;
    }

    const nombre = opcion.dataset.nombre || "";
    const categoria = opcion.dataset.categoria || "";
    const imagen = opcion.dataset.imagen || "";

    resumenNombre.textContent = nombre;
    resumenCategoria.textContent = categoria;
    resumenUnitario.textContent = formatear(precio);
    resumenTotal.textContent = formatear(precio * cantidad);
    resumenCantidad.textContent = cantidad;

    if (imagen) {
      resumenImg.src = imagen;
      resumenImg.alt = nombre;
      resumenImg.hidden = false;
      resumenImagenTexto.hidden = true;
    } else {
      resumenImg.hidden = true;
      resumenImagenTexto.hidden = false;
    }
  };

  selectorProducto.addEventListener("change", actualizarResumen);
  campoCantidad.addEventListener("input", actualizarResumen);
  campoCantidad.addEventListener("change", actualizarResumen);
  actualizarResumen();
}

// Al marcar un pedido como atendido, abre WhatsApp con el aviso preparado
document.querySelectorAll("[data-whatsapp]").forEach((boton) => {
  boton.addEventListener("click", () => {
    const enlace = boton.dataset.whatsapp;
    if (enlace) {
      window.open(enlace, "_blank", "noopener,noreferrer");
    }
  });
});

// Varios colores por modelo (mínimo 3)
const listaColores = document.getElementById("colores-lista");
const botonAgregarColor = document.getElementById("agregar-color");

if (listaColores && botonAgregarColor) {
  const pintarBarra = (fila) => {
    const barra = fila.querySelector(".color-barra");
    const selector = fila.querySelector('input[type="color"]');
    if (barra && selector) {
      barra.style.background = selector.value;
    }
  };

  const actualizarBotonesQuitar = () => {
    const filas = listaColores.querySelectorAll(".color-fila");
    listaColores.querySelectorAll(".color-quitar").forEach((boton) => {
      boton.hidden = filas.length <= 3;
    });
  };

  // La barra cambia de color en cuanto se elige la muestra
  listaColores.addEventListener("input", (evento) => {
    if (evento.target.matches('input[type="color"]')) {
      pintarBarra(evento.target.closest(".color-fila"));
    }
  });

  listaColores.addEventListener("click", (evento) => {
    if (!evento.target.classList.contains("color-quitar")) return;
    const filas = listaColores.querySelectorAll(".color-fila");
    if (filas.length <= 3) {
      window.alert("Debe haber al menos 3 colores diferentes.");
      return;
    }
    evento.target.closest(".color-fila").remove();
    actualizarBotonesQuitar();
  });

  botonAgregarColor.addEventListener("click", () => {
    const filas = listaColores.querySelectorAll(".color-fila");
    if (filas.length === 0) return;
    const nueva = filas[0].cloneNode(true);
    nueva.querySelector('input[type="text"]').value = "";
    nueva.querySelector('input[type="color"]').value = "#b08a4f";
    pintarBarra(nueva);
    listaColores.appendChild(nueva);
    actualizarBotonesQuitar();
    nueva.querySelector('input[type="text"]').focus();
  });

  listaColores.querySelectorAll(".color-fila").forEach(pintarBarra);
  actualizarBotonesQuitar();
}

// Mostrar u ocultar la contraseña con el ojito
document.querySelectorAll("[data-clave-ojo]").forEach((boton) => {
  const grupo = boton.closest(".campo-clave");
  const campo = grupo ? grupo.querySelector("input") : null;
  if (!campo) return;

  boton.addEventListener("click", () => {
    const visible = campo.type === "text";
    campo.type = visible ? "password" : "text";
    boton.classList.toggle("clave-ojo--activo", !visible);
    boton.setAttribute("aria-pressed", String(!visible));
    boton.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
    boton.setAttribute("title", visible ? "Mostrar contraseña" : "Ocultar contraseña");
  });
});

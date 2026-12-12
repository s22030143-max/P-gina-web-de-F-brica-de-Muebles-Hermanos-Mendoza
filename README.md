# Fábrica de Muebles Hermanos Mendoza

Sitio web con **Flask + SQLite** para un taller de muebles artesanales. Incluye
página de inicio, catálogo con filtros y un formulario de pedidos que guarda todo
en una base de datos.

## Arrancar la web

1. Haz doble clic en **`iniciar.bat`**, o abre el proyecto en VS Code y pulsa **F5**.
2. Visita <http://127.0.0.1:5001>.

> El puerto 5000 está reservado por Windows en este equipo, por eso usamos el 5001.
> La web solo responde mientras el servidor esté encendido.

## Qué incluye

- **Inicio:** presentación del taller, valores, muebles destacados y proceso.
- **Catálogo:** 8 muebles de ejemplo con filtros por categoría (Cocina, Comedor,
  Sillas, Recámaras, Living, Oficina y Muebles infantiles).
- **Pedidos:** formulario con producto, cantidad, datos del cliente y detalles.
  Guarda cada pedido en SQLite y muestra una confirmación con número de pedido.
- **Acceso a la página:** una sola pantalla de inicio de sesión con correo y
  contraseña. El rol se decide según la cuenta: administrador o cliente.
  Los clientes pueden registrarse en `/registro`.
- **Cliente:** consulta inicio, catálogo, nuevos modelos y hace pedidos. No puede
  editar nada.
- **Administrador:** control total del catálogo: crear, editar y eliminar
  modelos, modificar nombre, descripción, precio, categoría, color, foto y
  destacado; además revisa los pedidos. Su menú solo muestra **Inicio**,
  **Administrar modelos**, **Pedidos**, **Cambiar contraseña** y **Salir**.
  En el inicio del administrador se ocultan las secciones «Explora por ambiente»,
  «Selección de la fábrica», «Nosotros», «Cómo trabajamos» y «Hablemos de tu
  proyecto»; el cliente las ve todas normalmente.
- **Panel de pedidos:** tres secciones separadas. Los pedidos nuevos se
  confirman con **«Confirmar pedido»** y pasan a **«Por atender»**. Desde ahí,
  seleccionando al cliente, se pulsa **«Marcar atendido»** y pasan a
  **«Atendidos»**. El contador «Pedidos totales» sigue mostrando todos.
- **Estado para el cliente:** en «Resumen del pedido» aparece «Estado de tu
  pedido»: *Por confirmar* → *En proceso* → *Tu pedido está listo*. El estado se
  conserva al volver a `/pedido`.
- **Aviso por WhatsApp:** al marcar un pedido como atendido se abre WhatsApp con
  el mensaje ya escrito para el cliente; también queda un enlace «Avisar por
  WhatsApp» en la sección de atendidos. El envío se termina pulsando **Enviar**
  en WhatsApp. Para enviarlo sin intervención humana hace falta la API de
  WhatsApp Business.
- **Cambiar contraseña:** opción del menú del administrador (`/admin/cambiar-clave`)
  para actualizar su contraseña cuando quiera, verificando la anterior.
- **Ver la contraseña:** todos los campos de contraseña (acceso, registro,
  recuperación y cambio) tienen un ojito para mostrarla u ocultarla.
- **Recuperar contraseña:** enlace «¿Olvidaste tu contraseña?» en `/acceso`.
  Pide el correo, envía un enlace válido durante 30 minutos y permite poner una
  contraseña nueva en `/restablecer/<token>`. El enlace se puede usar una sola
  vez. El mensaje mostrado es siempre el mismo, incluso si el correo no existe.
- **Modo mantenimiento:** en **Administrar modelos** hay un interruptor para
  cerrar la página mientras se actualiza. Los visitantes ven el aviso con el
  triángulo de advertencia y el mensaje «Estamos en proceso de actualización
  y/o mantenimiento. Por favor, vuelve más tarde». El administrador puede
  seguir entrando al panel para desactivarlo.

## Base de datos

La base **SQLite** se crea sola la primera vez en `muebles.db`, junto a `app.py`,
y carga los 8 productos iniciales.

Tablas:

- `usuarios`: nombre, correo, contraseña protegida, rol (cliente o admin) y fecha.
- `productos`: nombre, descripción, precio, categoría, color principal, imagen y
  destacado.
- `producto_colores`: colores disponibles de cada mueble (nombre y muestra).
- `pedidos`: producto, precio unitario, cantidad, cliente, contacto, ciudad,
  mensaje, estado y fecha.

El pedido guarda una copia del nombre y del precio del mueble, para que el
historial no cambie si luego actualizas el catálogo.

### Acceder a la página

Al abrir <http://127.0.0.1:5001> aparece **una sola ventana de inicio de sesión**
con correo y contraseña. El tipo de acceso se decide automáticamente según la
cuenta:

- **Cuenta del administrador** (control total): correo
  `hermanosmendoza@gmail.com`. La contraseña no se guarda en este archivo: se
  configura con la variable `ADMIN_PASSWORD` y se puede cambiar desde
  **Cambiar contraseña** en el panel.
- **Cualquier otra cuenta registrada:** acceso de cliente (solo consultar
  catálogo, nuevos modelos, colores y hacer pedidos).

Si aún no tienes cuenta de cliente, pulsa **«Créala aquí»** en la misma pantalla
(de `/registro`) y registra tu nombre, correo y contraseña.

Puedes cambiar las credenciales iniciales del administrador con las variables de
entorno `ADMIN_EMAIL` y `ADMIN_PASSWORD`. Después, usa **«Cambiar contraseña»**
en el menú del administrador: la nueva contraseña queda guardada en la base y es
la que se usa al entrar. **Cámbialas antes de publicar la web.**

Para salir, pulsa **«Salir»** en el menú. La dirección `/login` sigue
funcionando como acceso directo a la pantalla de acceso.

### Panel del administrador

Dentro de **«Administrar modelos»** puedes:

- **Editar modelo:** cambia nombre, descripción, precio, categoría, colores y
  foto.
- **Colores:** cada mueble permite **mínimo 3 colores diferentes**. Escribe el
  nombre de cada acabado y elige su muestra; cada fila tiene una **barra que se
  pinta sola** con el color elegido. Puedes pulsar **«+ Agregar otro color»**
  para poner más y **×** para quitarlos (nunca baja de 3). El sitio no guarda el
  modelo si hay menos de 3 o si se repite un nombre o un color. En el catálogo,
  el inicio y el panel aparece una **barra segmentada** con los colores de cada
  mueble.
- **Cambiar imagen:** sube una foto desde tu computadora (PNG, JPG, WEBP o SVG,
  hasta 5 MB). La foto queda guardada en `static/img/`.
- **+ Agregar modelo:** crea un mueble nuevo con todos esos datos.
- **Marcar como destacado:** controla qué muebles aparecen en «Nuevos modelos».
- **Eliminar modelo:** quita un mueble del catálogo (los pedidos antiguos se
  conservan).

También está el enlace **«Ver pedidos»** para revisar los pedidos recibidos.

### Cambiar productos y precios desde el código

Edita la lista `PRODUCTOS_INICIALES` en `app.py` y ejecuta:

```powershell
.venv\Scripts\flask.exe --app app cargar-catalogo
```

Eso crea o actualiza los productos **sin borrar los pedidos**. Si prefieres
empezar de cero, cierra el servidor, borra `muebles.db` y vuelve a arrancar.

## Estructura

```
mi-pagina-web/
├── app.py                     # Rutas, modelos, base de datos y catálogo inicial
├── iniciar.bat                # Arranca el servidor con doble clic
├── correo_config.bat          # Contraseña de gmail para recuperar claves
├── muebles.db                 # Base SQLite (se crea automáticamente)
├── requirements.txt
├── templates/
│   ├── base.html              # Cabecera, navegación y pie comunes
│   ├── _campo_clave.html      # Campo de contraseña con ojito para verla
│   ├── index.html             # Página de inicio
│   ├── catalogo.html          # Catálogo con filtros
│   ├── pedido.html            # Formulario y confirmación de pedido
│   ├── acceso.html            # Acceso como cliente o administrador
│   ├── registro.html          # Crear cuenta de cliente
│   ├── recuperar.html         # Enviar enlace de recuperación
│   ├── restablecer.html       # Escribir la contraseña nueva
│   ├── mantenimiento.html     # Aviso cuando la página está cerrada
│   ├── admin_pedidos.html     # Panel de pedidos del taller
│   ├── admin_modelos.html     # Lista de modelos del panel
│   ├── admin_modelo_nuevo.html  # Formulario para crear modelos
│   ├── admin_modelo_editar.html # Formulario para editar un modelo
│   ├── admin_modelo_imagen.html # Formulario para cambiar la foto
│   └── admin_cambiar_clave.html # Cambiar contraseña del administrador
├── static/
│   ├── css/estilos.css        # Diseño responsive
│   ├── js/main.js             # Menú, animaciones y resumen del pedido
│   └── img/                   # Ilustraciones SVG de muebles y taller
└── .vscode/                   # Configuración de VS Code
```

## Personalizar

- **Marca, textos y contacto:** `templates/` (el teléfono, correo y dirección
  del pie están en `templates/base.html` y son de ejemplo).
- **Colores y tipografía:** variables al inicio de `static/css/estilos.css`.
  La paleta actual es vino, blanco y negro.
- **Fotos y colores de tus muebles:** edítalos desde el panel de modelos, o
  reemplaza los archivos de `static/img/` manteniendo el mismo nombre.
- **Precios y moneda:** precios en `PRODUCTOS_INICIALES` y símbolo en `MONEDA`
  (ambos en `app.py`).
- **Seguridad:** cambia `SECRET_KEY`, `ADMIN_EMAIL` y `ADMIN_PASSWORD` mediante
  variables de entorno antes de publicar.
- **Correo de recuperación:** abre `correo_config.bat` y pega la contraseña de
  aplicación de gmail en `CORREO_CLAVE` (se genera en
  `https://myaccount.google.com/apppasswords`, no es la contraseña normal).
  Guarda, reinicia `iniciar.bat` y prueba «¿Olvidaste tu contraseña?».
  Mientras `CORREO_CLAVE` esté vacío, el enlace se muestra en pantalla como
  prueba y no se envía ningún correo. En hosting usa las variables
  `CORREO_SMTP`, `CORREO_SMTP_PUERTO`, `CORREO_USUARIO`, `CORREO_REMITENTE` y
  `CORREO_CLAVE`.

## Publicar en internet (Render)

El proyecto está preparado para publicarse en **Render** con `render.yaml`:

1. Sube la carpeta a un repositorio de GitHub (no incluyas `.venv`,
   `muebles.db` ni `__pycache__`; ya están en `.gitignore`).
2. En Render: **New → Blueprint**, elige ese repositorio y pulsa **Apply**.
   Se crean automáticamente la web y la base PostgreSQL.
3. En la pantalla de Render completa los valores secretos que pide:
   `ADMIN_PASSWORD` y `CORREO_CLAVE` (contraseña de aplicación de Gmail).
   La `SECRET_KEY` se genera sola.
4. Render instala `requirements.txt` y arranca con
   `gunicorn app:app --bind 0.0.0.0:$PORT`.

La dirección será parecida a `https://muebles-hermanos-mendoza.onrender.com`.
El plan gratuito se duerme cuando no hay visitas; la primera carga puede tardar
unos segundos.

- Los **pedidos, usuarios, colores y fotos subidas** se guardan en PostgreSQL o
  en la tabla `imagenes`, así que sobreviven a los reinicios. Las ilustraciones
  originales siguen en `static/img/`.
- En local se sigue usando SQLite (`muebles.db`) y `iniciar.bat` activa
  `FLASK_DEBUG=1`. En Render el debug está apagado.
- Antes de dar la dirección a clientes, cambia la contraseña del
  administrador y configura el correo de recuperación.

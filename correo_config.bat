@echo off
rem ============================================================
rem  CONFIGURACION DEL CORREO PARA RECUPERAR CONTRASEÑAS
rem ------------------------------------------------------------
rem  1. Entra a https://myaccount.google.com/apppasswords
rem  2. Elige "Correo" y "Otro dispositivo", y genera la contraseña.
rem  3. Copia las 16 letras sin espacios y pégalas en CORREO_CLAVE.
rem  4. Cierra esta ventana y reinicia iniciar.bat.
rem
rem  Mientras CORREO_CLAVE este vacia, el enlace se muestra en pantalla
rem  para poder probar sin enviar correo real.
rem ============================================================

set CORREO_SMTP=smtp.gmail.com
set CORREO_SMTP_PUERTO=587
set CORREO_USUARIO=hermanosmendoza@gmail.com
set CORREO_REMITENTE=hermanosmendoza@gmail.com
set CORREO_CLAVE=

# Requiem: primera ejecución

Desde la raíz del proyecto, inicia la nueva instalación con:

```sh
docker compose -f compose.requiem.yaml up -d --build
```

Compose crea los directorios persistentes `runtime/requiem`, `runtime/navidrome`, `runtime/cache` y el árbol de música `runtime/music`. Abre Requiem en la web o en Android. En la primera configuración, Requiem crea primero una identidad administrativa privada en Navidrome y después muestra el formulario para crear el administrador local. Ese administrador puede crear y desactivar cuentas desde **Ajustes → Cuenta → Cuentas de Requiem**.

Requiem autentica las cuentas localmente. Navidrome recibe las identidades por autenticación externa solo desde la red privada de Requiem. Al primer inicio de sesión de cada usuario, Requiem crea `/music/users/<id>` como biblioteca Navidrome y asigna exclusivamente esa biblioteca a esa cuenta. Navidrome mantiene por usuario las estadísticas y el historial de reproducción. Las descargas de YouTube se guardan una vez bajo `/music/.requiem-objects` y se publican en la biblioteca personal mediante un enlace duro; por eso el almacén oculto y las bibliotecas deben estar en el mismo volumen. `/music/shared` se conserva como biblioteca heredada, pero las cuentas Requiem nuevas no reciben acceso a ella.

Si Navidrome ya tenía cuentas antes de Requiem, durante la primera configuración indica el nombre de su administrador actual para que Requiem pueda trasladar el rol de administrador a la identidad interna. No se eliminan sus cuentas ni sus datos; el antiguo administrador pasa a ser una cuenta normal después de recibir su biblioteca personal. Si no se conoce o no se puede autenticar esa cuenta, el alta se detiene para evitar crear bibliotecas sin aislamiento.

En la red privada, `http://navidrome:4533` es el destino del servicio Navidrome. `REQUIEM_NAVIDROME_CLIENT_IP` identifica la dirección de origen fija de Requiem que Navidrome acepta para autenticación externa; su valor predeterminado es `172.30.240.2`. No es la IP del contenedor Navidrome. Si la subred `172.30.240.0/24` ya está ocupada en el host, cambia `REQUIEM_MUSIC_SUBNET` y asigna a `REQUIEM_NAVIDROME_CLIENT_IP` una dirección libre dentro de esa subred.

`docker compose -f compose.requiem.yaml down` conserva las bases de datos y la música. Al parar y volver a iniciar Compose, la instalación existente se detecta desde `runtime/requiem`; el asistente no vuelve a aparecer. Para reiniciar la instalación desde cero, elimina manualmente `runtime/requiem` y `runtime/navidrome`. Conserva `runtime/music` si quieres mantener las bibliotecas y los objetos descargados.

Para usar una carpeta de música existente, define `REQUIEM_MUSIC_PATH` en `.env`. Ajusta `MUSIC_UID` y `MUSIC_GID` para que correspondan con el usuario que ejecutará ambos servicios. La tarea inicial de Compose prepara la carpeta raíz; no cambia los propietarios de los archivos que ya contiene. También puedes cambiar `REQUIEM_DATA_PATH`, `REQUIEM_CACHE_PATH` y `NAVIDROME_DATA_PATH`.

Cuando se publique detrás de HTTPS, configura `MUSIC_PUBLIC_ORIGIN` y `MUSIC_COOKIE_SECURE=true` en `.env`.

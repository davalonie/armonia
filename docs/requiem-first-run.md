# Requiem: primera ejecución

Desde la raíz del proyecto, inicia la nueva instalación con:

```sh
docker compose -f compose.requiem.yaml up -d --build
```

Compose crea los directorios persistentes `runtime/requiem`, `runtime/navidrome`, `runtime/cache` y el directorio compartido `runtime/music`. Abre Requiem en la web o en la app Android para crear la primera cuenta, que será administradora. Después, el administrador puede crear y desactivar cuentas desde **Ajustes → Cuenta → Cuentas de Requiem**.

Requiem autentica las cuentas localmente. Navidrome recibe la identidad por su autenticación externa, únicamente desde la red privada del servicio Requiem, y mantiene un único catálogo sobre `runtime/music`. Las nuevas cuentas reciben acceso a ese catálogo cuando inician sesión por primera vez.

En la red privada, `http://navidrome:4533` es el destino del servicio Navidrome. `REQUIEM_NAVIDROME_CLIENT_IP` identifica la dirección de origen fija de Requiem que Navidrome acepta para autenticación externa; su valor predeterminado es `172.30.240.2`. No es la IP del contenedor Navidrome. Si la subred `172.30.240.0/24` ya está ocupada en el host, cambia `REQUIEM_MUSIC_SUBNET` y asigna a `REQUIEM_NAVIDROME_CLIENT_IP` una dirección libre dentro de esa subred.

`docker compose -f compose.requiem.yaml down` conserva la base de datos y la música. Al parar y volver a iniciar Compose, la instalación existente se detecta desde `runtime/requiem`; el asistente no vuelve a aparecer. Para reiniciar la instalación desde cero, elimina manualmente `runtime/requiem` y `runtime/navidrome`. Conserva `runtime/music` si quieres mantener la biblioteca.

Para usar una carpeta de música existente, define `REQUIEM_MUSIC_PATH` en `.env`. Ajusta `MUSIC_UID` y `MUSIC_GID` para que correspondan con el usuario que ejecutará ambos servicios. La tarea inicial de Compose prepara la carpeta raíz; no cambia los propietarios de los archivos que ya contiene. También puedes cambiar `REQUIEM_DATA_PATH`, `REQUIEM_CACHE_PATH` y `NAVIDROME_DATA_PATH`.

Cuando se publique detrás de HTTPS, configura `MUSIC_PUBLIC_ORIGIN` y `MUSIC_COOKIE_SECURE=true` en `.env`.

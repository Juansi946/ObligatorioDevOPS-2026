# ObligatorioDevOPS-2026

# Ejercicio 1: reporte de usuarios (Bash)

## Descripción

`ej1/ej1_reporte_usuarios.sh` lista los usuarios del sistema leyendo `/etc/passwd` (no usa el comando `id`). Por cada usuario imprime una línea con estos campos, separados por tabulador:

| Campo | Ejemplo |
|---|---|
| Nombre | `ana` |
| UID | `1000` |
| Directorio home | `/home/ana` |
| Shell de login | `/bin/bash` |
| ¿El home existe y es un directorio? | `SI` / `NO` |
| ¿El usuario es dueño de su home? | `SI` / `NO` |

Al final imprime el total: `1 usuario listado` o `N usuarios listados`.

## Requisitos

- Linux con Bash y los comandos básicos (`cut`, `grep`, `stat`). Probado en Ubuntu.
- Permiso de lectura sobre `/etc/passwd` (cualquier usuario lo tiene; no hace falta root).

## Modo de uso

```bash
chmod +x ej1/ej1_reporte_usuarios.sh
./ej1/ej1_reporte_usuarios.sh [-t] [-s] [-f] [Usuario]
```

| Opción | Qué hace |
|---|---|
| _(sin opciones)_ | Lista los usuarios con UID mayor o igual a 1000. |
| `-t` | Incluye también los usuarios con UID menor a 1000 (root y usuarios de sistema). |
| `-s` | Lista solo los usuarios con shell `/bin/bash`. |
| `-f` | Lista solo los usuarios cuyo home existe y es un directorio. |
| `Usuario` | Analiza solo ese usuario. Sin `-t` también se le aplica el filtro de UID. |

- Los modificadores se combinan entre sí: `-t -s -f` es lo mismo que `-tsf`.
- Van siempre **antes** del usuario. `ana -t` da error de cantidad de parámetros.

### Ejemplos

```bash
./ej1/ej1_reporte_usuarios.sh              # usuarios comunes
./ej1/ej1_reporte_usuarios.sh -t           # todos, incluido root
./ej1/ej1_reporte_usuarios.sh -s -f        # comunes, con bash y home válido
./ej1/ej1_reporte_usuarios.sh root         # 0 usuarios listados (UID 0 < 1000)
./ej1/ej1_reporte_usuarios.sh -t root      # solo root
```

Salida de `./ej1/ej1_reporte_usuarios.sh` con los usuarios del ejemplo de la letra:

```
ana	1000	/home/ana	/bin/bash	SI	SI
juan	1001	/home/juan	/bin/maligno	NO	NO
2 usuarios listados
```

## Códigos de salida

Los mensajes de error salen por la salida estándar de errores.

| Código | Significado |
|---|---|
| 0 | Ejecución correcta (también si no hay usuarios para listar) |
| 1 | Modificador inválido |
| 2 | Cantidad de parámetros incorrecta |
| 3 | Nombre de usuario vacío |
| 4 | `/etc/passwd` no existe |
| 5 | `/etc/passwd` no es un archivo regular |
| 6 | Sin permiso de lectura sobre `/etc/passwd` |
| 7 | El usuario no existe |
| 8 | `/etc/passwd` tiene un UID que no es numérico |

## Cómo funciona

1. **Modificadores:** se leen con `getopts`. Un modificador desconocido corta con código 1.
2. **Parámetros:** se cuentan *después* de sacar los modificadores (`shift $((OPTIND - 1))`); solo puede quedar el usuario.
3. **Validar `/etc/passwd`:** que exista, que sea un archivo regular, que se pueda leer y que todos los UID sean números. Se revisa todo antes de imprimir para no dejar una salida a medias.
4. **Validar el usuario:** si se pasó uno, tiene que estar en `/etc/passwd`.
5. **Recorrer los usuarios:** se aplican los filtros (usuario, UID, `-s`, `-f`) y se imprime la línea.
6. **Total:** cantidad de usuarios listados, en singular o plural.

Decisiones:

- **Dueño del home:** se compara el UID del dueño del directorio (`stat -L -c %u`) con el UID del usuario. Se compara por número y no por nombre porque dos usuarios pueden compartir UID. `-L` sigue los enlaces simbólicos, igual que `[ -d ]`.
- **Usuario existente:** se compara el nombre exacto con `=`, para que `ana` no coincida con `anabel`.
- **Líneas con espacios:** se recorre `/etc/passwd` con `IFS` en salto de línea, así un home con espacios no rompe la línea.

## Pruebas realizadas

| Caso | Resultado |
|---|---|
| `root` | `0 usuarios listados` |
| `-t root` | `root 0 /root /bin/bash SI SI` y `1 usuario listado` |
| `juan` (home inexistente, shell `/bin/maligno`) | `NO NO` |
| Home que existe pero es de otro usuario | `SI NO` |
| Home que es un archivo y no un directorio | `NO NO`, y no aparece con `-f` |
| Home con espacios en el nombre | Se lista bien |
| `-s` | No incluye `/usr/bin/bash` ni `/bin/maligno` |
| `-t -s -f` y `-tsf` | Mismo resultado |
| `-x` / `-tx` | Código 1 |
| `-t ana juan` / `ana -t` | Código 2 |
| `""` | Código 3 |
| `noexiste` | Código 7 |
| Ejecutado como usuario común (no root) | Mismo resultado |

## Captura de una ejecución exitosa

![Ejecución exitosa del ejercicio 1](docs/img/ej1_ok.png)

# Ejercicio 2: despliegue en AWS (Python + Boto3)

## Descripción

`ej2/deploy.py` despliega en AWS (AWS Academy Learner Lab) la aplicación de tickets **ServiceDesk** del Banco Centralis: un frontend React servido por Nginx, una API en Go y una base de datos PostgreSQL 16.

Con un solo comando crea toda la infraestructura (S3, security groups, RDS y dos instancias EC2), instala la aplicación y comprueba que funcione. La aplicación se usa tal cual la compartieron los profesores: sus dos archivos compilados están en `artifacts/` y las instancias ejecutan los comandos de instalación de su README.

### Arquitectura

```
        Internet
           |
           | 80/TCP
           v
+---------------------+
|  EC2 frontend       |   Nginx: sirve React y reenvía /api, /health y /docs
+---------------------+
           |
           | 8080/TCP (IP privada)
           v
+---------------------+
|  EC2 backend        |   API en Go (servicio de systemd)
+---------------------+
           |
           | 5432/TCP (con TLS)
           v
+---------------------+
|  RDS PostgreSQL 16  |   sin IP pública
+---------------------+

S3 (privado): archivos de la app que las instancias descargan al arrancar
SSM:          configuración final y chequeos, sin SSH
```

| Security group | Puerto | Origen permitido |
|---|---|---|
| `servicedesk-sg-frontend-<sufijo>` | 80/TCP | Internet |
| `servicedesk-sg-backend-<sufijo>` | 8080/TCP | Solo el security group del frontend |
| `servicedesk-sg-rds-<sufijo>` | 5432/TCP | Solo el security group del backend |

`<sufijo>` son 8 caracteres aleatorios que el script genera en cada ejecución, para que los nombres no choquen con recursos que ya existan.

## Requisitos

| Requisito | Versión / detalle |
|---|---|
| Sistema operativo | Linux, familia Red Hat (Alma Linux, Rocky, RHEL) |
| Python | 3.9 o superior, con `pip` y `venv` |
| Boto3 | Última versión de `pip` |
| AWS CLI | Versión 2 |
| Git | Cualquier versión reciente |
| Cuenta de AWS | AWS Academy Learner Lab iniciado (región `us-east-1`, perfil de instancia `LabInstanceProfile`) |

## Instalación (una sola vez)

### 1. Paquetes del sistema

```bash
sudo dnf install -y python3 python3-pip git unzip
python3 --version          # 3.9 o superior
```

### 2. AWS CLI v2

Si `aws --version` ya muestra `aws-cli/2...`, saltear este paso.

```bash
cd ~
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip
sudo ./aws/install
aws --version
aws configure set region us-east-1
```

### 3. Clonar el repositorio

El repositorio es privado: hay que tener acceso como colaborador.

```bash
cd ~
git clone git@github.com:Juansi946/ObligatorioDevOPS-2026.git
```

Sin clave SSH cargada en GitHub, clonar por HTTPS: `gh auth login` y `git clone https://github.com/Juansi946/ObligatorioDevOPS-2026.git`.

### 4. Entorno virtual y Boto3

```bash
cd ~/ObligatorioDevOPS-2026
python3 -m venv .venv
source .venv/bin/activate
pip install boto3
```

El entorno se activa por terminal: en cada terminal nueva, `source .venv/bin/activate` desde la carpeta del repositorio.

## Configuración previa (antes de cada ejecución)

### 1. Credenciales de AWS

1. En AWS Academy: **Start Lab** y esperar el círculo verde.
2. **AWS Details → AWS CLI → Show**, y copiar el bloque completo (`[default]` y las tres claves).
3. Pegarlo en `~/.aws/credentials`, reemplazando lo que hubiera:

   ```bash
   mkdir -p ~/.aws
   nano ~/.aws/credentials
   aws sts get-caller-identity      # tiene que devolver un JSON con UserId, Account y Arn
   ```

Las credenciales duran unas 4 horas y cambian en cada sesión del laboratorio.

### 2. Contraseña de la base de datos

La contraseña **no está en el código ni en el repositorio**: si no se define, el script la pide al ejecutarse, sin mostrarla en pantalla. También se puede definir antes en la terminal:

```bash
read -s -p "Contraseña para la base de datos: " RDS_ADMIN_PASSWORD && echo
export RDS_ADMIN_PASSWORD
```

Requisitos (el script los controla antes de crear nada):

- al menos 8 caracteres;
- sin `/`, `@`, `"`, `'`, `$`, `` ` ``, `\` ni espacios.

Ejemplo válido: `ServiceDesk2026`.

### 3. Archivos auxiliares

Los dos archivos de la aplicación, del release [`tsx-v1.0.0`](https://github.com/ORT-AII-ProgramacionDevOps/obligatorio/releases/tag/tsx-v1.0.0) compartido por los profesores, ya están en el repositorio. No hay que descargar ni configurar nada más:

| Archivo | Contenido |
|---|---|
| `artifacts/servicedesk` | Backend: binario de la API (unos 23 MB) |
| `artifacts/web.tar.gz` | Frontend: archivos de React |

## Ejecución

Con el entorno virtual activo, **desde la raíz del repositorio** (el script busca `artifacts/` con rutas relativas):

```bash
cd ~/ObligatorioDevOPS-2026
source .venv/bin/activate
python3 ej2/deploy.py
```

- Tarda entre **15 y 20 minutos**; la base de datos es lo más lento. No cerrar la terminal.
- Al empezar imprime el **sufijo** del despliegue: **anotarlo**, sirve para borrar los recursos después.
- Al terminar imprime la URL de la aplicación.

Salida resumida de una ejecución correcta:

```
Despliegue de ServiceDesk - Banco Centralis (región us-east-1)
Sufijo de este despliegue: 3f9a1c0b

=== Paso 1: archivos de la app y contraseña de la base ===
=== Paso 2: bucket S3 y artefactos ===
=== Paso 3: security groups ===
=== Paso 4: base de datos RDS PostgreSQL ===
Esperando a que la base esté disponible (5 a 10 minutos)...
=== Paso 5: instancia EC2 del backend ===
=== Paso 6: instancia EC2 del frontend ===
IP pública del frontend: <IP_PUBLICA>
=== Paso 7: ajuste final y chequeos ===
API (backend) responde: {"status":"ok"}
Nginx -> API responde: {"status":"ok"}

=== Despliegue terminado ===
Aplicación:    http://<IP_PUBLICA>
```

![Salida de deploy.py](docs/img/ej2_deploy.png)

> Cada ejecución crea un despliegue nuevo y completo, con otro sufijo. Para volver a desplegar, primero borrar el anterior ([Limpieza](#limpieza)).

### Qué hace el script

1. Comprueba que estén los archivos de `artifacts/` y valida la contraseña.
2. Crea un bucket S3 privado y sube los archivos de la app (el *user data* tiene un límite de 16 KB).
3. Crea los tres security groups encadenados.
4. Crea la base RDS sin IP pública y espera a que esté disponible para obtener su endpoint.
5. Lanza la EC2 del backend: descarga la API desde S3 y la deja corriendo con la conexión a la base.
6. Lanza la EC2 del frontend: instala Nginx y reenvía `/api/`, `/health` y `/docs` al backend por IP privada.
7. Por SSM, completa la configuración de CORS del backend y corre los chequeos del README de la app.

## Verificación

1. Abrir `http://<IP_PUBLICA>`, escribiendo `http://` a mano (el sitio no tiene HTTPS).
2. Iniciar sesión con el administrador demo de la aplicación: `admin@servicedesk.local` / `admin123`. El formulario ya viene completado: alcanza con **Iniciar sesión**.
3. Crear un ticket con un comentario y un adjunto, cambiarle el estado, crear una categoría y un usuario, y revisar `/reportes` y `/docs`.

Desde la terminal: `curl http://<IP_PUBLICA>/health` devuelve `{"status":"ok"}`.

![Login](docs/img/ej2_login.png)
![Ticket](docs/img/ej2_ticket.png)
![Reportes](docs/img/ej2_reportes.png)

## Seguridad

- **Contraseña:** no está en el código ni en el repositorio; se pide al ejecutar y se valida antes de crear nada.
- **Security groups encadenados:** solo el frontend recibe tráfico de Internet, y solo por el puerto 80. El backend y la base aceptan únicamente a la capa anterior.
- **Sin SSH:** no se abre el puerto 22; la administración y los chequeos van por SSM.
- **Base de datos:** sin IP pública, y la API se conecta con TLS (`sslmode=require`).
- **Bucket S3 privado**, con acceso público bloqueado y cifrado por defecto.
- **API sin root:** corre con un usuario de sistema sin login, un servicio de systemd restringido, `.env` con permisos `0600` y un `JWT_SECRET` aleatorio.
- **Repositorio privado**, con `.env`, `*.pem` y `.venv/` excluidos en `.gitignore`.

Límites conocidos: el sitio no tiene HTTPS (el laboratorio no da dominio ni certificado); la contraseña de la base viaja en el *user data* del backend, como en el diseño del README de la aplicación; y la aplicación trae usuarios demo con la contraseña `admin123`.

## Limpieza

Los recursos no se borran solos y la base consume presupuesto del laboratorio. Con el sufijo del despliegue (si no se anotó: `aws s3 ls | grep servicedesk`), en este orden:

```bash
SUFIJO=3f9a1c0b     # reemplazar por el sufijo del despliegue

IDS=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=servicedesk-backend-$SUFIJO,servicedesk-frontend-$SUFIJO" "Name=instance-state-name,Values=pending,running,stopping,stopped" --query "Reservations[].Instances[].InstanceId" --output text)
aws ec2 terminate-instances --instance-ids $IDS
aws ec2 wait instance-terminated --instance-ids $IDS

aws rds delete-db-instance --db-instance-identifier "servicedesk-db-$SUFIJO" --skip-final-snapshot
aws rds wait db-instance-deleted --db-instance-identifier "servicedesk-db-$SUFIJO"

aws ec2 delete-security-group --group-name "servicedesk-sg-rds-$SUFIJO"
aws ec2 delete-security-group --group-name "servicedesk-sg-backend-$SUFIJO"
aws ec2 delete-security-group --group-name "servicedesk-sg-frontend-$SUFIJO"

aws s3 rb "s3://servicedesk-artefactos-$SUFIJO" --force
```

Los `wait` no muestran nada: cada paso termina cuando vuelve el prompt.

## Problemas frecuentes

| Error | Solución |
|---|---|
| `No module named 'boto3'` | Activar el entorno: `source .venv/bin/activate`. |
| `ERROR: no encuentro artifacts/...` | Ejecutar desde la raíz del repositorio: `python3 ej2/deploy.py`. |
| `Unable to locate credentials`, `ExpiredToken` o `InvalidClientTokenId` | Volver a copiar las credenciales del laboratorio en `~/.aws/credentials`. |
| `ERROR: la contraseña ...` | Elegir una que cumpla los requisitos. |
| La página queda cargando | El navegador cambió la dirección a `https://`: escribir `http://<IP_PUBLICA>`. |

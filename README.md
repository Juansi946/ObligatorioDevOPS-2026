# ObligatorioDevOPS-2026

Obligatorio de Programación para DevOps. El Banco Centralis necesita dos cosas:

- **Ejercicio 1:** un script en Bash que lista los usuarios del sistema a partir de `/etc/passwd`, con opciones para filtrarlos.
- **Ejercicio 2:** un script en Python con Boto3 que despliega en AWS, de forma automática y segura, su aplicación de tickets ServiceDesk.

## Índice

1. [Ejercicio 1: reporte de usuarios (Bash)](#ejercicio-1-reporte-de-usuarios-bash)
2. [Ejercicio 2: despliegue en AWS (Python + Boto3)](#ejercicio-2-despliegue-en-aws-python--boto3)
3. [Uso de inteligencia artificial](#uso-de-inteligencia-artificial)
4. [Código completo de los scripts](#código-completo-de-los-scripts)
   - [ej1/ej1_reporte_usuarios.sh](#ej1ej1_reporte_usuariossh)
   - [ej2/deploy.py](#ej2deploypy)

---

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

- Linux con Bash y los comandos básicos (`cut`, `grep`, `stat`). Probado en Ubuntu; como solo usa comandos estándar, funciona igual en Alma Linux y el resto de la familia Red Hat.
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

El código completo está en [Código completo de los scripts](#ej1ej1_reporte_usuariossh).

---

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

El código completo está en [Código completo de los scripts](#ej2deploypy).

---

# Uso de inteligencia artificial

Usamos **Claude**, en claude.ai, como apoyo durante el desarrollo. El diseño, las pruebas en el Learner Lab y las decisiones finales fueron nuestras, y todo lo que usamos lo revisamos y probamos antes de subirlo.

Contexto de uso:

- **Organización del trabajo:** dividir cada ejercicio en partes, ordenar los pasos y prioridade
- **Código:** generación y corrección de partes del código, optimización y simplificación de lo que íbamos armando.
- **Errores:** entender por qué algunas cosas no funcionaban (por ejemplo, el endpoint de la RDS que no existe hasta que la base está disponible, o el resultado de SSM consultado demasiado pronto) y cómo resolverlos, y ayuda con la limpieza de recursos en AWS.
- **Validación:** controlar el código y la documentación contra la letra del obligatorio y las notas de clase.
- **Documentación:** organización y parte de la redacción del README, y revisión de errores de redacción.

Prompts principales (resumidos):

1. "Ayudame a organizar el ejercicio 2 en partes a partir de la letra y del README de la aplicación.
2. "Revisá este código contra la letra y las notas de clase: qué falta, qué sobra y qué se puede simplificar."
3. "Al probar el despliegue me da este error: ¿por qué pasa y cómo lo arreglo?"
4. "Me quedaron recursos de pruebas anteriores en AWS y no se borran: ¿cómo los limpio en orden?"

Verificamos a mano: el despliegue completo desde un clon limpio del repositorio en el Learner Lab, todas las funciones de la aplicación desde el navegador (login, tickets, comentarios, adjuntos, categorías, usuarios y reportes) y los casos de prueba del script de Bash.

---

# Código completo de los scripts

## ej1/ej1_reporte_usuarios.sh

```bash
#!/bin/bash
#
# ej1_reporte_usuarios.sh [-t] [-s] [-f] [Usuario]
#
# Lista los usuarios de /etc/passwd. Por cada uno muestra, separado por tab:
#   nombre  UID  home  shell  home_existe(SI/NO)  es_dueño(SI/NO)
#
# Modificadores (se pueden combinar, juntos o separados):
#   -t  incluye también los usuarios con UID < 1000
#   -s  solo usuarios con shell /bin/bash
#   -f  solo usuarios cuyo home existe y es un directorio
#
# Códigos de salida:
#   0  OK
#   1  modificador inválido
#   2  cantidad de parámetros incorrecta
#   3  nombre de usuario vacío
#   4  /etc/passwd no existe
#   5  /etc/passwd no es un archivo regular
#   6  sin permiso de lectura sobre /etc/passwd
#   7  el usuario no existe
#   8  hay un UID que no es numérico en /etc/passwd

# ===== Constantes =====
PASSWD=/etc/passwd
UID_MINIMO=1000
SHELL_BUSCADA=/bin/bash
SEP=$'\t'
SINTAXIS="Uso: $0 [-t] [-s] [-f] [Usuario]"

# ===== Funciones =====

# Devuelve 0 si el usuario ($1) está en /etc/passwd.
# Comparo con "=" y no con grep para que "ana" no matchee con "anabel".
usuario_existe() {
    for nombre_passwd in $(cut -d: -f1 "$PASSWD")
    do
        if [ "$nombre_passwd" = "$1" ]
        then
            return 0
        fi
    done
    return 1
}

# ===== Valores por defecto =====
todos=0          # -t
solo_bash=0      # -s
solo_home=0      # -f
usuario=""       # vacío = todos los usuarios

# ===== 1. Modificadores =====
# El ":" al inicio evita los mensajes propios de getopts;
# si llega una letra inválida queda en $OPTARG.
while getopts ":tsf" modificador
do
    case $modificador in
        t) todos=1 ;;
        s) solo_bash=1 ;;
        f) solo_home=1 ;;
        *) echo "Error: modificador inválido '-$OPTARG'. $SINTAXIS" >&2
           exit 1 ;;
    esac
done

# Saco los modificadores ya leídos; si vino usuario queda en $1
shift $((OPTIND - 1))

# ===== 2. Parámetros =====
# Se cuenta después de los modificadores: solo puede quedar el usuario
if [ $# -gt 1 ]
then
    echo "Error: cantidad de parámetros incorrecta. $SINTAXIS" >&2
    exit 2
fi

if [ $# -eq 1 ]
then
    if [ -z "$1" ]
    then
        echo "Error: el nombre de usuario no puede ser vacío. $SINTAXIS" >&2
        exit 3
    fi
    usuario=$1
fi

# ===== 3. Validar /etc/passwd =====
if [ ! -e "$PASSWD" ]
then
    echo "Error: el archivo $PASSWD no existe" >&2
    exit 4
fi

if [ ! -f "$PASSWD" ]
then
    echo "Error: $PASSWD no es un archivo regular" >&2
    exit 5
fi

if [ ! -r "$PASSWD" ]
then
    echo "Error: no hay permiso de lectura sobre $PASSWD" >&2
    exit 6
fi

# Reviso todos los UID antes de imprimir, para no dejar la salida a medias.
# Saco las líneas vacías, tomo el campo 3 y busco alguno que no sea número.
if grep -v "^$" "$PASSWD" | cut -d: -f3 | grep -qv "^[0-9][0-9]*$"
then
    echo "Error: $PASSWD tiene al menos una línea con un UID que no es un número" >&2
    exit 8
fi

# ===== 4. Validar el usuario =====
if [ -n "$usuario" ] && ! usuario_existe "$usuario"
then
    echo "Error: el usuario '$usuario' no existe" >&2
    exit 7
fi

# ===== 5. Recorrer los usuarios =====
# Campos: 1 nombre, 3 UID, 6 home, 7 shell.
# IFS en enter para recorrer línea por línea aunque haya espacios.
cantidad=0
IFS=$'\n'
for linea in $(cut -d: -f1,3,6,7 "$PASSWD")
do
    nombre=$(echo "$linea" | cut -d: -f1)
    uid=$(echo "$linea" | cut -d: -f2)
    home=$(echo "$linea" | cut -d: -f3)
    shell=$(echo "$linea" | cut -d: -f4)

    # Si se pidió un usuario, salteo los demás
    if [ -n "$usuario" ] && [ "$nombre" != "$usuario" ]
    then
        continue
    fi

    # Sin -t, salteo los UID < 1000
    if [ "$todos" -eq 0 ] && [ "$uid" -lt "$UID_MINIMO" ]
    then
        continue
    fi

    # Con -s, salteo los que no usan /bin/bash
    if [ "$solo_bash" -eq 1 ] && [ "$shell" != "$SHELL_BUSCADA" ]
    then
        continue
    fi

    # Home: ¿existe y es directorio? ¿el usuario es el dueño?
    home_ok=NO
    propietario=NO
    if [ -d "$home" ]
    then
        home_ok=SI
        # Comparo por UID y no por nombre (dos usuarios pueden compartir UID).
        # -L sigue los enlaces, igual que [ -d ].
        dueno_uid=$(stat -L -c %u "$home" 2>/dev/null)
        if [ "$dueno_uid" = "$uid" ]
        then
            propietario=SI
        fi
    fi

    # Con -f, salteo los que no tienen home válido
    if [ "$solo_home" -eq 1 ] && [ "$home_ok" = "NO" ]
    then
        continue
    fi

    echo "$nombre$SEP$uid$SEP$home$SEP$shell$SEP$home_ok$SEP$propietario"
    cantidad=$((cantidad + 1))
done

# ===== 6. Total =====
if [ "$cantidad" -eq 1 ]
then
    echo "1 usuario listado"
else
    echo "$cantidad usuarios listados"
fi

exit 0
```

## ej2/deploy.py

```python
#!/usr/bin/env python3
# deploy.py
# Despliega ServiceDesk (la app de tickets del Banco Centralis) en AWS con Boto3.
#
#   Internet --80--> EC2 frontend (Nginx) --8080--> EC2 backend (API Go) --5432--> RDS PostgreSQL
#
# Los dos archivos de la app (descargados del release de la cátedra) están en
# la carpeta artifacts/ del repositorio. El script los sube a un bucket S3,
# desde donde cada instancia los descarga al arrancar.
#
# Uso (desde la raíz del repositorio):
#   python3 ej2/deploy.py
# La contraseña de la base sale de RDS_ADMIN_PASSWORD o, si no está, se pide por teclado.

import getpass
import os
import secrets

import boto3
from botocore.exceptions import ClientError, WaiterError


# Configuración
# Todo lo que se puede ajustar está acá.

REGION = 'us-east-1'

# Sufijo aleatorio para que los nombres no choquen con recursos que ya existan
SUFIJO = secrets.token_hex(4)

# Contraseña de la base
VARIABLE_PASSWORD = 'RDS_ADMIN_PASSWORD'

# Archivos de la app, en la carpeta artifacts/ de la raíz del repositorio.
# Las rutas son relativas a esa raíz, que es desde donde se ejecuta el script.
ARTEFACTOS = [
    'artifacts/servicedesk',     # backend: binario de la API
    'artifacts/web.tar.gz',      # frontend: archivos de React
]

# S3
BUCKET = f'servicedesk-artefactos-{SUFIJO}'

# Security groups
SG_FRONTEND = f'servicedesk-sg-frontend-{SUFIJO}'
SG_BACKEND = f'servicedesk-sg-backend-{SUFIJO}'
SG_RDS = f'servicedesk-sg-rds-{SUFIJO}'

# RDS
DB_IDENTIFIER = f'servicedesk-db-{SUFIJO}'
DB_NAME = 'servicedesk'
DB_USER = 'servicedesk_admin'
DB_INSTANCE_CLASS = 'db.t3.micro'
DB_ENGINE = 'postgres'
DB_ENGINE_VERSION = '16'              # la app pide PostgreSQL 16
DB_STORAGE_GB = 20

# EC2
INSTANCE_TYPE = 't3.micro'
# Le da permiso a la instancia para usar SSM y leer el bucket
INSTANCE_PROFILE = 'LabInstanceProfile'
# Parámetro público de AWS con la última AMI de Amazon Linux 2023
AMI_PARAMETER = '/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64'
NOMBRE_BACKEND = f'servicedesk-backend-{SUFIJO}'
NOMBRE_FRONTEND = f'servicedesk-frontend-{SUFIJO}'


# User data de las instancias
# El bloque del medio de cada uno son los comandos del README de la app
# ("Comandos para Instalación en Amazon Linux"), con sus marcadores <...>.
# Antes se agrega la descarga desde S3, que el README da por hecha, y en el
# backend, después, el archivo que espera el chequeo final.
# Nota: en Python, \\n se escribe así para que en el script quede \n.

USER_DATA_BACKEND = '''#!/bin/bash
# Descarga del binario desde el bucket
aws s3 cp "s3://<BUCKET>/servicedesk" /tmp/servicedesk --region <REGION>

# Comandos del README de la app (Backend)
set -euo pipefail
useradd --system --home /opt/servicedesk --shell /sbin/nologin servicedesk || true
install -d -o servicedesk -g servicedesk -m 0750 /opt/servicedesk/uploads
install -o servicedesk -g servicedesk -m 0755 /tmp/servicedesk /opt/servicedesk/servicedesk
jwt_secret=$(openssl rand -hex 32)
printf '%s\\n' 'DATABASE_URL=host=<ENDPOINT_RDS> user=<RDS_USER> password=<RDS_PASSWORD> dbname=<RDS_DATABASE> port=5432 sslmode=require' "JWT_SECRET=$jwt_secret" 'PORT=8080' 'FRONTEND_ORIGIN=http://<IP_FRONTEND>' > /opt/servicedesk/.env
chown servicedesk:servicedesk /opt/servicedesk/.env
chmod 0600 /opt/servicedesk/.env
cat > /etc/systemd/system/servicedesk.service <<'EOF'
[Unit]
Description=ServiceDesk API
After=network-online.target

[Service]
User=servicedesk
Group=servicedesk
WorkingDirectory=/opt/servicedesk
EnvironmentFile=/opt/servicedesk/.env
ExecStart=/opt/servicedesk/servicedesk
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/servicedesk/uploads

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now servicedesk

# Aviso de que terminó (lo espera el chequeo del backend)
touch /var/lib/servicedesk-backend-ready
'''

USER_DATA_FRONTEND = '''#!/bin/bash
# Descarga del frontend desde el bucket
aws s3 cp "s3://<BUCKET>/web.tar.gz" /tmp/web.tar.gz --region <REGION>

# Comandos del README de la app (Frontend)
set -euo pipefail
dnf install -y nginx
install -d -m 0755 /var/www/servicedesk
tar -xzf /tmp/web.tar.gz -C /var/www/servicedesk
rm -f /etc/nginx/conf.d/*.conf
cat > /etc/nginx/conf.d/servicedesk.conf <<'EOF'
server {
    listen 80 default_server;
    server_name _;
    root /var/www/servicedesk;
    index index.html;
    client_max_body_size 12m;

    location /api/ {
        proxy_pass http://<IP_BACKEND>:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location = /health { proxy_pass http://<IP_BACKEND>:8080; }
    location /docs { proxy_pass http://<IP_BACKEND>:8080; }
    location / { try_files $uri $uri/ /index.html; }
}
EOF
nginx -t
systemctl enable --now nginx
touch /var/lib/servicedesk-frontend-ready
'''


# Clientes de AWS, uno por servicio
s3 = boto3.client('s3', region_name=REGION)
ec2 = boto3.client('ec2', region_name=REGION)
rds = boto3.client('rds', region_name=REGION)
ssm = boto3.client('ssm', region_name=REGION)


def titulo(texto):
    # Encabezado para ver en pantalla en qué paso va
    print(f"\n=== {texto} ===")


# Paso 1: archivos de la app y contraseña de la base
def verificar_archivos_app():
    # Comprueba que estén los dos archivos antes de crear nada
    for ruta in ARTEFACTOS:
        try:
            open(ruta).close()
        except FileNotFoundError:
            print(f"ERROR: no encuentro {ruta}")
            print("Ejecutá el script desde la raíz del repositorio (ver README)")
            exit(1)
    print("Archivos de la app encontrados: " + ", ".join(ARTEFACTOS))


def leer_password():
    # Se busca en la variable de entorno; si no está, se pide sin mostrarla
    password = os.environ.get(VARIABLE_PASSWORD)
    if not password:
        password = getpass.getpass("Contraseña para la base de datos: ")

    # Se valida antes de crear nada, para no dejar recursos a medias.
    # RDS pide 8 caracteres o más y no acepta / @ " ni espacios.
    # ' $ ` \ tampoco, porque rompen el script de bash o el .env donde se escribe.
    if len(password) < 8:
        print("ERROR: la contraseña tiene que tener al menos 8 caracteres")
        exit(1)
    for caracter in password:
        if caracter in '/@"\' $`\\':
            print("ERROR: la contraseña no puede tener / @ \" ' $ ` \\ ni espacios")
            exit(1)
    print("Contraseña válida (no se muestra por seguridad)")
    return password


# Paso 2: bucket S3 con los archivos de la app
def crear_bucket_y_subir_artefactos():
    # El bucket queda privado; las instancias lo leen con LabInstanceProfile
    s3.create_bucket(Bucket=BUCKET)
    print(f"Bucket creado: {BUCKET}")

    for ruta in ARTEFACTOS:
        # En S3 se guarda solo con el nombre del archivo, sin la carpeta
        nombre = ruta.split('/')[-1]
        s3.upload_file(ruta, BUCKET, nombre)
        print(f"Subido: {nombre}")


# Paso 3: security groups
def crear_security_group(nombre, descripcion):
    # Sin VpcId se crea en la VPC por defecto, la misma que usan EC2 y RDS
    response = ec2.create_security_group(
        GroupName=nombre,
        Description=descripcion
    )
    sg_id = response['GroupId']
    print(f"Security group creado: {nombre} ({sg_id})")
    return sg_id


def crear_security_groups():
    # Uno por capa. Solo el frontend recibe tráfico de Internet.
    sg_frontend = crear_security_group(SG_FRONTEND, 'HTTP publico hacia Nginx')
    sg_backend = crear_security_group(SG_BACKEND, 'API 8080 solo desde el frontend')
    sg_rds = crear_security_group(SG_RDS, 'PostgreSQL 5432 solo desde el backend')

    # Frontend: 80 abierto a todos
    ec2.authorize_security_group_ingress(
        GroupId=sg_frontend,
        IpPermissions=[{
            'IpProtocol': 'tcp',
            'FromPort': 80,
            'ToPort': 80,
            'IpRanges': [{'CidrIp': '0.0.0.0/0'}]
        }]
    )
    # Backend: 8080 solo desde el security group del frontend
    ec2.authorize_security_group_ingress(
        GroupId=sg_backend,
        IpPermissions=[{
            'IpProtocol': 'tcp',
            'FromPort': 8080,
            'ToPort': 8080,
            'UserIdGroupPairs': [{'GroupId': sg_frontend}]
        }]
    )
    # Base: 5432 solo desde el security group del backend
    ec2.authorize_security_group_ingress(
        GroupId=sg_rds,
        IpPermissions=[{
            'IpProtocol': 'tcp',
            'FromPort': 5432,
            'ToPort': 5432,
            'UserIdGroupPairs': [{'GroupId': sg_backend}]
        }]
    )

    # El 22 no se abre: a las instancias se entra por SSM
    print("Reglas: 80 <- Internet | 8080 <- frontend | 5432 <- backend")
    return sg_frontend, sg_backend, sg_rds


# Paso 4: base de datos RDS
def crear_base_de_datos(password, sg_rds):
    rds.create_db_instance(
        DBInstanceIdentifier=DB_IDENTIFIER,
        DBInstanceClass=DB_INSTANCE_CLASS,
        Engine=DB_ENGINE,
        EngineVersion=DB_ENGINE_VERSION,
        DBName=DB_NAME,                   # crea la base "servicedesk" adentro
        MasterUsername=DB_USER,
        MasterUserPassword=password,
        AllocatedStorage=DB_STORAGE_GB,
        VpcSecurityGroupIds=[sg_rds],
        PubliclyAccessible=False,         # sin IP pública
        BackupRetentionPeriod=0           # sin backups automáticos
    )
    print(f"Creando la base {DB_IDENTIFIER}...")

    # Espera a que esté disponible antes de seguir
    print("Esperando a que la base esté disponible (5 a 10 minutos)...")
    rds.get_waiter('db_instance_available').wait(DBInstanceIdentifier=DB_IDENTIFIER)

    # El endpoint recién existe cuando la base está disponible
    response = rds.describe_db_instances(DBInstanceIdentifier=DB_IDENTIFIER)
    endpoint = response['DBInstances'][0]['Endpoint']['Address']
    print(f"Base lista. Endpoint: {endpoint}")
    return endpoint


# Pasos 5 y 6: instancias EC2
def armar_user_data(plantilla, reemplazos):
    # Cambia cada marcador <NOMBRE> de la plantilla por su valor
    contenido = plantilla
    for marcador, valor in reemplazos.items():
        contenido = contenido.replace(marcador, valor)

    # AWS no acepta user data de más de 16 KB
    if len(contenido) > 16000:
        print("ERROR: el user data supera el límite de 16 KB")
        exit(1)
    return contenido


def obtener_ami():
    # Última AMI de Amazon Linux 2023, así no queda un ID fijo que después caduque
    parameter = ssm.get_parameter(Name=AMI_PARAMETER)
    return parameter['Parameter']['Value']


def crear_instancia(nombre, image_id, sg_id, user_data):
    response = ec2.run_instances(
        ImageId=image_id,
        MinCount=1,
        MaxCount=1,
        InstanceType=INSTANCE_TYPE,
        SecurityGroupIds=[sg_id],
        IamInstanceProfile={'Name': INSTANCE_PROFILE},
        UserData=user_data,
        TagSpecifications=[
            {
                'ResourceType': 'instance',
                'Tags': [
                    {'Key': 'Name', 'Value': nombre}
                ]
            }
        ]
    )
    # Devuelve la instancia entera: de ahí salen el ID y la IP privada
    instancia = response['Instances'][0]
    print(f"Instancia {nombre} creada con ID: {instancia['InstanceId']}")
    return instancia


# Paso 7: ajuste final y chequeos por SSM
def ejecutar_comandos(instance_id, comandos):
    # Corre comandos de bash en la instancia por SSM (como root, sin SSH)
    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName='AWS-RunShellScript',
        Parameters={'commands': comandos}
    )
    command_id = response['Command']['CommandId']

    # Espera a que el comando termine (waiter de SSM, como en el ejercicio 6).
    # Si falla, el waiter corta con WaiterError; igual se lee el resultado
    # para mostrar el estado y la salida.
    try:
        ssm.get_waiter('command_executed').wait(CommandId=command_id, InstanceId=instance_id)
    except WaiterError:
        pass
    output = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)

    if output['Status'] != 'Success':
        print(f"ERROR ejecutando comandos en {instance_id}: {output['Status']}")
        print(output['StandardOutputContent'])
        exit(1)
    return output['StandardOutputContent']


def configurar_backend(backend_id, ip_frontend):
    # Cuando se creó el backend todavía no había IP del frontend, así que
    # FRONTEND_ORIGIN quedó con el marcador. Acá se completa en el .env (CORS),
    # se reinicia la API y se prueba.
    comandos = [
        'set -e',
        # espera a que termine el user data
        'while [ ! -f /var/lib/servicedesk-backend-ready ]; do sleep 2; done',
        f"sed -i 's|^FRONTEND_ORIGIN=.*|FRONTEND_ORIGIN=http://{ip_frontend}|' /opt/servicedesk/.env",
        'sudo systemctl restart servicedesk',
        # hasta 30 intentos, cada 2 segundos
        'for attempt in $(seq 1 30); do curl --fail --silent http://127.0.0.1:8080/health && exit 0; sleep 2; done; exit 1'
    ]
    salida = ejecutar_comandos(backend_id, comandos)
    # Si responde, también se conectó a la base: la API se cierra si no puede
    print(f"API (backend) responde: {salida.strip()}")


def verificar_frontend(frontend_id):
    # Pide /health a Nginx, que lo pasa al backend: prueba Nginx -> API
    comandos = [
        'set -e',
        'while [ ! -f /var/lib/servicedesk-frontend-ready ]; do sleep 2; done',
        'curl --fail --silent http://127.0.0.1/health'
    ]
    salida = ejecutar_comandos(frontend_id, comandos)
    print(f"Nginx -> API responde: {salida.strip()}")


# Programa principal
def main():
    print(f"Despliegue de ServiceDesk - Banco Centralis (región {REGION})")
    # El sufijo va en el nombre de todos los recursos de esta ejecución (sirve para borrarlos)
    print(f"Sufijo de este despliegue: {SUFIJO}")

    titulo("Paso 1: archivos de la app y contraseña de la base")
    verificar_archivos_app()
    password = leer_password()

    titulo("Paso 2: bucket S3 y artefactos")
    crear_bucket_y_subir_artefactos()

    titulo("Paso 3: security groups")
    sg_frontend, sg_backend, sg_rds = crear_security_groups()

    titulo("Paso 4: base de datos RDS PostgreSQL")
    endpoint = crear_base_de_datos(password, sg_rds)

    titulo("Paso 5: instancia EC2 del backend")
    image_id = obtener_ami()
    print(f"AMI obtenida desde SSM: {image_id}")
    # Va primero porque el frontend necesita su IP privada.
    # <IP_FRONTEND> no se reemplaza todavía: se completa en el paso 7.
    user_data_backend = armar_user_data(USER_DATA_BACKEND, {
        '<BUCKET>': BUCKET,
        '<REGION>': REGION,
        '<ENDPOINT_RDS>': endpoint,
        '<RDS_USER>': DB_USER,
        '<RDS_PASSWORD>': password,
        '<RDS_DATABASE>': DB_NAME
    })
    backend = crear_instancia(NOMBRE_BACKEND, image_id, sg_backend, user_data_backend)
    backend_id = backend['InstanceId']
    ip_backend = backend['PrivateIpAddress']
    print(f"IP privada del backend: {ip_backend}")

    titulo("Paso 6: instancia EC2 del frontend")
    user_data_frontend = armar_user_data(USER_DATA_FRONTEND, {
        '<BUCKET>': BUCKET,
        '<REGION>': REGION,
        '<IP_BACKEND>': ip_backend
    })
    frontend = crear_instancia(NOMBRE_FRONTEND, image_id, sg_frontend, user_data_frontend)
    frontend_id = frontend['InstanceId']

    # Espera a que las dos instancias pasen los chequeos de estado
    print("Esperando a que las instancias estén listas (unos minutos)...")
    ec2.get_waiter('instance_status_ok').wait(InstanceIds=[backend_id, frontend_id])
    # La IP pública se asigna después de crearla, por eso se consulta ahora,
    # buscando la instancia por su tag Name
    instances = ec2.describe_instances(Filters=[{'Name': 'tag:Name', 'Values': [NOMBRE_FRONTEND]}])
    ip_frontend = instances['Reservations'][0]['Instances'][0]['PublicIpAddress']
    print(f"IP pública del frontend: {ip_frontend}")

    titulo("Paso 7: ajuste final y chequeos")
    configurar_backend(backend_id, ip_frontend)
    verificar_frontend(frontend_id)

    titulo("Despliegue terminado")
    print(f"Aplicación:    http://{ip_frontend}")
    print("Abrir con http:// escrito a mano: el sitio no tiene HTTPS.")
    print(f"Recursos creados (todos con el sufijo {SUFIJO}):")
    print(f"  Bucket:          {BUCKET}")
    print(f"  Security groups: {sg_frontend} {sg_backend} {sg_rds}")
    print(f"  Base de datos:   {DB_IDENTIFIER}")
    print(f"  Instancias:      {backend_id} (backend) {frontend_id} (frontend)")


# Si AWS devuelve un error (credenciales vencidas, permisos...), se muestra
# y el script termina con código 1
if __name__ == '__main__':
    try:
        main()
    except ClientError as e:
        print(f"Error de AWS: {e}")
        exit(1)
```

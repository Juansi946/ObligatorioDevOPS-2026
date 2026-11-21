#!/usr/bin/env python3
# deploy.py
# Despliega ServiceDesk (la app de tickets del Banco Centralis) en AWS con Boto3.

import getpass
import os
import secrets

import boto3


REGION = 'us-east-1'

# Sufijo aleatorio para que los nombres no choquen con recursos que ya existan
SUFIJO = secrets.token_hex(4)

VARIABLE_PASSWORD = 'RDS_ADMIN_PASSWORD'

ARTEFACTOS = [
    'artifacts/servicedesk',
    'artifacts/web.tar.gz',
]

BUCKET = f'servicedesk-artefactos-{SUFIJO}'

SG_FRONTEND = f'servicedesk-sg-frontend-{SUFIJO}'
SG_BACKEND = f'servicedesk-sg-backend-{SUFIJO}'
SG_RDS = f'servicedesk-sg-rds-{SUFIJO}'

DB_IDENTIFIER = f'servicedesk-db-{SUFIJO}'
DB_NAME = 'servicedesk'
DB_USER = 'servicedesk_admin'
DB_INSTANCE_CLASS = 'db.t3.micro'
DB_ENGINE = 'postgres'
DB_ENGINE_VERSION = '16'
DB_STORAGE_GB = 20


s3 = boto3.client('s3', region_name=REGION)
ec2 = boto3.client('ec2', region_name=REGION)
rds = boto3.client('rds', region_name=REGION)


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


def crear_bucket_y_subir_artefactos():
    s3.create_bucket(Bucket=BUCKET)
    print(f"Bucket creado: {BUCKET}")

    for ruta in ARTEFACTOS:
        nombre = ruta.split('/')[-1]
        s3.upload_file(ruta, BUCKET, nombre)
        print(f"Subido: {nombre}")


def crear_security_group(nombre, descripcion):
    response = ec2.create_security_group(
        GroupName=nombre,
        Description=descripcion
    )
    sg_id = response['GroupId']
    print(f"Security group creado: {nombre} ({sg_id})")
    return sg_id


def crear_security_groups():
    sg_frontend = crear_security_group(SG_FRONTEND, 'HTTP publico hacia Nginx')
    sg_backend = crear_security_group(SG_BACKEND, 'API 8080 solo desde el frontend')
    sg_rds = crear_security_group(SG_RDS, 'PostgreSQL 5432 solo desde el backend')

    ec2.authorize_security_group_ingress(
        GroupId=sg_frontend,
        IpPermissions=[{
            'IpProtocol': 'tcp',
            'FromPort': 80,
            'ToPort': 80,
            'IpRanges': [{'CidrIp': '0.0.0.0/0'}]
        }]
    )
    ec2.authorize_security_group_ingress(
        GroupId=sg_backend,
        IpPermissions=[{
            'IpProtocol': 'tcp',
            'FromPort': 8080,
            'ToPort': 8080,
            'UserIdGroupPairs': [{'GroupId': sg_frontend}]
        }]
    )
    ec2.authorize_security_group_ingress(
        GroupId=sg_rds,
        IpPermissions=[{
            'IpProtocol': 'tcp',
            'FromPort': 5432,
            'ToPort': 5432,
            'UserIdGroupPairs': [{'GroupId': sg_backend}]
        }]
    )

    print("Reglas: 80 <- Internet | 8080 <- frontend | 5432 <- backend")
    return sg_frontend, sg_backend, sg_rds


def crear_base_de_datos(password, sg_rds):
    rds.create_db_instance(
        DBInstanceIdentifier=DB_IDENTIFIER,
        DBInstanceClass=DB_INSTANCE_CLASS,
        Engine=DB_ENGINE,
        EngineVersion=DB_ENGINE_VERSION,
        DBName=DB_NAME,
        MasterUsername=DB_USER,
        MasterUserPassword=password,
        AllocatedStorage=DB_STORAGE_GB,
        VpcSecurityGroupIds=[sg_rds],
        PubliclyAccessible=False,
        BackupRetentionPeriod=0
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


def main():
    print("Despliegue de ServiceDesk")
    print(f"Sufijo de este despliegue: {SUFIJO}")
    password = leer_password()
    crear_bucket_y_subir_artefactos()
    sg_frontend, sg_backend, sg_rds = crear_security_groups()
    endpoint = crear_base_de_datos(password, sg_rds)


if __name__ == '__main__':
    main()

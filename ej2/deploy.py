#!/usr/bin/env python3
# deploy.py
# Despliega ServiceDesk (la app de tickets del Banco Centralis) en AWS con Boto3.

import secrets

import boto3


REGION = 'us-east-1'

# Sufijo aleatorio para que los nombres no choquen con recursos que ya existan
SUFIJO = secrets.token_hex(4)

ARTEFACTOS = [
    'artifacts/servicedesk',
    'artifacts/web.tar.gz',
]

BUCKET = f'servicedesk-artefactos-{SUFIJO}'

SG_FRONTEND = f'servicedesk-sg-frontend-{SUFIJO}'
SG_BACKEND = f'servicedesk-sg-backend-{SUFIJO}'
SG_RDS = f'servicedesk-sg-rds-{SUFIJO}'


s3 = boto3.client('s3', region_name=REGION)
ec2 = boto3.client('ec2', region_name=REGION)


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


def main():
    print("Despliegue de ServiceDesk")
    print(f"Sufijo de este despliegue: {SUFIJO}")
    crear_bucket_y_subir_artefactos()
    sg_frontend, sg_backend, sg_rds = crear_security_groups()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# deploy.py
# Despliega ServiceDesk (la app de tickets del Banco Centralis) en AWS con Boto3.

import boto3


REGION = 'us-east-1'

ARTEFACTOS = [
    'artifacts/servicedesk',
    'artifacts/web.tar.gz',
]

BUCKET = 'servicedesk-artefactos-obligatorio'


s3 = boto3.client('s3', region_name=REGION)


def crear_bucket_y_subir_artefactos():
    s3.create_bucket(Bucket=BUCKET)
    print(f"Bucket creado: {BUCKET}")

    for ruta in ARTEFACTOS:
        nombre = ruta.split('/')[-1]
        s3.upload_file(ruta, BUCKET, nombre)
        print(f"Subido: {nombre}")


def main():
    print("Despliegue de ServiceDesk")
    crear_bucket_y_subir_artefactos()


if __name__ == '__main__':
    main()

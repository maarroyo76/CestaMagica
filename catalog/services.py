from django.db import transaction
from .models import Producto, Categoria, Marca


class CatalogService:
    """
    Lógica de negocio del catálogo.
    Las views de gestión llaman a estos métodos.
    """

    @staticmethod
    def crear_producto(datos: dict, imagen=None) -> Producto:
        categoria, _ = Categoria.objects.get_or_create(nombre=datos['categoria'])
        marca, _ = Marca.objects.get_or_create(nombre=datos['marca'])
        producto = Producto.objects.create(
            nombre=datos['nombre'],
            descripcion=datos.get('descripcion', ''),
            precio=datos['precio'],
            stock=datos.get('stock', 0),
            categoria=categoria,
            marca=marca,
            destacado=datos.get('destacado', False),
            id_tienda=datos.get('id_tienda', 0),
        )
        if imagen:
            producto.imagen = imagen
            producto.save(update_fields=['imagen'])
        return producto

    @staticmethod
    def carga_masiva(filas: list[dict], imagenes: dict | None = None) -> dict:
        """
        Procesa una lista de filas (del Excel) y crea o actualiza productos.
        Retorna un resumen: {'creados': N, 'actualizados': N, 'errores': [...]}
        """
        creados = actualizados = 0
        errores = []

        with transaction.atomic():
            for fila in filas:
                try:
                    nombre = fila.get('nombre', '').strip()
                    if not nombre:
                        continue

                    categoria, _ = Categoria.objects.get_or_create(nombre=fila['categoria'])
                    marca, _ = Marca.objects.get_or_create(nombre=fila['marca'])

                    db_id = fila.get('id')
                    campos = {
                        'nombre': nombre,
                        'descripcion': fila.get('descripcion', ''),
                        'precio': int(fila['precio']),
                        'stock': int(fila['stock']),
                        'categoria': categoria,
                        'marca': marca,
                        'id_tienda': int(fila.get('id_tienda', 0)),
                    }

                    if db_id:
                        updated = Producto.objects.filter(id=db_id).update(**campos)
                        if updated:
                            actualizados += 1
                        else:
                            errores.append(f"ID {db_id} ('{nombre}') no encontrado, se ignoró.")
                    else:
                        producto = Producto.objects.create(**campos)
                        creados += 1
                        if imagenes:
                            from django.core.files.images import ImageFile
                            for ext in ['.png', '.jpg', '.jpeg', '.webp']:
                                if (nombre + ext) in imagenes:
                                    producto.imagen = ImageFile(imagenes[nombre + ext], name=f'{nombre}{ext}')
                                    producto.save(update_fields=['imagen'])
                                    break

                except Exception as e:
                    errores.append(f"Error en fila '{fila.get('nombre', '?')}': {e}")

        return {'creados': creados, 'actualizados': actualizados, 'errores': errores}

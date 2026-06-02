import io
import textwrap
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from catalog.models import Categoria, Marca, Producto


COLORES_CATEGORIA = {
    'Chocolates':   ('#3D1A08', '#F5E6D3'),
    'Galletas':     ('#7B5C1A', '#FFF8E7'),
    'Caramelos':    ('#B5002A', '#FFE5EC'),
    'Gomitas':      ('#1A7A3A', '#E5F7EC'),
    'Alfajores':    ('#7A4E2D', '#F5EBE0'),
    'Bombones':     ('#6B0F1A', '#F7E5E8'),
    'Snacks':       ('#C4440A', '#FFF0E5'),
    'Bizcochos':    ('#8A6535', '#F7F0E5'),
    'Malvaviscos':  ('#C4547A', '#FFE5F0'),
    'Bebidas':      ('#0A4A7A', '#E5F0FF'),
}

IMG_W, IMG_H = 400, 400


def _make_image(nombre, categoria):
    bg_color, fg_color = COLORES_CATEGORIA.get(categoria, ('#333333', '#FFFFFF'))
    img = Image.new('RGB', (IMG_W, IMG_H), bg_color)
    draw = ImageDraw.Draw(img)

    # franja inferior con el color claro
    draw.rectangle([(0, IMG_H * 2 // 3), (IMG_W, IMG_H)], fill=fg_color)

    # categoría (pequeño, arriba)
    font_cat = ImageFont.load_default(size=18)
    draw.text((20, 20), categoria.upper(), fill=fg_color, font=font_cat)

    # nombre del producto (grande, centrado en zona clara)
    font_nom = ImageFont.load_default(size=22)
    lines = textwrap.wrap(nombre, width=20)
    y = IMG_H * 2 // 3 + 20
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font_nom)
        w = bbox[2] - bbox[0]
        draw.text(((IMG_W - w) // 2, y), line, fill=bg_color, font=font_nom)
        y += 30

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf.read()


def _make_default_image():
    img = Image.new('RGB', (IMG_W, IMG_H), '#CCCCCC')
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=24)
    text = 'Sin imagen'
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((IMG_W - w) // 2, (IMG_H - h) // 2), text, fill='#666666', font=font)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf.read()


CATEGORIAS = [
    'Chocolates',
    'Galletas',
    'Caramelos',
    'Gomitas',
    'Alfajores',
    'Bombones',
    'Snacks',
    'Bizcochos',
    'Malvaviscos',
    'Bebidas',
]

MARCAS = [
    'Nestlé',
    'Costa',
    'Arcor',
    'Ambrosoli',
    'Ferrero',
    'Mars',
    'Mondelez',
    'Barcel',
    'Dos en Uno',
    'Águila',
]

PRODUCTOS = [
    # (nombre, categoria, marca, precio, stock, destacado)

    # Chocolates
    ('Trencito Barra 150g',        'Chocolates', 'Costa',    2640, 50, True),
    ('Sahne Nuss Barra 160g',      'Chocolates', 'Nestlé',   3730, 40, True),
    ('Kit Kat 45g',                'Chocolates', 'Nestlé',    990, 80, False),
    ('Sublime Barra 38g',          'Chocolates', 'Nestlé',    590, 60, False),
    ('Snickers 53g',               'Chocolates', 'Mars',     1050, 70, False),
    ('Twix 50g',                   'Chocolates', 'Mars',      990, 55, False),
    ('Milky Way 52g',              'Chocolates', 'Mars',      990, 45, False),
    ('Águila Barra 100g',          'Chocolates', 'Águila',   1890, 35, True),
    ('Triángulo Maní 90g',         'Chocolates', 'Costa',    1590, 30, False),

    # Galletas
    ('Mini Oreo 40g',              'Galletas',   'Mondelez',  351, 120, True),
    ('Oreo Original 119g',         'Galletas',   'Mondelez',  890, 100, True),
    ('Selz Clásico 35g',           'Galletas',   'Barcel',    260, 200, False),
    ('Cracker Integral 200g',      'Galletas',   'Nestlé',    890, 90, False),
    ('Cerealitas Arroz 160g',      'Galletas',   'Arcor',    1490, 70, False),
    ('Chips Ahoy 128g',            'Galletas',   'Mondelez', 1290, 60, False),
    ('Galleta María 200g',         'Galletas',   'Costa',     690, 110, False),
    ('Ritz Crackers 200g',         'Galletas',   'Mondelez', 1090, 80, False),

    # Caramelos
    ('Sugus Surtidos 75g',         'Caramelos',  'Ambrosoli', 590, 150, False),
    ('Huesitos Frutales 100g',     'Caramelos',  'Arcor',     490, 180, False),
    ('Mentitas 100g',              'Caramelos',  'Ambrosoli', 390, 200, False),
    ('Tofifee 125g',               'Caramelos',  'Arcor',    2190, 40, True),
    ('Sahumerio Mix 200g',         'Caramelos',  'Ambrosoli', 890, 100, False),
    ('Pop Rocks Fresa 9g',         'Caramelos',  'Barcel',    290, 250, False),

    # Gomitas
    ('Gomitas Frugelé 860g',       'Gomitas',    'Arcor',    4280, 25, True),
    ('Skittles Original 61.5g',    'Gomitas',    'Mars',     1050, 90, False),
    ('Trululu Surtido 1kg',        'Gomitas',    'Arcor',    4990, 20, True),
    ('Gominolas Ositos 200g',      'Gomitas',    'Barcel',    890, 60, False),
    ('Gomitas Ácidas 250g',        'Gomitas',    'Dos en Uno',990, 55, False),

    # Alfajores
    ('Alfajor Bon o Bon 40g',      'Alfajores',  'Arcor',     430, 120, True),
    ('Alfajor Capitán del Espacio', 'Alfajores', 'Costa',     490, 100, False),
    ('Alfajor Dos en Uno 70g',     'Alfajores',  'Dos en Uno',590, 80, False),
    ('Alfajor Ambrosoli 50g',      'Alfajores',  'Ambrosoli', 490, 90, False),
    ('Alfajor Beso de Moza 60g',   'Alfajores',  'Costa',     590, 70, False),

    # Bombones
    ('Ferrero Rocher 3 uds',       'Bombones',   'Ferrero',  2190, 45, True),
    ('Raffaello 3 uds',            'Bombones',   'Ferrero',  2190, 40, True),
    ('Roche 3 uds',                'Bombones',   'Ferrero',  2490, 35, False),
    ('Mon Chéri 157g',             'Bombones',   'Ferrero',  4990, 20, True),
    ('Caja Bombones Nestlé 200g',  'Bombones',   'Nestlé',   3990, 25, False),

    # Snacks
    ('Doritos Nacho 185g',         'Snacks',     'Barcel',   1490, 80, True),
    ('Pringles Original 100g',     'Snacks',     'Mondelez', 1990, 60, True),
    ('Lays Clásico 130g',          'Snacks',     'Barcel',   1290, 90, False),
    ('Ramitas Horneadas 80g',      'Snacks',     'Costa',     890, 100, False),
    ('Pop Corn Microondas 100g',   'Snacks',     'Barcel',    690, 75, False),

    # Bizcochos
    ('Bizcocho Savoy 400g',        'Bizcochos',  'Nestlé',   1990, 40, False),
    ('Bizcocho Surtido Costa 500g','Bizcochos',  'Costa',    2490, 35, True),
    ('Sopaipilla Dulce 200g',      'Bizcochos',  'Dos en Uno',890, 60, False),
    ('Cubanito 15g',               'Bizcochos',  'Costa',     190, 300, False),
    ('Galleta de Vainilla 400g',   'Bizcochos',  'Arcor',    1490, 50, False),

    # Malvaviscos
    ('Marshmallow Blanco 400g',    'Malvaviscos','Arcor',    1290, 60, False),
    ('Jet Surtido 250g',           'Malvaviscos','Dos en Uno',990, 55, True),
    ('Malvavisco Rosado 200g',     'Malvaviscos','Barcel',    890, 50, False),
    ('Nube de Colores 500g',       'Malvaviscos','Arcor',    1990, 30, False),

    # Bebidas
    ('Jugo Zuko Surtido 15g',      'Bebidas',    'Arcor',     190, 400, False),
    ('Néctar Watts 1L',            'Bebidas',    'Dos en Uno',990, 80, False),
    ('Tang Naranja 25g',           'Bebidas',    'Mondelez',  290, 200, False),
    ('Milo Sobre 15g',             'Bebidas',    'Nestlé',    390, 150, False),
    ('Nesquik Sobre 15g',          'Bebidas',    'Nestlé',    350, 150, False),
]


class Command(BaseCommand):
    help = 'Carga datos de prueba: categorías, marcas y productos'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Elimina todos los datos existentes antes de cargar',
        )

    def handle(self, *args, **options):
        if options['clear']:
            Producto.objects.all().delete()
            Categoria.objects.all().delete()
            Marca.objects.all().delete()
            self.stdout.write(self.style.WARNING('Datos anteriores eliminados.'))

        # Imagen por defecto
        default_path = Path(settings.MEDIA_ROOT) / 'productos' / 'default.png'
        if not default_path.exists():
            default_path.parent.mkdir(parents=True, exist_ok=True)
            default_path.write_bytes(_make_default_image())
            self.stdout.write('  Imagen default generada.')

        # Categorías
        cats = {}
        for nombre in CATEGORIAS:
            obj, created = Categoria.objects.get_or_create(
                nombre=nombre,
                defaults={'slug': slugify(nombre)},
            )
            cats[nombre] = obj
            if created:
                self.stdout.write(f'  Categoría: {nombre}')

        # Marcas
        marcas = {}
        for nombre in MARCAS:
            obj, created = Marca.objects.get_or_create(
                nombre=nombre,
                defaults={'slug': slugify(nombre)},
            )
            marcas[nombre] = obj
            if created:
                self.stdout.write(f'  Marca: {nombre}')

        # Productos
        creados = 0
        imagenes = 0
        for nombre, cat, marca, precio, stock, destacado in PRODUCTOS:
            producto, created = Producto.objects.get_or_create(
                nombre=nombre,
                defaults={
                    'categoria': cats[cat],
                    'marca': marcas[marca],
                    'precio': precio,
                    'stock': stock,
                    'destacado': destacado,
                    'descripcion': f'{nombre} — {marca}.',
                },
            )
            if created:
                creados += 1

            # Generar imagen si no tiene una propia
            if producto.imagen.name == 'productos/default.png' or not producto.imagen:
                fname = f"{slugify(nombre)}.png"
                data = _make_image(nombre, cat)
                producto.imagen.save(fname, ContentFile(data), save=True)
                imagenes += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nListo: {len(CATEGORIAS)} categorías, {len(MARCAS)} marcas, '
            f'{creados} productos creados, {imagenes} imágenes generadas.'
        ))

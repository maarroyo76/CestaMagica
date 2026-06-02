from django.db import models
from django.urls import reverse


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)


class Marca(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)


class ProductoQuerySet(models.QuerySet):
    def disponibles(self):
        """Solo productos con stock por encima del umbral mínimo."""
        return self.filter(stock__gt=Producto.STOCK_UMBRAL_MINIMO)

    def destacados(self):
        return self.filter(destacado=True).disponibles()

    def por_categoria(self, categoria_slug):
        return self.filter(categoria__slug=categoria_slug)

    def por_marca(self, marca_slug):
        return self.filter(marca__slug=marca_slug)

    def buscar(self, termino):
        return self.filter(
            models.Q(nombre__icontains=termino) |
            models.Q(descripcion__icontains=termino) |
            models.Q(marca__nombre__icontains=termino)
        )


class ProductoManager(models.Manager):
    def get_queryset(self):
        return ProductoQuerySet(self.model, using=self._db).select_related('categoria', 'marca')

    def disponibles(self):
        return self.get_queryset().disponibles()

    def destacados(self):
        return self.get_queryset().destacados()

    def buscar(self, termino):
        return self.get_queryset().buscar(termino)


class Producto(models.Model):
    STOCK_UMBRAL_MINIMO = 3

    # Identificadores
    id_tienda = models.IntegerField(default=0, help_text='ID en el sistema de la tienda física')
    nombre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)

    # Contenido
    descripcion = models.TextField(default='')
    precio = models.PositiveIntegerField(default=0)
    imagen = models.ImageField(upload_to='productos/', default='productos/default.png')

    # Relaciones
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='productos')
    marca = models.ForeignKey(Marca, on_delete=models.PROTECT, related_name='productos')

    # Estado
    stock = models.IntegerField(default=0)
    destacado = models.BooleanField(default=False)

    # Fechas
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Manager personalizado
    objects = ProductoManager()

    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse('catalog:detalle', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.nombre)
            slug = base_slug
            n = 1
            while Producto.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{n}'
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_available(self):
        return self.stock > self.STOCK_UMBRAL_MINIMO

    @property
    def stock_vendible(self):
        """Stock que el cliente puede comprar (reserva 3 unidades como colchón)."""
        return max(0, self.stock - self.STOCK_UMBRAL_MINIMO)

    @property
    def descuento_activo_pct(self) -> int:
        from django.utils import timezone
        hoy = timezone.now().date()
        result = DescuentoGeneral.objects.filter(
            activo=True
        ).filter(
            models.Q(fecha_fin__isnull=True) | models.Q(fecha_fin__gte=hoy)
        ).filter(
            models.Q(fecha_inicio__isnull=True) | models.Q(fecha_inicio__lte=hoy)
        ).filter(
            models.Q(producto=self) |
            models.Q(categoria_id=self.categoria_id) |
            models.Q(marca_id=self.marca_id)
        ).aggregate(max_pct=models.Max('porcentaje'))
        return result['max_pct'] or 0

    @property
    def precio_final(self) -> int:
        pct = self.descuento_activo_pct
        if pct == 0:
            return self.precio
        return round(self.precio * (1 - pct / 100))


class DescuentoGeneral(models.Model):
    TIPO_CHOICES = [
        ('producto',  'Producto específico'),
        ('categoria', 'Categoría'),
        ('marca',     'Marca'),
    ]

    tipo            = models.CharField(max_length=20, choices=TIPO_CHOICES)
    porcentaje      = models.PositiveSmallIntegerField(help_text='Porcentaje de descuento (1–100)')
    producto        = models.ForeignKey(Producto,  on_delete=models.CASCADE, null=True, blank=True, related_name='descuentos')
    categoria       = models.ForeignKey(Categoria, on_delete=models.CASCADE, null=True, blank=True, related_name='descuentos')
    marca           = models.ForeignKey(Marca,     on_delete=models.CASCADE, null=True, blank=True, related_name='descuentos')
    activo          = models.BooleanField(default=True)
    fecha_inicio    = models.DateField(null=True, blank=True)
    fecha_fin       = models.DateField(null=True, blank=True)
    descripcion     = models.CharField(max_length=200, blank=True, help_text='Etiqueta interna (ej: "Oferta de verano")')
    creado_en       = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Descuento general'
        verbose_name_plural = 'Descuentos generales'
        ordering = ['-creado_en']

    def __str__(self):
        objetivo = self.producto or self.categoria or self.marca or '—'
        return f'{self.porcentaje}% en {objetivo}'

    def clean(self):
        from django.core.exceptions import ValidationError
        campos = [self.producto, self.categoria, self.marca]
        llenos = [c for c in campos if c is not None]
        if len(llenos) != 1:
            raise ValidationError('Debes especificar exactamente uno: producto, categoría o marca.')
        tipo_esperado = {'producto': self.producto, 'categoria': self.categoria, 'marca': self.marca}
        if not tipo_esperado.get(self.tipo):
            raise ValidationError(f'El tipo "{self.tipo}" no coincide con el campo completado.')

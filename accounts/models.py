from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class DireccionDespacho(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='direcciones')
    alias = models.CharField(max_length=50, blank=True, help_text='Ej: Casa, Trabajo')
    calle = models.CharField(max_length=200)
    numero = models.CharField(max_length=20)
    depto = models.CharField(max_length=50, blank=True)
    comuna = models.CharField(max_length=100)
    ciudad = models.CharField(max_length=100, default='Santiago')
    region = models.CharField(max_length=100, default='Región Metropolitana')
    referencia = models.TextField(blank=True)
    es_principal = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Dirección de despacho'
        verbose_name_plural = 'Direcciones de despacho'
        ordering = ['-es_principal', 'id']

    def __str__(self):
        return f'{self.alias or self.calle} — {self.user.username}'

    @property
    def texto_completo(self):
        partes = [f'{self.calle} {self.numero}']
        if self.depto:
            partes.append(f'Depto {self.depto}')
        partes.append(self.comuna)
        return ', '.join(partes)

    def save(self, *args, **kwargs):
        if self.es_principal:
            DireccionDespacho.objects.filter(user=self.user, es_principal=True).exclude(pk=self.pk).update(es_principal=False)
        super().save(*args, **kwargs)


class UserProfile(models.Model):
    """
    Extiende al User nativo de Django con datos extra.
    El rol se almacena aquí como referencia rápida,
    pero los permisos reales se manejan con Django Groups.
    """
    ROLE_CHOICES = [
        ('admin', 'Administrador'),
        ('staff', 'Personal'),
        ('cliente', 'Cliente'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    telefono = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='cliente')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Perfil de usuario'
        verbose_name_plural = 'Perfiles de usuarios'

    def __str__(self):
        return f'{self.user.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_staff_member(self):
        return self.role in ('admin', 'staff')

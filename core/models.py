# core/models.py
from django.db import models
from django.contrib.auth.models import User

class Product(models.Model):
    """
    Representa um produto único no sistema, identificado pela URL.
    """
    product_url = models.URLField(max_length=500, unique=True, db_index=True)
    product_name = models.CharField(max_length=300, blank=True, null=True)
    last_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.product_name or self.product_url

class PriceAlert(models.Model):
    """
    O alerta de um usuário para um produto específico.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE) # <-- MUDANÇA
    min_price = models.DecimalField(max_digits=10, decimal_places=2)
    max_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Garante que um usuário só pode ter um alerta por produto
        unique_together = ('user', 'product')

    def __str__(self):
        return f"Alerta de {self.user.username} para '{self.product.product_name}'"

class PriceCheck(models.Model):
    """
    Um registro no histórico de preços para um produto.
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='history') # <-- MUDANÇA
    checked_at = models.DateTimeField(auto_now_add=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['-checked_at']

    def __str__(self):
        return f"Check de {self.product.product_name} em {self.checked_at} - R${self.price}"
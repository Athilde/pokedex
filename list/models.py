from django.db import models
from django.core.validators import MinValueValidator

# Create your models here.

class Pokemon(models.Model):
    name = models.CharField(max_length=100)
    type = [models.CharField(max_length=50)]
    level = models.IntegerField(validators=[MinValueValidator(0)])
    image = models.ImageField(upload_to='pokemon_images/')

    def __str__(self):
        return self
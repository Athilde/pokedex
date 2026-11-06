from django.db import models

# Create your models here.

class Pokemon(models.Model):
    name = models.CharField(max_length=100)
    type = [models.CharField(max_length=50)]
    level = models.IntegerField(min=0)
    image = models.ImageField(upload_to='pokemon_images/')

    def __str__(self):
        return self
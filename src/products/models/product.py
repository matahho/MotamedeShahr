from django.core.exceptions import ValidationError
from django.db import models
import uuid

from model_utils.models import TimeStampedModel


class Product(TimeStampedModel):
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )
    title = models.CharField(max_length=500)

    category = models.ForeignKey('products.Category', on_delete=models.PROTECT)

    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    attributes = models.JSONField(default=dict)

    def clean(self):
        for attr, rules in self.category.required_attributes.items():
            if attr not in self.attributes:
                raise ValidationError(f"{attr} is required for {self.category.name}")

    def __str__(self):
        return self.title
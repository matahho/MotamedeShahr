from django.db import models
import uuid


class Category(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    required_attributes = models.JSONField(
        default=dict,
        blank=True,
        null=True,
        help_text="Filterable attributes, {\"key\": \"human-readable description\"} "
                  "— e.g. {\"connectivity\": \"How the device connects (wireless/wired)\""
    )

    icon = models.ImageField(
        upload_to="categories/icons/",
        null=True,
        blank=True,
        help_text="Category icon"
    )


    def __str__(self):
        return self.name
from django.contrib.auth.models import AbstractUser
from model_utils.models import TimeStampedModel
import uuid
from django.db import models


class User(AbstractUser, TimeStampedModel):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False)

import pytest

from products.models import Product, Category
from products.models.product import ProductAttractiveness


@pytest.fixture
def category() -> Category:
    return Category.objects.create(
        uuid='145d82eb-d412-47c9-bd48-246ac20e3d0f',
        name='laptops',
        slug='laptop',
        required_attributes={'producer': 'Who is the manufacturer'},
    )


@pytest.fixture
def product(category) -> Product:
    return Product.objects.create(
        uuid='035a6fb8-5459-45a2-b348-4d3ed801e83d',
        title='Macbook Pro M4Pro',
        category=category,
        price=1000,
        tags=['M4Pro', 'MacOS'],
        attributes={'producer': 'Apple'},
        is_available=True,
        attractiveness=ProductAttractiveness.GREEN,
        technical_rate=5,
    )

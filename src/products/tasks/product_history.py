import datetime

from core.celery_config import app
from django.conf import settings


@app.task(
    name='snapshot_products_prices_history',
    routing_key=settings.PRODUCTS_ROUTING_KEY,
    soft_time_limit=5 * 60,
)
def snapshot_product_prices():
    from products.models import Product
    from products.models.price_history import PriceHistory

    products = Product.objects.filter(is_available=True).prefetch_related('price_history')
    records = []
    for product in products:
        records.append(PriceHistory(product=product, price=product.price, recorded_at=datetime.datetime.now()))

    if records:
        PriceHistory.objects.bulk_create(records)

import pytest

from products.models import PriceHistory
from products.tasks.product_history import snapshot_product_prices


class TestProductPriceHistory:
    @pytest.mark.django_db()
    def test_productWithPriceExists_snapshotProductPriceHistoryRan_productPriceHistorySavedCorrectly(
        self, product, category
    ):
        assert PriceHistory.objects.count() == 0
        snapshot_product_prices.run()
        assert PriceHistory.objects.count() == 1
        snapshot = PriceHistory.objects.first()
        assert snapshot.product == product
        assert snapshot.price == product.price

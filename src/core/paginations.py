from django.core.paginator import Paginator

DEFAULT_PAGE_SIZE = 9


class StandardPaginator(Paginator):
    def __init__(self, object_list, per_page=DEFAULT_PAGE_SIZE, **kwargs):
        super().__init__(object_list, per_page, **kwargs)

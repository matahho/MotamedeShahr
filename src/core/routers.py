from rest_framework.routers import SimpleRouter


class NoPutRouter(SimpleRouter):
    """
    Router class that disables the PUT method.
    """

    def get_method_map(self, view_set, method_map):
        bound_methods = super().get_method_map(view_set, method_map)

        if "put" in bound_methods.keys():
            del bound_methods["put"]

        return bound_methods

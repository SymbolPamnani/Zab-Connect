from rest_framework.decorators import api_view
from rest_framework.response import Response

@api_view(["GET"])
def me(request):
    u = request.user
    return Response({"name": u.get_full_name() or u.username, "role": "admin" if u.is_superuser else u.role})

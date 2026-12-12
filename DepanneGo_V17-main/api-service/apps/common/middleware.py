"""HTTP middleware adding X-Instance header for load-balancer observability."""
import os
import socket


class InstanceHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.instance_id = (
            os.getenv("INSTANCE_ID", "").strip() or socket.gethostname()
        )

    def __call__(self, request):
        response = self.get_response(request)
        response["X-Instance"] = self.instance_id
        return response

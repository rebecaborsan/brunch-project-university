class IPClientMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.ip_client = request.META.get("REMOTE_ADDR", "")
        return self.get_response(request)

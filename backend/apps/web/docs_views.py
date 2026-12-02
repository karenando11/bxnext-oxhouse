"""The OpenAPI description (``/api/openapi.json``) and the Swagger page (``/api/docs``)."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.web.auth_views import api_login_required
from apps.web.openapi import SPEC

SWAGGER_UI_VERSION = "5.17.14"

PAGE = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OxHouse Research API</title>
  <link rel="stylesheet"
        href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@{SWAGGER_UI_VERSION}/swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@{SWAGGER_UI_VERSION}/swagger-ui-bundle.js"></script>
  <script>
    // Unsafe requests need the CSRF token that Django keeps in the csrftoken cookie.
    function csrfToken() {{
      var match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
      return match ? decodeURIComponent(match[1]) : null;
    }}
    window.ui = SwaggerUIBundle({{
      url: "/api/openapi.json",
      dom_id: "#swagger-ui",
      deepLinking: true,
      persistAuthorization: false,
      requestInterceptor: function (request) {{
        request.credentials = "same-origin";
        var token = csrfToken();
        if (token && !/^(GET|HEAD|OPTIONS)$/i.test(request.method)) {{
          request.headers["X-CSRFToken"] = token;
        }}
        return request;
      }}
    }});
  </script>
</body>
</html>
"""


@require_GET
@never_cache
def docs(request: HttpRequest) -> HttpResponse:
    """The Swagger page. Anyone not signed in is sent to the Django admin sign-in first (a staff
    account, for example the one ``createsuperuser`` makes); the session then works for the API."""
    if not request.user.is_authenticated:
        return HttpResponseRedirect(f"/admin/login/?next={request.path}")
    return HttpResponse(PAGE, content_type="text/html; charset=utf-8")


@require_GET
@api_login_required
@never_cache
def openapi_json(request: HttpRequest) -> JsonResponse:
    return JsonResponse(SPEC, json_dumps_params={"indent": 2})

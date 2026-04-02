"""
Custom DRF exception handler that wraps every error response in a
consistent JSON envelope:

    {
        "error": {
            "code": "<STATUS_CODE_PHRASE>",
            "detail": <original detail or field errors>
        }
    }

This gives API consumers a predictable shape to parse regardless of
whether the error came from validation, permission denial, or a
server-side issue.
"""

from rest_framework.views import exception_handler as drf_exception_handler


def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)

    if response is None:
        return response

    # Map status code to a human-readable code label
    code_map = {
        400: 'BAD_REQUEST',
        401: 'UNAUTHORIZED',
        403: 'FORBIDDEN',
        404: 'NOT_FOUND',
        405: 'METHOD_NOT_ALLOWED',
        429: 'THROTTLED',
    }
    code_label = code_map.get(response.status_code, 'ERROR')

    response.data = {
        'error': {
            'code': code_label,
            'detail': response.data,
        }
    }

    return response

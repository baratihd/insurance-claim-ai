"""Domain and application-safe errors."""


class ClaimsAIError(Exception):
    """Base error with a stable external code."""

    code = "CLAIMS_AI_ERROR"


class InvalidStateTransition(ClaimsAIError):
    code = "INVALID_STATE_TRANSITION"


class ResourceNotFound(ClaimsAIError):
    code = "RESOURCE_NOT_FOUND"


class IdempotencyConflict(ClaimsAIError):
    code = "IDEMPOTENCY_KEY_REUSED"


class PermissionDenied(ClaimsAIError):
    code = "PERMISSION_DENIED"


class UploadValidationError(ClaimsAIError):
    code = "UPLOAD_VALIDATION_FAILED"


class UnsupportedDocument(UploadValidationError):
    code = "UNSUPPORTED_DOCUMENT"

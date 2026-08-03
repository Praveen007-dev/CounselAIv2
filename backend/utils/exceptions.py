class CounselAIError(Exception):
    """Base exception for CounselAI backend errors."""


class ConfigurationError(CounselAIError):
    """Raised when required configuration is missing or invalid."""


class DocumentProcessingError(CounselAIError):
    """Raised when a document cannot be processed."""


class RetrievalError(CounselAIError):
    """Raised when retrieval fails or no context is available."""


class ExternalServiceError(CounselAIError):
    """Raised when an external service such as NVIDIA NIM is unavailable."""

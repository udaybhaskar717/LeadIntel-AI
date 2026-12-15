class ConversationNotFoundError(RuntimeError):
    """Raised when a conversation does not exist."""


class ChatProcessingError(RuntimeError):
    """Raised when a customer message cannot be processed."""

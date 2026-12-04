"""Exception hierarchy. The API layer converts these into structured UI errors."""


class MathOSError(Exception):
    """Base class for expected, user-presentable errors."""

    code = "error"

    def __init__(self, message: str, *, message_ka: str | None = None) -> None:
        super().__init__(message)
        self.message_ka = message_ka or "დაფიქსირდა შეცდომა."


class ContentError(MathOSError):
    code = "content_error"


class NotFoundError(MathOSError):
    code = "not_found"


class AnswerParseError(MathOSError):
    code = "answer_parse_error"


class BadRequestError(MathOSError):
    code = "bad_request"

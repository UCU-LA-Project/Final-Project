from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

TERM_ERROR = "Expected a single word in term."
SELECTION_ERROR = "Invalid selection in sentence."


class BadRequest(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _error_response(message: str) -> JSONResponse:
    return JSONResponse(status_code=400, content={"error": message})


async def bad_request_handler(request: Request, exc: BadRequest) -> JSONResponse:
    return _error_response(exc.message)


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    if any("term" in error["loc"] for error in exc.errors()):
        return _error_response(TERM_ERROR)
    return _error_response(SELECTION_ERROR)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(BadRequest, bad_request_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

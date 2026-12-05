from fastapi import APIRouter

from app.errors import SELECTION_ERROR, TERM_ERROR, BadRequest
from app.model import find_alternatives
from app.schemas import AlternativesRequest, ErrorResponse, WordEntry
from app.utils import is_single_word, utf16_index, utf16_slice

router = APIRouter(prefix="/api/v1")

@router.post(
    "/alternatives",
    response_model=WordEntry | None,
    responses={400: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def alternatives(body: AlternativesRequest) -> WordEntry | None:
    """Suggest alternatives for the word selected in a sentence, or null if there are none."""
    if not is_single_word(body.term):
        raise BadRequest(TERM_ERROR)
    if utf16_slice(body.sentence, body.start, body.end) != body.term:
        raise BadRequest(SELECTION_ERROR)
    start = utf16_index(body.sentence, body.start)
    end = start + len(body.term)
    return find_alternatives(body.term, body.sentence[:start], body.sentence[end:])

from pydantic import BaseModel, Field, StrictInt, StrictStr


class AlternativesRequest(BaseModel):
    term: StrictStr
    sentence: StrictStr
    start: StrictInt
    end: StrictInt


class Alternative(BaseModel):
    name: str
    gloss: str
    score: int = Field(ge=0, le=100)


class WordEntry(BaseModel):
    part: str
    alternatives: list[Alternative]


class ErrorResponse(BaseModel):
    error: str

from pydantic import BaseModel, Field


class ChatIn(BaseModel):
    message: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)  # how many chunks to feed the model as context

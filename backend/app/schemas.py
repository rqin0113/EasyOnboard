from pydantic import BaseModel, Field, StrictBool


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    tool_id: str | None = None


class Citation(BaseModel):
    document_id: str
    title: str
    section: str
    path: str
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    abstained: bool
    uncertain: bool = False
    demo_mode: bool = True


class TroubleshootingStart(BaseModel):
    message: str = Field(min_length=2, max_length=1000)


class TroubleshootingMessage(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class AccessRequestDraft(BaseModel):
    tool_id: str
    environment: str = Field(min_length=1, max_length=100)
    problem_summary: str = Field(min_length=3, max_length=1000)
    error_message: str = Field(default="", max_length=1000)
    steps_attempted: list[str] = Field(default_factory=list, max_length=20)
    requested_access: str = Field(min_length=2, max_length=300)


class OnboardingUpdate(BaseModel):
    completed: StrictBool

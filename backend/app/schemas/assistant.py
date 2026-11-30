"""Request/response models for Reqvia's evidence-grounded assistant."""
from pydantic import BaseModel, Field

class AssistantQueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)

class AssistantEvidence(BaseModel):
    product_name: str
    request_count: int
    trend: str
    unmet_demand_score: int

class AssistantQueryResponse(BaseModel):
    answer: str
    evidence: list[AssistantEvidence]
    source: str

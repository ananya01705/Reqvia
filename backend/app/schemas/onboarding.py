"""Schemas for authenticated store onboarding."""

from pydantic import BaseModel, Field


class CreateStoreRequest(BaseModel):
    store_name: str = Field(..., min_length=2, max_length=120)


class CreateStoreResponse(BaseModel):
    store_id: str
    store_name: str
    role: str = "owner"

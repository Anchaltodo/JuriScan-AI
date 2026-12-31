"""Pydantic schemas for VeriClause API request validation."""
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    organization: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class TextAnalyzeRequest(BaseModel):
    title: str = Field(default="Untitled Contract", min_length=1, max_length=200)
    text: str = Field(..., min_length=20, max_length=250_000)
    save_to_vault: bool = True


class DocumentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    status: Optional[Literal["draft", "reviewed", "flagged", "approved", "archived"]] = None
    notes: Optional[str] = Field(default=None, max_length=10_000)


class CompareRequest(BaseModel):
    document_a_id: str = Field(..., min_length=1)
    document_b_id: str = Field(..., min_length=1)


class AiExplainClauseRequest(BaseModel):
    clause_text: str = Field(..., min_length=10, max_length=8_000)
    clause_label: str = Field(default="", max_length=120)


class AiQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1_000)


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: str
    organization: str
    role: str
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class LegacyExtractResponse(BaseModel):
    status: str
    document_type: str
    risk_score: int
    risk_level: str
    entities: Dict[str, Any]
    clauses: List[Dict[str, Any]]
    risk_flags: List[Dict[str, Any]]
    summary: str

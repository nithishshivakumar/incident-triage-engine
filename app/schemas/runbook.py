from pydantic import BaseModel, Field


class RunbookIngestRequest(BaseModel):
    title: str = Field(..., examples=["Redis High Memory Usage"])
    service_name: str = Field(..., examples=["checkout-service"])
    markdown_content: str = Field(..., description="Raw Markdown text of the runbook")


class RunbookIngestResponse(BaseModel):
    title: str
    chunks_created: int
    status: str = "ingested"
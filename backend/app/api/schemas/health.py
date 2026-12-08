""" Response schema for the health endpoint (API.md Section 4.1). """

from typing import Literal
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: Literal["ok"]

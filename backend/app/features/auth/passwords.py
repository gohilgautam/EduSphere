"""What a new password must look like."""
from pydantic import Field

Password = Field(min_length=10, max_length=200)

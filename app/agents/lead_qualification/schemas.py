from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

class LeadExtraction(BaseModel):
    model_config = ConfigDict(extra = "forbid")

    requirement: str | None = Field(
        default= None,
        description= ("Property requirement explicity stated"
                      "by the customer"),    
    )

    budget: Decimal | None = Field(
        default= None,
        ge=0,
        description= (
            "customer budget expressed as an absolute"
            "numeric amount. Convert lakhs into crores"
            "into their numeric equivalents"
        )
        )

    currency: str | None = Field(
        default=None,
        pattern=r"^[A-Z]{3}$",
        description=(
            "Three-letter currency code, such as INR or USD. "
            "Do not assume an unspecified currency."
        ),
    )

    location: str | None = Field(
        default= None,
        description= (
            "Preferred property location."
        )
    )

    timeline_days: int | None = Field(
        default=None,
        ge = 0,
        description=(
            "Expected purchase timeline in days"
            "Use 7 days per week and approximateky"
            " 30 days per month"
        )
    )
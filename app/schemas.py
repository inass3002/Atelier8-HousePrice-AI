from pydantic import BaseModel, ConfigDict, Field, field_validator


class HouseFeatures(BaseModel):
    model_config = ConfigDict(extra="forbid")

    area_m2: float | None = Field(default=None, gt=0)
    bedrooms: int | None = Field(default=None, ge=0, le=20)
    bathrooms: int | None = Field(default=None, ge=0, le=20)
    age_years: float | None = Field(default=None, ge=0, le=200)
    distance_center_km: float | None = Field(default=None, ge=0)
    neighborhood: str | None = None

    @field_validator("neighborhood", mode="before")
    @classmethod
    def normalize_neighborhood(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value
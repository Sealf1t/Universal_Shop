from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=120)

    @field_validator("name", "slug")
    @classmethod
    def strip_text(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value):
        return value.lower()


class CategoryUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    slug: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
    )

    @field_validator("name", "slug")
    @classmethod
    def strip_text(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value):
        return value.lower()


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProgramCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    number_of_weeks: int = Field(default=8, ge=1, le=104)
    start_at: datetime | None = None
    end_at: datetime | None = None


class ProgramUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    number_of_weeks: int | None = Field(default=None, ge=1, le=104)
    start_at: datetime | None = None
    end_at: datetime | None = None


class ProgramPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    number_of_weeks: int
    start_at: datetime | None
    end_at: datetime | None
    created_at: datetime
    updated_at: datetime | None = None
    created_by_user_id: str | None = None
    updated_by_user_id: str | None = None
    created_by_name: str | None = None
    updated_by_name: str | None = None
    recipe_count: int = 0
    client_count: int = 0


class ProgramRecipeAssign(BaseModel):
    """Assign one or more recipes. Week defaults to 0 (Not Assigned); set later in UI."""

    recipe_id: str | None = None
    recipe_ids: list[str] | None = None
    week: int = Field(default=0, ge=0, le=104)


class ProgramRecipeWeekUpdate(BaseModel):
    week: int = Field(ge=0, le=104)


class ProgramRecipePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    program_id: str
    recipe_id: str
    week: int


class ProgramClientAssign(BaseModel):
    client_user_id: str


class ProgramClientPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    program_id: str
    client_user_id: str


class ProgramDetail(ProgramPublic):
    recipes: list[ProgramRecipePublic] = []
    clients: list[ProgramClientPublic] = []

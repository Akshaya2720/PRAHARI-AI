from datetime import date
from typing import Literal
from pydantic import BaseModel,Field,model_validator

class Doc(BaseModel):
    id:str=Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
    title:str=Field(min_length=1,max_length=160)
    version:str=Field(pattern=r"^[a-zA-Z0-9._-]{1,20}$")
    issuer:str=""
    issued:date|None=None
    expiry:date|None=None
    approval:Literal["Unknown","Pending","Approved","Rejected"]="Unknown"
    supersedes:str=""
    @model_validator(mode="after")
    def valid(self):
        if self.supersedes==self.id or (self.expiry and self.issued and self.expiry<self.issued):
            raise ValueError("Invalid dates or self-supersession")
        return self

class Passage(BaseModel):
    key:str
    doc:str
    page:int
    text:str
    score:float=0

class Finding(BaseModel):
    kind:str
    sources:list[str]
    quotes:list[str]
    unresolved:bool
    inferred:bool=False

class Report(BaseModel):
    status:str
    answer:str
    citations:list[str]
    unsupported:list[str]
    missing:list[str]
    review:bool

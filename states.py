import os

# 1 - type DICT

from typing import TypedDict

class State(TypedDict):
    topic : str
    summary : str
    score : str
    
# 2 - Pydantic approach

# it is good at data validation and type checking at runtime

from pydantic import BaseModel, field_validator

class StateModel(BaseModel):
    topic : str
    summary : str
    score : str = ""
    
    @field_validator
    def score_positive(cls, v):
        if v < 0:
            raise ValueError('score must be positive')
        

# python dataclasses

# standard pyhton dataclasses  but it is used very rarelty

from dataclasses import dataclass, field

@dataclass
class State:
    topic : str = ""
    summary : str = ""
    message : list = field(default_factory=list)
    
    
from langgraph.graph import MessageState

class State(MessageState):
    # message field is already included with add_messages reducer
    # just add your extra fields
    
    user_name : str
    language: str
from typing import TypedDict

class State(TypedDict,total=False):
    query:str
    thread:str
    ai:bool
    scenario:dict
    plan:str
    docs:dict
    evidence:list[dict]
    claims:list[dict]
    authority:dict
    conflicts:list[dict]
    baseline:dict
    dependencies:list
    delta:dict
    result:dict
    review:dict
    history:list[dict]
    errors:list[str]
    iteration:int
    report:dict
    selections:dict

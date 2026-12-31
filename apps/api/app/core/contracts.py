"""Closed offline vocabulary. Numeric form units are explicit in the contract."""
from typing import Literal, Annotated
from pydantic import BaseModel, ConfigDict, Field, model_validator, TypeAdapter

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

Positive = Annotated[float, Field(ge=0.01, le=10000)]
Fraction = Annotated[float, Field(ge=0, lt=1)]

class Enclosure(Strict):
    model_id: Literal["enclosure.v1"]
    geometry: Literal["open_top"]
    unit: Literal["mm"]
    formats: list[Literal["step","stl"]] = Field(min_length=2,max_length=2)
    length: Positive
    width: Positive
    height: Positive
    wall: Positive
    floor: Positive

    @model_validator(mode="after")
    def cavity(self):
        if len(set(self.formats)) != 2 or min(self.length-2*self.wall,self.width-2*self.wall,self.height-self.floor)<0.01:
            raise ValueError("Require STEP and STL and positive cavity dimensions")
        return self

class Charge(Strict):
    model_id: Literal["rc_charge.v1"]
    Vs: Annotated[float,Field(ge=-1000,le=1000)]
    V0: Annotated[float,Field(ge=-1000,le=1000)]
    C: Positive
    unit: Literal["uF","µF","μF"]
    R: list[Positive] = Field(min_length=1,max_length=32)
    resistance_unit: Literal["kOhm","kΩ"]
    tolerance_R: Fraction
    tolerance_C: Fraction
    at_ms: Positive
    duration_ms: Positive
    lower_V: float
    upper_V: float

    @model_validator(mode="after")
    def budget(self):
        if len(set(self.R))!=len(self.R) or self.at_ms>self.duration_ms or self.lower_V>=self.upper_V:
            raise ValueError("Use unique resistances, ordered limits and a time within the simulation")
        if self.duration_ms>100*min(self.R)*self.C*(1-self.tolerance_R)*(1-self.tolerance_C):
            raise ValueError("Budget exceeded. Reduce duration to 100 shortest time constants")
        return self

Design = Annotated[Enclosure|Charge,Field(discriminator="model_id")]
validate = TypeAdapter(Design).validate_python
REGISTRY = {"enclosure.v1": ("cad_generate","mechanical",["step","stl"]),
            "rc_charge.v1": ("rc_charge","electronics",["zip"])}
PRESETS = [
    Enclosure(model_id="enclosure.v1",geometry="open_top",unit="mm",formats=["step","stl"],length=80,width=50,height=30,wall=2,floor=2),
    Charge(model_id="rc_charge.v1",Vs=5,V0=0,C=10,unit="µF",R=[10,12,15,18],resistance_unit="kΩ",tolerance_R=.01,tolerance_C=.05,at_ms=150,duration_ms=600,lower_V=3,upper_V=3.3)
]

"""Board v1. Coordinates in mm from upper left, positive y down, front copper."""
from typing import Literal, Annotated
from pydantic import Field
from .contracts import Strict, Node

Coord=Annotated[float,Field(ge=0,le=10000)]
Pin=Annotated[str,Field(pattern=r"^[A-Z][A-Z0-9_]{0,15}\.[012+\-]$")]


class Place(Strict):
    ref: Node
    x: Coord
    y: Coord
    angle: Literal[0,90,180,270]=0
    locked: bool=False


class Track(Strict):
    start: Pin
    end: Pin
    bend: Literal["horizontal","vertical"]="horizontal"


class Layout(Strict):
    version: Literal["board.1"]="board.1"
    thickness: float=Field(default=1.6,ge=.2,le=5)
    gap: float=Field(default=.25,ge=.15,le=5)
    places: list[Place]=Field(default_factory=list,max_length=32)
    tracks: list[Track]=Field(default_factory=list,max_length=96)
    keepouts: list[Annotated[list[Coord],Field(min_length=4,max_length=4)]]=Field(default_factory=list,max_length=8)

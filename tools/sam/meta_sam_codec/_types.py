from dataclasses import dataclass


@dataclass
class SegmentationMask:
    encoding: str
    width: int
    height: int
    payload: str

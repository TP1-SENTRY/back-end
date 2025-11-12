from enum import Enum


class MapType(str, Enum):
    INCIDENT = "INCIDENT"
    CAMERA = "CAMERA"
    PATROL = "PATROL"

from dataclasses import dataclass
from .layer import Layer

@dataclass
class Props:
    layers: list[Layer]
    sparsity: float
    connection_type: int
from dataclasses import dataclass, field

@dataclass
class NeuronParams:
    decay: float
    threshold: float
    refractory_power: float
    gate: float
    weights: dict[str, list[int] | list[float] | str] = field(
        default_factory=lambda: {"indexes": "", "weights": ""}
    )
    inhibitions: dict[str, list[int] | list[float] | str] = field(
        default_factory=lambda: {"indexes": "", "weights": ""}
    )
    bias: float = 0.0

    def sv_syntax(self, index: int, indent: int = 4):
        if self.inhibitions["indexes"] or self.inhibitions["weights"]:
            inhib = f"{" "*indent*2}" + "inhibitions: '{\n" \
            f"{" "*indent*3}" + "indxs: '{" + f"{str(self.inhibitions['indexes'])[1:-1] if str(self.inhibitions['indexes'])[1:-1] else "default: '0"}" + "},\n" \
            f"{" "*indent*3}" + "weight: '{" + f"{str(self.inhibitions['weights'])[1:-1] if str(self.inhibitions['weights'])[1:-1] else "default: '0"}" + "}\n" \
            f"{" "*indent*2}" + "}\n"
        else:
            inhib = f"{" "*indent*2}" + "inhibitions: '{default: '0}\n" \
        
        return f"{" "*indent}{index}: " + "'{\n" \
        f"{" "*indent*2}weight_count: {len(self.weights['indexes'])},\n" \
        f"{" "*indent*2}inhibition_count: {len(self.inhibitions['indexes'])},\n" \
        f"{" "*indent*2}bias: {self.bias},\n" \
        f"{" "*indent*2}threshold: {self.threshold},\n" \
        f"{" "*indent*2}gate: {self.gate},\n" \
        f"{" "*indent*2}decay: {self.decay},\n" \
        f"{" "*indent*2}refractory_period: {self.refractory_power},\n"\
        f"{" "*indent*2}" + "synapses: '{\n" \
        f"{" "*indent*3}" + "indxs: '{" + f"{str(self.weights['indexes'])[1:-1] if str(self.weights['indexes'])[1:-1] else "default: '0"}" + "},\n" \
        f"{" "*indent*3}" + "weight: '{" + f"{str(self.weights['weights'])[1:-1] if str(self.weights['weights'])[1:-1] else "default: '0"}" + "}\n" \
        f"{" "*indent*2}" + "},\n" + inhib + f"{" "*indent}" + "}\n"

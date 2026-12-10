from dataclasses import dataclass

@dataclass
class Balans:
    balance: float
    deposit: float
    profit_loss: float
    available: float

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            balance=data.get("balance", 0.0),
            deposit=data.get("deposit", 0.0),
            profit_loss=data.get("profitLoss", 0.0),
            available=data.get("available", 0.0),
        )
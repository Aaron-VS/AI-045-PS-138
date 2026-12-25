
from dataclasses import dataclass
from datetime import date
from fractions import Fraction


@dataclass
class SplitLot:
    shareholder_id: str
    quantity: int
    total_cost_basis_paise: int
    acquisition_date: date

    @property
    def cost_per_share_paise(self) -> Fraction:
        if self.quantity <= 0:
            return Fraction(0)

        return Fraction(
            self.total_cost_basis_paise,
            self.quantity
        )


class SplitEngine:

    def process_split(
        self,
        lots: list[SplitLot],
        old_face_value_paise: int,
        new_face_value_paise: int
    ) -> list[SplitLot]:

        if old_face_value_paise <= 0 or new_face_value_paise <= 0:
            raise ValueError("Face values must be positive")

        factor = Fraction(
            old_face_value_paise,
            new_face_value_paise
        )

        # Fractional split shares have no specified handling
        # in the problem statement. Reject unsupported ratios.
        if factor.denominator != 1:
            raise ValueError(
                "Split factor must produce whole shares"
            )

        split_factor = factor.numerator

        results = []

        for lot in lots:

            if not isinstance(lot.quantity, int) or isinstance(lot.quantity, bool) or lot.quantity < 0:
                raise ValueError("Invalid lot quantity")

            if not isinstance(lot.total_cost_basis_paise, int) or isinstance(lot.total_cost_basis_paise, bool) or lot.total_cost_basis_paise < 0:
                raise ValueError("Invalid cost basis")

            new_lot = SplitLot(
                shareholder_id=lot.shareholder_id,
                quantity=lot.quantity * split_factor,
                total_cost_basis_paise=lot.total_cost_basis_paise,
                acquisition_date=lot.acquisition_date
            )

            results.append(new_lot)

        return results

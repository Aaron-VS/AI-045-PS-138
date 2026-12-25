from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Shareholder:

    shareholder_id: str
    name: str
    pan_status: str
    residency_status: str

    form_15g_valid: bool = False
    form_15h_valid: bool = False

    trc_on_file: bool = False
    treaty_rate: Decimal | None = None

    lower_tds_rate: Decimal | None = None
    certificate_limit_paise: int = 0

    def __post_init__(self):

        self.pan_status = self.pan_status.upper()
        self.residency_status = self.residency_status.upper()

        if self.pan_status not in (
            "VALID", "ABSENT", "INOPERATIVE"
        ):
            raise ValueError("Invalid PAN status")

        if self.residency_status not in (
            "RESIDENT", "NON_RESIDENT"
        ):
            raise ValueError("Invalid residency status")

        if self.certificate_limit_paise < 0:
            raise ValueError("Certificate limit cannot be negative")

        if self.certificate_limit_paise > 0:
            if self.lower_tds_rate is None:
                raise ValueError(
                    "Certificate rate is required when certificate limit is provided"
                )

        if self.lower_tds_rate is not None:
            if not Decimal("0") <= self.lower_tds_rate <= Decimal("100"):
                raise ValueError("Invalid certificate rate")

        if self.treaty_rate is not None:
            if not Decimal("0") <= self.treaty_rate <= Decimal("100"):
                raise ValueError("Invalid treaty rate")
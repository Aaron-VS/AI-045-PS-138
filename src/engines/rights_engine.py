
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class RETrade:
    trade_id: str
    seller_id: str
    buyer_id: str
    quantity: int
    trade_date: date


@dataclass
class RETradeResult:
    trade_id: str
    status: str
    reason: str = ""


@dataclass
class RightsApplication:
    shareholder_id: str
    re_exercised: int
    additional_shares_requested: int
    application_date: date


@dataclass
class RightsAllocation:
    shareholder_id: str
    re_exercised: int
    additional_requested: int
    additional_allocated: int
    total_shares_allotted: int
    lapsed_res: int
    amount_payable_paise: int
    cost_basis_paise: int
    acquisition_date: date


class RightsEngine:

    def __init__(
        self,
        numerator: int,
        denominator: int,
        issue_price_paise: int,
        issue_close_date: date,
        allotment_date: date,
        holidays=None
    ):

        if numerator <= 0 or denominator <= 0:
            raise ValueError("Rights ratio must be positive")

        if issue_price_paise <= 0:
            raise ValueError("Issue price must be positive")

        if allotment_date < issue_close_date:
            raise ValueError("Allotment cannot precede issue closure")

        self.numerator = numerator
        self.denominator = denominator
        self.issue_price_paise = issue_price_paise
        self.issue_close_date = issue_close_date
        self.allotment_date = allotment_date
        self.holidays = holidays or set()

        self.original_entitlements = {}
        self.re_balances = {}
        self.total_re_issued = 0
        self.trade_results = []

    # --------------------------------------------------
    # WORKING DAY UTILITIES
    # --------------------------------------------------

    def _subtract_working_days(self, day, count):

        result = day

        for _ in range(count):

            result -= timedelta(days=1)

            while (
                result.weekday() >= 5
                or result in self.holidays
            ):
                result -= timedelta(days=1)

        return result

    @property
    def trading_cutoff_date(self):

        return self._subtract_working_days(
            self.issue_close_date,
            3
        )

    # --------------------------------------------------
    # BR-08: INITIAL RIGHTS ENTITLEMENT
    # --------------------------------------------------

    def calculate_entitlements(self, holdings):

        entitlements = {}

        for shareholder_id, holding in sorted(holdings.items()):

            if (
                not isinstance(holding, int)
                or isinstance(holding, bool)
                or holding < 0
            ):
                raise ValueError("Invalid holding quantity")

            entitlement = (
                holding * self.numerator
            ) // self.denominator

            entitlements[shareholder_id] = entitlement

        self.original_entitlements = entitlements.copy()
        self.re_balances = entitlements.copy()

        self.total_re_issued = sum(entitlements.values())

        self.trade_results = []

        return entitlements.copy()

    # --------------------------------------------------
    # BR-08: RE PURCHASE AND RENUNCIATION
    # --------------------------------------------------

    def process_trades(self, trades):

        if not self.original_entitlements:
            raise RuntimeError(
                "Calculate entitlements before processing trades"
            )

        # Reset balances to original credits.
        self.re_balances = self.original_entitlements.copy()

        cutoff = self.trading_cutoff_date

        results = []
        seen_trade_ids = set()

        # Process trades in chronological order.
        ordered_trades = sorted(
            trades,
            key=lambda t: (t.trade_date, t.trade_id)
        )

        for trade in ordered_trades:

            reason = ""

            if trade.trade_id in seen_trade_ids:
                reason = "Duplicate trade ID"

            elif not trade.trade_id:
                reason = "Missing trade ID"

            elif (
                not isinstance(trade.quantity, int)
                or isinstance(trade.quantity, bool)
                or trade.quantity <= 0
            ):
                reason = "Invalid trade quantity"

            elif trade.seller_id == trade.buyer_id:
                reason = "Seller and buyer cannot be identical"

            elif trade.trade_date > cutoff:
                reason = "Trade after RE trading cut-off"

            elif trade.trade_date > self.issue_close_date:
                reason = "Issue already closed"

            elif self.re_balances.get(
                trade.seller_id, 0
            ) < trade.quantity:
                reason = "Insufficient RE balance"

            if reason:

                results.append(
                    RETradeResult(
                        trade.trade_id,
                        "REJECTED",
                        reason
                    )
                )

                continue

            seen_trade_ids.add(trade.trade_id)

            # Transfer RE ownership.
            self.re_balances[trade.seller_id] -= trade.quantity

            self.re_balances[trade.buyer_id] = (
                self.re_balances.get(trade.buyer_id, 0)
                + trade.quantity
            )

            results.append(
                RETradeResult(
                    trade.trade_id,
                    "ACCEPTED"
                )
            )

        self.trade_results = results

        return results

    # --------------------------------------------------
    # BR-09 AND BR-10: RIGHTS APPLICATIONS
    # --------------------------------------------------

    def process_applications(self, applications):

        if not self.original_entitlements:
            raise RuntimeError(
                "Calculate entitlements first"
            )

        applications_by_holder = {}

        for application in applications:

            sid = application.shareholder_id

            if not sid:
                raise ValueError("Missing shareholder ID")

            if sid in applications_by_holder:
                raise ValueError(
                    f"Duplicate application for {sid}"
                )

            if application.application_date > self.issue_close_date:
                raise ValueError(
                    "Application received after issue close"
                )

            for quantity in (
                application.re_exercised,
                application.additional_shares_requested
            ):

                if (
                    not isinstance(quantity, int)
                    or isinstance(quantity, bool)
                    or quantity < 0
                ):
                    raise ValueError(
                        "Application quantities must be non-negative integers"
                    )

            available = self.re_balances.get(sid, 0)

            if application.re_exercised > available:
                raise ValueError(
                    f"{sid} cannot exercise more REs than held"
                )

            applications_by_holder[sid] = application

        # Calculate base subscriptions.
        base_subscribed = sum(
            app.re_exercised
            for app in applications_by_holder.values()
        )

        # BR-09: Additional applications use the
        # unsubscribed portion of the total issue.

        unsubscribed_pool = max(
            0,
            self.total_re_issued - base_subscribed
        )

        total_additional_demand = sum(
            app.additional_shares_requested
            for app in applications_by_holder.values()
        )

        allocations = {}

        # Allocate additional shares.
        for sid, app in sorted(
            applications_by_holder.items()
        ):

            demand = app.additional_shares_requested

            if total_additional_demand <= unsubscribed_pool:

                additional = demand

            elif total_additional_demand > 0:

                additional = (
                    unsubscribed_pool * demand
                ) // total_additional_demand

            else:

                additional = 0

            lapsed = (
                self.re_balances.get(sid, 0)
                - app.re_exercised
            )

            total_allotted = (
                app.re_exercised + additional
            )

            allocations[sid] = RightsAllocation(
                shareholder_id=sid,
                re_exercised=app.re_exercised,
                additional_requested=demand,
                additional_allocated=additional,
                total_shares_allotted=total_allotted,
                lapsed_res=lapsed,
                amount_payable_paise=(
                    total_allotted * self.issue_price_paise
                ),
                cost_basis_paise=self.issue_price_paise,
                acquisition_date=self.allotment_date
            )

        # Shareholders without applications have all
        # their remaining REs lapse.
        for sid, balance in sorted(self.re_balances.items()):

            if sid not in allocations:

                allocations[sid] = RightsAllocation(
                    shareholder_id=sid,
                    re_exercised=0,
                    additional_requested=0,
                    additional_allocated=0,
                    total_shares_allotted=0,
                    lapsed_res=balance,
                    amount_payable_paise=0,
                    cost_basis_paise=self.issue_price_paise,
                    acquisition_date=self.allotment_date
                )

        return allocations

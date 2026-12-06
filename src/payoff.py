"""The Suhas Payoff Rate.

The annual return an alternative has to earn so that setting aside a fixed
monthly amount leaves you no worse off than sending it to the loan. Before
tax, and compared on the dollars the loan would actually absorb, that return
is just under the loan's own rate (5.90% against 6% in the public example),
because the loan's last month absorbs less than a full extra payment.
Inflation lowers the loan's real rate and the real tying return together,
so it does not open a gap between them. A second, separate figure, the
whole balance discounted back to today, is often quoted as if it were
that same saving. It is not.
"""

def monthly_rate(apr):
    """US mortgage convention: the annual rate divided by twelve."""
    return apr / 12.0


def payment(balance, apr, months):
    """Level monthly payment that amortizes `balance` over `months`."""
    if months <= 0:
        raise ValueError("months must be positive")
    if balance < 0:
        raise ValueError("balance cannot be negative")
    r = monthly_rate(apr)
    if r == 0:
        return balance / months
    return balance * r / (1 - (1 + r) ** (-months))


def _advance(balance, r, paid):
    owed = balance * (1 + r)
    actually = min(owed, paid)
    return owed - actually, actually


def schedule(balance, apr, term_months, extra):
    """Month-by-month amortization with a fixed extra principal payment.

    Returns one dict per month until the balance is gone or the term ends:
    month, balance at the start, interest charged, amount paid, extra
    principal absorbed, and the balance left.
    """
    if extra < 0:
        raise ValueError("extra cannot be negative")
    r = monthly_rate(apr)
    due = payment(balance, apr, term_months)
    rows = []
    for month in range(1, term_months + 1):
        start = balance
        interest = balance * r
        balance, paid = _advance(balance, r, due + extra)
        # extra only exists once the contractual payment is covered, and the
        # final month's contractual payment is smaller than `due`
        contractual = min(due, start * (1 + r))
        absorbed = max(0.0, paid - contractual)
        rows.append({
            "month": month,
            "start": start,
            "interest": interest,
            "paid": paid,
            "extra": absorbed,
            "balance": balance,
        })
        if balance <= 1e-6:
            rows[-1]["balance"] = 0.0
            break
    return rows


def payoff_month(balance, apr, term_months, extra):
    """First month the loan reaches zero, or None if it outlasts the term."""
    rows = schedule(balance, apr, term_months, extra)
    if rows and rows[-1]["balance"] == 0.0:
        return rows[-1]["month"]
    return None


def balance_at(balance, apr, term_months, month, extra=0.0):
    """Balance remaining after `month` payments, paying `extra` extra."""
    rows = schedule(balance, apr, term_months, extra)
    if month < 1 or month > len(rows):
        raise ValueError("month is outside the schedule")
    return rows[month - 1]["balance"]


def future_value(deposit, r, months):
    """Future value of `months` end-of-month deposits earning monthly rate r."""
    if months == 0:
        return 0.0
    if r == 0:
        return deposit * months
    return deposit * ((1 + r) ** months - 1) / r


def _solve_rate(target, months, deposit, tax):
    """Monthly g such that the after-tax future value equals `target`.

    (1 - tax) * deposit * ((1 + g)^n - 1) / g + tax * n * deposit = target
    """
    def value(g):
        gross = deposit * months if abs(g) < 1e-14 else future_value(deposit, g, months)
        return (1 - tax) * gross + tax * deposit * months

    lo, hi = -0.05, 0.1
    for _ in range(200):
        if value(hi) >= target:
            break
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if value(mid) >= target:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def payoff_rate(balance, apr, term_months, extra, tax=0.0):
    """Annual Suhas Payoff Rate, APR convention (monthly g times 12).

    Solves for the return that grows `extra` a month, for exactly as many
    months as prepaying would take, into the balance the loan would still
    carry at that month. `tax` applies to the gain only.

    This assumes a full `extra` goes in every month, including the last,
    when the loan itself can absorb less than that. For the return on the
    dollars the loan would actually take, see `matched_rate`.
    """
    if not 0.0 <= tax < 1.0:
        raise ValueError("tax must be between 0 and 1")
    rows = schedule(balance, apr, term_months, extra)
    if rows[-1]["balance"] != 0.0:
        raise ValueError("the extra never pays the loan off within its term")
    n = rows[-1]["month"]
    owed = balance_at(balance, apr, term_months, n)
    return _solve_rate(owed, n, extra, tax) * 12


def matched_rate(balance, apr, term_months, extra, tax=0.0):
    """Annual return that ties prepaying, on the dollars actually absorbed.

    Each month the alternative receives exactly the extra principal the loan
    absorbed that month, which is less than `extra` in the month the loan
    ends. Before tax it comes out just under the loan's APR: the absorbed dollars,
    grown at the APR, finish ahead of the balance (1,879.77 in the public
    example), so a slightly lower return ties.
    """
    if not 0.0 <= tax < 1.0:
        raise ValueError("tax must be between 0 and 1")
    rows = schedule(balance, apr, term_months, extra)
    if rows[-1]["balance"] != 0.0:
        raise ValueError("the extra never pays the loan off within its term")
    deposits = [row["extra"] for row in rows]
    owed = balance_at(balance, apr, term_months, len(rows))

    def after_tax(g):
        grown = 0.0
        for amount in deposits:
            grown = grown * (1 + g) + amount
        contributed = sum(deposits)
        return grown - tax * max(0.0, grown - contributed)

    lo, hi = -0.05, 0.1
    for _ in range(200):
        mid = (lo + hi) / 2
        if after_tax(mid) >= owed:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2 * 12


def extra_absorbed(balance, apr, term_months, extra):
    """Total extra principal the loan actually absorbs before it ends."""
    return sum(row["extra"] for row in schedule(balance, apr, term_months, extra))


def real_rate(apr, inflation):
    """Fisher real rate: (1 + effective annual) / (1 + inflation) - 1."""
    effective = (1 + monthly_rate(apr)) ** 12 - 1
    return (1 + effective) / (1 + inflation) - 1


def inflation_cost(balance, apr, term_months, extra, inflation):
    """What carrying the extra balance costs, counted once.

    `interest` is charged on the extra balance kept by not prepaying.
    `erosion` is the same balance shrinking with inflation. `net` is the
    real cost. The real-rate story and the shrinking-balance story are this
    one subtraction phrased two ways, so adding them counts `erosion` twice.
    """
    if inflation < 0:
        raise ValueError("inflation cannot be negative")
    r = monthly_rate(apr)
    monthly_inflation = (1 + inflation) ** (1 / 12) - 1
    prepaid = schedule(balance, apr, term_months, extra)
    waiting = schedule(balance, apr, term_months, 0.0)
    n = len(prepaid)
    interest = 0.0
    erosion = 0.0
    gap_sum = 0.0
    for month in range(n):
        gap = waiting[month]["start"] - prepaid[month]["start"]
        gap_sum += gap
        interest += gap * r
        erosion += gap * monthly_inflation
    return {
        "months": n,
        "average_extra_balance": gap_sum / n,
        "interest": interest,
        "erosion": erosion,
        "net": interest - erosion,
    }


def analyze(balance, apr, term_months, extra, inflation=0.0, tax=0.0):
    """Everything the comparison needs, in one dict."""
    rows = schedule(balance, apr, term_months, extra)
    n = len(rows)
    paid_off = rows[-1]["balance"] == 0.0
    owed = balance_at(balance, apr, term_months, n) if paid_off else None
    cost = inflation_cost(balance, apr, term_months, extra, inflation) if paid_off else None
    return {
        "payment": payment(balance, apr, term_months),
        "payoff_month": n if paid_off else None,
        "balance_if_not_prepaid": owed,
        "deposited_if_flat": extra * n,
        "extra_absorbed": extra_absorbed(balance, apr, term_months, extra),
        "payoff_rate": payoff_rate(balance, apr, term_months, extra, tax) if paid_off else None,
        "matched_rate": matched_rate(balance, apr, term_months, extra, tax) if paid_off else None,
        "loan_apr": apr,
        "real_loan_rate": real_rate(apr, inflation),
        "inflation_cost": cost,
    }


def _money(value):
    return f"{value:,.2f}"


def report(result):
    """Plain-text rendering of `analyze`, for the command line."""
    lines = [
        f"payment                    {_money(result['payment'])}",
        f"payoff month               {result['payoff_month']}",
        f"balance if not prepaid     {_money(result['balance_if_not_prepaid'])}",
        f"flat deposits              {_money(result['deposited_if_flat'])}",
        f"extra the loan absorbs     {_money(result['extra_absorbed'])}",
        f"payoff rate (flat)         {result['payoff_rate'] * 100:.4f}%",
        f"payoff rate (matched)      {result['matched_rate'] * 100:.4f}%",
        f"loan APR                   {result['loan_apr'] * 100:.4f}%",
        f"real loan rate             {result['real_loan_rate'] * 100:.4f}%",
    ]
    cost = result["inflation_cost"]
    lines += [
        f"average extra balance      {_money(cost['average_extra_balance'])}",
        f"interest on it             {_money(cost['interest'])}",
        f"inflation gives back       {_money(cost['erosion'])}",
        f"net cost, counted once     {_money(cost['net'])}",
    ]
    return "\n".join(lines)


def _parse(argv):
    import argparse
    parser = argparse.ArgumentParser(prog="suhas-payoff-rate")
    parser.add_argument("--balance", type=float, required=True)
    parser.add_argument("--rate", type=float, required=True, help="annual rate, e.g. 0.06")
    parser.add_argument("--years", type=float, required=True, help="years remaining")
    parser.add_argument("--extra", type=float, required=True, help="monthly extra principal")
    parser.add_argument("--inflation", type=float, default=0.0)
    parser.add_argument("--tax", type=float, default=0.0, help="tax rate on the gain, e.g. 0.188")
    return parser.parse_args(argv)


def main(argv=None):
    import sys
    args = _parse(sys.argv[1:] if argv is None else argv)
    result = analyze(args.balance, args.rate, round(args.years * 12), args.extra,
                     args.inflation, args.tax)
    print(report(result))
    return 0


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "")
    raise SystemExit(main())

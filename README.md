# suhas-payoff-rate

The annual return an alternative investment has to earn so that setting aside a fixed amount each month leaves you no worse off than sending it to the loan. I call it the Suhas Payoff Rate.

It is the monthly g in

```text
(1 - t) * E * ((1 + g)^N - 1) / g + t * N * E = B
```

B is the balance left after N months of ordinary payments, E is the monthly amount set aside, and t is the tax rate on the gain. The quoted rate is 12 times g. Nothing solves g algebraically, so the code solves it numerically.

## What it finds

On a $400,000 loan at a fixed 6% with 25 years left and $1,000 a month extra, the loan is paid off in month 165, and $252,559.20 would still be owed at that point. The loan absorbs $164,000 of the extra, not $165,000, because its final month needs $697.44 in total, which is less than the contractual payment of $2,577.21, so none of that month's $1,000 reaches the principal.

The formula above assumes a full E every month, and on those dollars the return is 5.85% before tax and 6.85% with the gain taxed at 18.8%. That is not the comparison that matters. The loan never took the last $1,000, so the fair comparison sends each month only the extra principal the loan absorbed that month. On those dollars the tying return is 5.90%. Grown at the loan's own 6%, the $164,000 finishes $1,879.77 ahead of the $252,559.20 balance, which is why the return is 5.90% and not exactly 6%. At 18.8% tax on the gain the same comparison needs 6.90%. The code solves the matched version; the flat version is there so the two can be told apart.

## Inflation, counted once

Not prepaying leaves $109,622.99 more outstanding on average over those 165 months.

| | |
| --- | ---: |
| Interest charged on the extra balance | $90,438.97 |
| Inflation at 4% gives back | $59,214.73 |
| Net cost | $31,224.24 |

"A 6% loan at 4% inflation really costs 2%" is that subtraction said as a rate. "The $252,559.20 balance is only worth $147,283.73 today" is a different one: it is the whole balance brought back at 4% over the 165 months, and it includes the principal, not just the interest. The popular version quotes them back to back as if they were one discount. They are two, and the second is not a saving on top of the first.

The 4% is the CPI for the year through October 2026, released November 10, and it is approximate: the October 2025 index was never published during the shutdown, so the comparison uses an estimate. It describes that year, not the next 25.

## Tax is the term that does not cancel

Tax applies to nominal gains, and nominal gains include inflation, which the tax code does not remove. The rate itself does not depend on inflation: the same comparison needs 6.90% whether prices are flat or not. What inflation changes is how much of that 6.90% was ever real. At 4% the real return that ties paying the loan off is 1.99% untaxed and 3.01% with the gain taxed at 18.8%. That point of tax does not grow as inflation rises. It shrinks a little, because the same nominal gain is worth less in today's dollars. The account is still the only input that changes the answer.

## Run it

```sh
python3 src/payoff.py --balance 400000 --rate 0.06 --years 25 --extra 1000 --inflation 0.04
python3 -m unittest tests.test_payoff
```

The [calculator](https://gmsuhas.github.io/suhas-payoff-rate/) is the same arithmetic in a browser, with nothing sent anywhere. The tests pin the public example, including the two real rates and the discounted balance, to the cent.

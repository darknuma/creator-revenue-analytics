# Making the MRR waterfall add up

*Draft for review. All amounts below come from this project’s synthetic dataset.*

The revenue question sounds simple: MRR increased this month, so where did the increase come from? A useful answer separates new customers, expansion, contraction, churn and returning customers. It also has to reconcile to the opening and closing balances.

I started with a definition before writing the movement labels. MRR in this project is the recurring contract value active immediately before the end of a completed UTC month. It is not invoice volume, cash collected, or recognized accounting revenue. Those measures can all be useful, but they answer different questions.

That distinction matters because the billing export contains paid, refunded, void and uncollectible invoices. A failed payment does not by itself tell me that the underlying contract has ended. Conversely, an annual invoice does not mean the entire amount belongs in one month’s recurring revenue. The subscription dates define whether a contract contributes to the month-end balance.

## Annual plans were the first check

The source stores prices in cents and has both monthly and annual intervals. The annual amount needs dividing by twelve, after converting cents to currency units, and quantity needs including. Missing quantity would make a plausible-looking number that systematically understates multi-unit subscriptions.

I checked customer `cus_000113` independently from the raw CSVs. The active annual subscription has a price of 59,000 cents and quantity five. The monthly local value is therefore `59000 × 5 ÷ 100 ÷ 12`. Applying the month-end exchange rate produces $299.830625. The mart returns the same value.

That example is useful because it exercises three assumptions together: units, billing interval and quantity. Checking only a one-unit USD monthly plan would leave all three common mistakes hidden. I saved the raw calculation and the mart result in the validation output so the check is repeatable.

I use the latest available FX rate on or before each reporting date. Weekend gaps are filled forward, and USD has a rate of one. Future rates never fill earlier dates. A separate calendar test checks the full expected date-and-currency grid, because a missing rate can otherwise turn a valid subscription into a NULL amount.

## Churn needs a row

The next problem is less obvious. If I keep only months where a customer has an active subscription, cancellation makes the customer disappear. There is no zero balance to compare with the previous positive balance. The churn calculation then misses exactly the customers it should identify.

The monthly model therefore keeps customer-month rows after cancellation, with MRR equal to zero. Subscription joins use start and end boundaries rather than filtering every historical month by the subscription’s current status. A contract that is canceled today may still have contributed MRR last year.

Once that complete customer calendar exists, the movement calculation has a stable input:

```sql
select
    customer_id,
    month_start,
    mrr_usd,
    coalesce(
        lag(mrr_usd) over (
            partition by customer_id order by month_start
        ), 0
    ) as previous_mrr_usd,
    mrr_usd - previous_mrr_usd as mrr_change_usd
from customer_months;
```

The classification also checks earlier history. A move from zero to positive is new only when the customer has never had a positive month before. Otherwise, it is reactivation. Positive-to-zero is churn, while changes between positive balances are expansion or contraction. An unchanged balance gets an explicit unchanged label.

The generated dataset did not contain a month-end reactivation in the reported October result. I still needed to validate that branch. I added a controlled six-month fixture with balances of 100, 150, 120, zero, 80 and 80. It forces new, expansion, contraction, churn, reactivation and unchanged outcomes in sequence.

## The October waterfall

Here is the resulting October 2026 waterfall, rounded for display:

| Component | USD |
|---|---:|
| Opening MRR | 166,424.84 |
| New | 8,947.68 |
| Expansion | 3,646.78 |
| Contraction | -1,502.53 |
| Churn | -8,510.79 |
| Reactivation | 0.00 |
| Closing MRR | 169,005.99 |

The displayed components can differ by a cent when added because each value is rounded separately. The actual test uses the unrounded values and a small numerical tolerance. It checks that the sum of the signed movement components equals closing MRR minus opening MRR. A second test checks that this month’s opening balance equals the previous month’s closing balance.

I keep contraction and churn negative in the model. That makes the identity easy to inspect: opening balance plus all movement components equals closing balance. The dashboard can format losses differently, but presentation should not require another interpretation of the stored signs.

There is one qualification I would put beside this chart. These movements are measured in reported USD. A customer’s local contract can stay unchanged while the exchange rate moves, which appears as USD expansion or contraction. I have documented that policy. A constant-currency retention view would separate commercial movement from currency movement and should be a distinct metric.

## Retention follows from the same boundary

For NRR, I include only customers who had positive opening MRR. Their closing balances form the numerator; their opening balances form the denominator. New customers and reactivations do not inflate the retained base. Churned customers remain in the denominator and contribute zero to the numerator.

At a real company, I would agree with finance on delinquency, grace periods, pauses, refunds and the effective timing of cancellations. I would also establish a formal data-completeness watermark before closing a month. The current project uses an explicit cutoff because the synthetic export has a known reporting boundary.

The reconciliation tests make mistakes visible, but they cannot choose the business definition. That is why the model documentation includes both the arithmetic and the policy. A waterfall is trustworthy when someone can explain the balance, reproduce it from the source, and see which assumptions still need agreement.

Repository: [creator-revenue-analytics](https://github.com/darknuma/creator-revenue-analytics). Local models: [monthly MRR](../../models/marts/commerce/fct_mrr_monthly.sql) and [movements](../../models/marts/commerce/fct_mrr_movements.sql). Validation: [business checks](../validation/business_checks.json). Add committed permalinks before external publication; this draft has not been published.

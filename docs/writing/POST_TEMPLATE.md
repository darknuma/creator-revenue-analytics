# Post template

Each post takes one problem from your build log. Don't write a tour of the whole project.
Aim for 800–1,200 words, with one diagram or table and one SQL snippet of 30 lines or fewer.

## Suggested series (pick what you actually ran into)

1. **"Deals don't move in straight lines"**: modelling stage history when deals go backwards (Level 2)
2. **"Joining Stripe to HubSpot when nobody filled in the ID"**: fuzzy matching with a `match_method` column (Level 2)
3. **"How much pipeline did we have last Tuesday?"**: date spines and daily pipeline snapshots (Level 3)
4. **"Making the MRR waterfall add up"**: movements, annual plans and the test that proves it (Level 4)
5. **"What my snapshot caught"**: SCD2 in practice (Level 5)

## Structure

**Title:** the problem, not the tool. ("Your win rate is probably wrong", not "Using LAG() in dbt")

**1. The question someone asked** (2–3 sentences)
The business question, from the point of view of the sales leader or RevOps.

**2. Why the obvious answer is wrong** (1 paragraph + a small table of the bad numbers)

**3. What the data actually looks like** (a sample of rows showing the messy part)

**4. The approach and the decision** (the core of the post)
- The model, its grain and where it sits in the DAG
- The SQL that matters
- **The decision you made, and the alternative you rejected.** This shows seniority.

**5. How I know it's right** (the test, plus a number checked by hand)

**6. What I'd do at a real company** (scale, ownership, who you'd check the definition with)

**Footer:** link to the repo and the specific model file.

## Checklist before publishing
- [ ] Someone in sales could follow sections 1–2
- [ ] Every number in the post comes from a query you ran
- [ ] The repo link points to a commit where this code exists
- [ ] Note that the data is synthetic. Don't present it as a real company's data

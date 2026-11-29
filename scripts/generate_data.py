"""
Generate messy, realistic raw data for a creator-platform company (think Kit/ConvertKit).

Three source systems:
  crm/       -> HubSpot-like: owners, accounts, contacts, deals, deal_stage_history
  billing/   -> Stripe-like: customers, subscriptions, invoices
  commerce/  -> creator storefront: products, orders
  reference/ -> fx_rates, sales_targets

Problems are planted ON PURPOSE. Finding and handling them is the exercise.
Do NOT read the PLANTED section below until you've tried finding them yourself
(see CHALLENGES.md, Level 0).

Usage:  python scripts/generate_data.py [--seed 42] [--scale 1.0]
"""
import argparse
import csv
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

p = argparse.ArgumentParser()
p.add_argument("--seed", type=int, default=42)
p.add_argument("--scale", type=float, default=1.0)
args = p.parse_args()

random.seed(args.seed)
fake = Faker()
Faker.seed(args.seed)

OUT = Path(__file__).resolve().parent.parent / "data" / "raw"
START = date(2024, 1, 1)
END = date(2026, 10, 31)
DAYS = (END - START).days
S = args.scale


def write(folder, name, rows):
    d = OUT / folder
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  {folder}/{name}.csv  {len(rows):>6} rows")


def rand_dt(start=START, end=END):
    d = start + timedelta(days=random.randint(0, max(0, (end - start).days)))
    return datetime(d.year, d.month, d.day, random.randint(0, 23), random.randint(0, 59),
                    random.randint(0, 59), tzinfo=timezone.utc)


def loaded(dt, late=False):
    lag = timedelta(days=random.randint(3, 40)) if late else timedelta(minutes=random.randint(5, 600))
    return (dt + lag).strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- CRM
STAGES = ["lead", "qualified", "demo", "proposal", "negotiation", "closed_won", "closed_lost"]
SEGMENTS = ["creator_pro", "agency", "enterprise_publisher"]

owners = []
for i in range(1, 15):
    owners.append({
        "owner_id": 100 + i,
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "email": fake.unique.email(),
        "team": random.choice(["smb", "smb", "mid_market", "enterprise"]),
        "is_active": "true" if i < 12 else "false",   # reps who left still own old deals
        "created_at": rand_dt(START, date(2024, 6, 1)).isoformat(),
    })

accounts, domains = [], []
n_accounts = int(1400 * S)
for i in range(1, n_accounts + 1):
    company = fake.unique.company()
    domain = company.lower().replace(" ", "").replace(",", "").replace(".", "")[:18] + ".com"
    domains.append(domain)
    created = rand_dt()
    accounts.append({
        "account_id": f"acc_{i:05d}",
        "name": company,
        "domain": domain,
        "segment": random.choice(SEGMENTS),
        "country": random.choice(["US"] * 6 + ["GB", "CA", "AU", "DE", "NG", "IN"]),
        "owner_id": random.choice(owners)["owner_id"],
        "created_at": created.isoformat(),
        "_loaded_at": loaded(created),
    })
# duplicate accounts: same company, messy name/domain casing, new id
for j in range(int(60 * S)):
    src = random.choice(accounts[: n_accounts])
    dup = dict(src)
    dup["account_id"] = f"acc_{n_accounts + j + 1:05d}"
    dup["name"] = random.choice([src["name"].upper(), " " + src["name"] + " ", src["name"] + " Inc"])
    dup["domain"] = random.choice(["www." + src["domain"], src["domain"].upper(), src["domain"]])
    dup["created_at"] = rand_dt().isoformat()
    accounts.append(dup)

contacts = []
cid = 0
for a in accounts[:n_accounts]:
    for _ in range(random.randint(1, 4)):
        cid += 1
        first, last = fake.first_name(), fake.last_name()
        email = f"{first}.{last}@{a['domain']}".lower()
        created = rand_dt()
        contacts.append({
            "contact_id": f"con_{cid:06d}",
            "account_id": a["account_id"],
            "first_name": first,
            "last_name": last,
            "email": email,
            "lifecycle_stage": random.choice(["subscriber", "lead", "mql", "sql", "customer"]),
            "lead_source": random.choice(["organic", "paid_search", "referral", "webinar", "outbound", "", None]),
            "created_at": created.isoformat(),
            "_loaded_at": loaded(created),
        })
# duplicate contacts with email casing/whitespace differences
for _ in range(int(150 * S)):
    src = random.choice(contacts)
    cid += 1
    d = dict(src)
    d["contact_id"] = f"con_{cid:06d}"
    d["email"] = random.choice([src["email"].upper(), " " + src["email"], src["email"].title()])
    d["created_at"] = rand_dt().isoformat()
    contacts.append(d)

deals, history = [], []
hid = 0
STAGE_DAYS = {"lead": (1, 10), "qualified": (2, 15), "demo": (3, 20), "proposal": (3, 25), "negotiation": (2, 30)}
for i in range(1, int(2600 * S) + 1):
    acct = random.choice(accounts)
    created = rand_dt(START, END - timedelta(days=20))
    seg = acct["segment"]
    base = {"creator_pro": 2400, "agency": 9000, "enterprise_publisher": 42000}[seg]
    amount = round(random.lognormvariate(0, 0.5) * base, 2)
    currency = "USD" if acct["country"] in ("US",) else random.choice(["USD", "GBP", "EUR", "USD"])

    # walk through stages
    path, t = [], created
    outcome = random.random()
    max_stage = random.choices(range(5), weights=[30, 20, 18, 17, 15])[0]
    for s in STAGES[: max_stage + 1]:
        path.append((s, t))
        t = t + timedelta(days=random.randint(*STAGE_DAYS[s]), hours=random.randint(0, 20))
        # PLANTED: sometimes a deal goes BACKWARDS a stage
        if s in ("proposal", "negotiation") and random.random() < 0.08:
            path.append(("demo", t))
            t += timedelta(days=random.randint(2, 10))
            path.append((s, t))
            t += timedelta(days=random.randint(2, 10))
    closed_at = None
    if t.date() < END:
        if max_stage >= 3 and outcome < 0.55:
            path.append(("closed_won", t)); closed_at = t
        elif outcome < 0.85:
            path.append(("closed_lost", t)); closed_at = t
    stage = path[-1][0]

    for s, ts in path:
        hid += 1
        late = random.random() < 0.03            # PLANTED: late-arriving history rows
        history.append({
            "history_id": hid,
            "deal_id": f"deal_{i:05d}",
            "stage": s.upper() if random.random() < 0.02 else s,   # PLANTED: inconsistent casing
            "changed_at": ts.isoformat(),
            "_loaded_at": loaded(ts, late),
        })
        if random.random() < 0.015:              # PLANTED: exact duplicate events
            history.append(dict(history[-1]))

    deals.append({
        "deal_id": f"deal_{i:05d}",
        "account_id": acct["account_id"],
        "owner_id": random.choice(owners)["owner_id"] if random.random() < 0.97 else "",
        "deal_name": f"{acct['name']} - {random.choice(['Pro', 'Annual', 'Migration', 'Expansion', 'Agency plan'])}",
        "pipeline": "new_business" if random.random() < 0.8 else "expansion",
        "stage": stage,
        # PLANTED: some closed_won deals have no amount; amounts stored as strings sometimes with commas
        "amount": "" if (stage == "closed_won" and random.random() < 0.04)
                  else (f"{amount:,.2f}" if random.random() < 0.05 else f"{amount:.2f}"),
        "currency": currency,
        "created_at": created.isoformat(),
        "closed_at": closed_at.isoformat() if closed_at else "",
        "is_deleted": "true" if random.random() < 0.02 else "false",   # PLANTED: soft deletes
        "_loaded_at": loaded(t),
    })

write("crm", "owners", owners)
write("crm", "accounts", accounts)
write("crm", "contacts", contacts)
write("crm", "deals", deals)
write("crm", "deal_stage_history", history)

# ---------------------------------------------------------------- BILLING
PLANS = {"creator_monthly": 2900, "creator_annual": 29000, "pro_monthly": 5900,
         "pro_annual": 59000, "agency_monthly": 24900}
customers, subs, invoices = [], [], []
won = [d for d in deals if d["stage"] == "closed_won"]
cus_i = sub_i = inv_i = 0

def make_customer(email, crm_hint):
    global cus_i
    cus_i += 1
    created = rand_dt()
    customers.append({
        "id": f"cus_{cus_i:06d}",
        "email": email,
        # PLANTED: crm_account_id metadata only filled sometimes -> you must match on email domain
        "metadata_crm_account_id": crm_hint if random.random() < 0.45 else "",
        "created": int(created.timestamp()),          # epoch seconds, Stripe-style
        "currency": random.choice(["usd", "usd", "gbp", "eur"]),
        "delinquent": "true" if random.random() < 0.03 else "false",
    })
    return customers[-1]

acct_by_id = {a["account_id"]: a for a in accounts}
for d in won:
    a = acct_by_id[d["account_id"]]
    make_customer(f"billing@{random.choice([a['domain'], 'gmail.com']) if random.random() < 0.85 else a['domain']}", a["account_id"])
for _ in range(int(2500 * S)):               # self-serve creators with no CRM deal at all
    make_customer(fake.unique.email(), "")

for c in customers:
    start = datetime.fromtimestamp(c["created"], tz=timezone.utc)
    plan = random.choice(list(PLANS))
    t = start
    while t.date() < END:
        sub_i += 1
        length = random.randint(60, 700)
        end_t = t + timedelta(days=length)
        status = "active" if end_t.date() >= END else random.choice(["canceled", "canceled", "past_due"])
        subs.append({
            "id": f"sub_{sub_i:06d}",
            "customer": c["id"],
            "plan_id": plan,
            "plan_amount": PLANS[plan],               # cents; annual plans need /12 for MRR
            "plan_interval": "year" if "annual" in plan else "month",
            "quantity": 1 if random.random() < 0.95 else random.randint(2, 5),
            "status": status,
            "start_date": int(t.timestamp()),
            "ended_at": "" if status == "active" else int(end_t.timestamp()),
        })
        # invoices
        step = 365 if "annual" in plan else 30
        it = t
        while it < min(end_t, datetime(END.year, END.month, END.day, tzinfo=timezone.utc)):
            inv_i += 1
            st = random.choices(["paid", "refunded", "void", "uncollectible"], weights=[92, 3, 3, 2])[0]
            invoices.append({
                "id": f"in_{inv_i:07d}",
                "customer": c["id"],
                "subscription": subs[-1]["id"],
                "amount_due": PLANS[plan] * subs[-1]["quantity"],
                "amount_paid": PLANS[plan] * subs[-1]["quantity"] if st in ("paid", "refunded") else 0,
                "currency": c["currency"],
                "status": st,
                "created": int(it.timestamp()),
            })
            it += timedelta(days=step)
        # upgrade / downgrade / churn
        if status != "active" and random.random() < 0.4:
            plan = random.choice(list(PLANS)); t = end_t   # plan change: new sub row, same customer
        else:
            break

write("billing", "customers", customers)
write("billing", "subscriptions", subs)
write("billing", "invoices", invoices)

# ---------------------------------------------------------------- COMMERCE
creators = random.sample(customers, k=int(len(customers) * 0.35))
products, orders = [], []
for i, c in enumerate(creators, 1):
    for k in range(random.randint(1, 4)):
        products.append({
            "product_id": f"prod_{i:05d}_{k}",
            "creator_customer_id": c["id"],
            "product_type": random.choice(["ebook", "course", "paid_newsletter", "template", "tip_jar"]),
            "price_cents": random.choice([500, 900, 1500, 2900, 4900, 9900, 19900]),
            "created_at": rand_dt().isoformat(),
        })
oid = 0
for _ in range(int(40000 * S)):
    pr = random.choice(products)
    oid += 1
    ts = rand_dt()
    # PLANTED: mixed timestamp formats
    fmt = random.random()
    created_str = ts.isoformat() if fmt < 0.7 else (ts.strftime("%Y-%m-%d %H:%M:%S") if fmt < 0.9
                  else ts.astimezone(timezone(timedelta(hours=-5))).isoformat())
    gross = pr["price_cents"]
    row = {
        "order_id": f"ord_{oid:07d}",
        "product_id": pr["product_id"],
        "buyer_email": fake.email(),
        "gross_cents": gross,
        "platform_fee_cents": round(gross * 0.035) + 30,
        "currency": random.choice(["usd"] * 8 + ["gbp", "eur"]),
        "status": random.choices(["completed", "refunded", "disputed"], weights=[95, 4, 1])[0],
        "created_at": created_str,
        "_loaded_at": loaded(ts),
    }
    orders.append(row)
    if random.random() < 0.01:                # PLANTED: webhook re-delivery -> duplicate order_id, later load
        again = dict(row); again["_loaded_at"] = loaded(ts, late=True)
        orders.append(again)

write("commerce", "products", products)
write("commerce", "orders", orders)

# ---------------------------------------------------------------- REFERENCE
fx = []
g, e = 0.79, 0.92
for k in range(DAYS + 1):
    d = START + timedelta(days=k)
    g += random.uniform(-0.004, 0.004); e += random.uniform(-0.004, 0.004)
    if d.weekday() >= 5:                       # PLANTED: no rates on weekends
        continue
    fx.append({"rate_date": d.isoformat(), "currency": "GBP", "usd_per_unit": round(1 / g, 5)})
    fx.append({"rate_date": d.isoformat(), "currency": "EUR", "usd_per_unit": round(1 / e, 5)})
write("reference", "fx_rates", fx)

targets = []
for o in owners:
    if o["is_active"] == "false":
        continue
    for y in (2024, 2025, 2026):
        for q in (1, 2, 3, 4):
            targets.append({"owner_id": o["owner_id"], "fiscal_year": y, "fiscal_quarter": q,
                            "bookings_target_usd": random.choice([60000, 80000, 120000, 200000])})
write("reference", "sales_targets", targets)
print("done ->", OUT)

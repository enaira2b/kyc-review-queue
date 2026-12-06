"""Make a synthetic new-account review queue. Seeded, so every run gives the same data.

All people, names and the watchlist are made up. Nothing here comes from a real institution.
Writes data/applications.csv, data/transactions.csv, data/watchlist.csv and data/planted.csv
(planted.csv is the answer key the tests check against).
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
N_APPS = 200
DATA = Path(__file__).parent / "data"

FIRST = ["Maria", "James", "Aisha", "Wei", "Carlos", "Fatima", "John", "Priya", "Lucas", "Grace",
         "Omar", "Elena", "David", "Nia", "Samuel", "Hana", "Pedro", "Chloe", "Kwame", "Sofia"]
LAST = ["Johnson", "Garcia", "Okafor", "Chen", "Patel", "Smith", "Nguyen", "Martinez", "Brown", "Ali",
        "Williams", "Kim", "Lopez", "Mensah", "Davis", "Rossi", "Haddad", "Clark", "Silva", "Moore"]
STATES = ["TX", "NY", "CA", "GA", "FL", "IL", "NJ", "WA"]

# Invented watchlist. Surnames are not in LAST, so clean applicants can't match by accident.
WATCHLIST = ["Dmitri Volkanov", "Rafael Quintero Belmonte", "Anwar Seyitkhan",
             "Lena Marchetti-Vos", "Tomasz Brzezinsky", "Ibrahim Al-Faruqi"]
# How a listed person might really show up on an application: typos, swapped order, dropped letters.
NEAR_MATCHES = ["Dmitry Volkanov", "Belmonte Rafael Quintero", "Anwar Seyitkan",
                "Lena Marchetti Vos", "Tomasz Brzezinski", "Ibrahim Al Faruqi"]


def make(seed=SEED):
    rng = random.Random(seed)
    apps, txns, planted = [], [], []
    ids = list(range(1001, 1001 + N_APPS))
    order = ids[:]
    rng.shuffle(order)
    watch_ids = order[:6]
    doc_ids = order[6:14]
    struct_ids = order[14:19]

    for app_id in ids:
        dob = date(1960, 1, 1) + timedelta(days=rng.randrange(0, 40 * 365))
        state = rng.choice(STATES)
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        app = {"app_id": app_id, "name": name, "dob": dob.isoformat(), "state": state,
               "id_name": name, "id_dob": dob.isoformat(), "id_state": state,
               "id_expires": (date(2027, 1, 1) + timedelta(days=rng.randrange(0, 2000))).isoformat()}
        if app_id in watch_ids:
            near = NEAR_MATCHES[watch_ids.index(app_id)]
            app["name"] = app["id_name"] = near
            planted.append({"app_id": app_id, "flag": "watchlist"})
        if app_id in doc_ids:
            kind = doc_ids.index(app_id) % 3
            if kind == 0:
                app["id_dob"] = (dob + timedelta(days=rng.randrange(400, 3000))).isoformat()
            elif kind == 1:
                app["id_state"] = rng.choice([s for s in STATES if s != state])
            else:
                app["id_expires"] = (date(2026, 1, 1) + timedelta(days=rng.randrange(0, 300))).isoformat()
            planted.append({"app_id": app_id, "flag": "documents"})
        apps.append(app)

        # Normal activity: a few deposits of ordinary size, spread out.
        day = date(2026, 10, 1)
        for _ in range(rng.randrange(1, 5)):
            day += timedelta(days=rng.randrange(3, 15))
            txns.append({"app_id": app_id, "date": day.isoformat(), "type": "cash_deposit",
                         "amount": rng.choice([rng.randrange(50, 3000), rng.randrange(10000, 15000)])})
        if app_id in struct_ids:
            # Structuring: several cash deposits just under the $10,000 reporting line within a week.
            start = date(2026, 11, 3) + timedelta(days=rng.randrange(0, 10))
            for k in range(rng.randrange(3, 5)):
                txns.append({"app_id": app_id, "date": (start + timedelta(days=k * 2)).isoformat(),
                             "type": "cash_deposit", "amount": rng.randrange(9000, 10000)})
            planted.append({"app_id": app_id, "flag": "structuring"})

    txns.sort(key=lambda t: (t["date"], t["app_id"]))
    return apps, txns, planted


def write(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    apps, txns, planted = make()
    write(apps, DATA / "applications.csv")
    write(txns, DATA / "transactions.csv")
    write([{"name": n} for n in WATCHLIST], DATA / "watchlist.csv")
    write(planted, DATA / "planted.csv")
    print(f"{len(apps)} applications, {len(txns)} transactions, {len(planted)} planted issues")

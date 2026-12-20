from planner import Planner, Table

CITIES = ["Rabat", "Fes", "Khouribga", "Tangier", "Agadir"]
users = Table("users", ["id", "name", "city"],
              [{"id": i, "name": f"user{i}", "city": CITIES[i % 5]} for i in range(1, 1001)],
              indexes=["id"])
orders = Table("orders", ["id", "user_id", "amount"],
               [{"id": i, "user_id": i % 1000 + 1, "amount": (i * 37) % 100} for i in range(1, 5001)],
               indexes=["user_id"])
db = Planner([users, orders])


def show(title, sql):
    print(f"\n== {title}\n{sql}")
    plan = db.plan(sql)
    rows = plan.run()
    plan.explain()
    return plan, rows


# 1. an equality on an indexed column -> index scan
plan, rows = show("1. index scan", "SELECT name FROM users WHERE id = 42")
assert rows == [{"users.name": "user42"}] and "IndexScan" in plan.child.label()

# 2. no index on city -> full scan
plan, rows = show("2. sequential scan", "SELECT name FROM users WHERE city = 'Rabat'")
assert len(rows) == 200 and "SeqScan" in plan.child.label()

# 3. join with filters pushed down to each table
sql = ("SELECT users.name, orders.amount FROM users JOIN orders ON users.id = orders.user_id "
       "WHERE users.city = 'Rabat' AND orders.amount > 90")
plan, rows = show("3. optimized join", sql)

# 4. same query with no optimization: same answer, higher cost
naive = db.plan(sql, optimize=False)
naive_rows = naive.run()
print("\n== 4. the same query without optimization")
naive.explain()
key = lambda r: (r["users.name"], r["orders.amount"])
assert sorted(rows, key=key) == sorted(naive_rows, key=key)
print(f"\ncost optimized={plan.cost} naive={naive.cost}  ->  {naive.cost // plan.cost}x cheaper, same {len(rows)} rows")
assert plan.cost < naive.cost

# 5. errors are clear
for bad in ["SELECT id FROM users JOIN orders ON users.id = orders.user_id",
            "SELECT x FROM nothing", "SELECT name FROM users WHERE"]:
    try:
        db.plan(bad)
    except (NameError, SyntaxError) as e:
        print(f"error test: {e}")
print("PASS")

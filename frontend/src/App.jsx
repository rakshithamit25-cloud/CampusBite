import { NavLink, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { api, clearStudent, getStudent, setStudent } from "./api";

function inr(n) {
  if (n == null) return "—";
  return `₹${Number(n).toFixed(2)}`;
}

function Banner({ mcp }) {
  if (!mcp) return null;
  if (mcp.live_enabled) {
    return (
      <div className="banner">
        Live Swiggy Food MCP session detected. Tool failures will surface as errors — CampusBite will not invent a successful Swiggy order.
      </div>
    );
  }
  return (
    <div className="banner">
      <strong>Simulated Swiggy Food MCP mode.</strong> Catalog, coupons and tracking are labelled sample data.
      Live restaurant search uses <code>search_restaurants</code> after OAuth 2.1 PKCE.{" "}
      <a href="https://mcp.swiggy.com/builders/docs/" target="_blank" rel="noreferrer">
        Official docs
      </a>
    </div>
  );
}

function Shell() {
  const student = getStudent();
  return (
    <>
      <nav className="nav">
        <NavLink to="/" className="brand">
          <span className="mark">CB</span> CampusBite
        </NavLink>
        <div className="nav-links">
          <NavLink to="/app">Dashboard</NavLink>
          <NavLink to="/research">Research</NavLink>
          <NavLink to="/survey">Survey</NavLink>
          {student ? <span className="muted">{student.name}</span> : <NavLink to="/start">Enter</NavLink>}
        </div>
      </nav>
    </>
  );
}

function Landing() {
  const navigate = useNavigate();
  return (
    <div className="wrap">
      <section className="hero">
        <div>
          <div className="kicker">Swiggy Food for Thought 2.0 · Complement, don’t clone</div>
          <h1 className="display">Order together. Pay fairly. Stay inside every budget.</h1>
          <p className="lede">
            Hostel groups already want the same biryani. What they don’t have is a way to split
            preferences, delivery and contributions without WhatsApp maths. CampusBite is an AI
            budget-fairness layer on top of Swiggy Food.
          </p>
          <div className="row">
            <button className="btn accent" onClick={() => navigate("/start")}>
              Start a group order
            </button>
            <button className="btn ghost" onClick={() => navigate("/research")}>
              Read the campus brief
            </button>
          </div>
        </div>
        <div className="hero-card">
          <img
            src="https://images.unsplash.com/photo-1555939594-58d7cb561ad1?w=1400&q=80"
            alt="Friends sharing a meal"
          />
          <div className="hero-badge">
            <div className="kicker">Budget Fairness Engine</div>
            Never exceeds a student’s declared cap without explicit confirmation.
          </div>
        </div>
      </section>
      <section className="grid-3">
        <article className="card">
          <div className="pill">Problem</div>
          <h2>Five wallets, one cart</h2>
          <p>Individual orders inflate delivery. Group orders stall on “who eats veg” and “I only have ₹120”.</p>
        </article>
        <article className="card">
          <div className="pill green">Engine</div>
          <h2>Transparent optimisation</h2>
          <p>Reserve delivery + GST first, then fill each plate. Conflicts are named, not hidden in a total.</p>
        </article>
        <article className="card">
          <div className="pill">Swiggy MCP</div>
          <h2>Official Food tools</h2>
          <p>
            Maps to <code>search_restaurants</code>, <code>get_restaurant_menu</code>, cart, coupons,
            <code>place_food_order</code> and <code>track_food_order</code>.
          </p>
        </article>
      </section>
    </div>
  );
}

function Start() {
  const navigate = useNavigate();
  const [name, setName] = useState(getStudent()?.name || "");
  const [hostel, setHostel] = useState(getStudent()?.hostel || "");
  const [error, setError] = useState("");

  async function enter(e) {
    e.preventDefault();
    setError("");
    try {
      const student = await api.session({ name, hostel });
      setStudent(student);
      navigate("/app");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="wrap" style={{ maxWidth: 520 }}>
      <div className="kicker">Student identity</div>
      <h1>Who’s ordering?</h1>
      <p>No password for the prototype — just a name the group can recognise.</p>
      <form className="form card" onSubmit={enter}>
        <label>
          Your name
          <input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
        </label>
        <label>
          Hostel / PG
          <input value={hostel} onChange={(e) => setHostel(e.target.value)} placeholder="Maple PG, Block B" />
        </label>
        {error && <div className="err">{error}</div>}
        <button className="btn primary" type="submit">
          Continue to dashboard
        </button>
      </form>
    </div>
  );
}

function Dashboard() {
  const navigate = useNavigate();
  const student = getStudent();
  const [groups, setGroups] = useState([]);
  const [mcp, setMcp] = useState(null);
  const [error, setError] = useState("");
  const [create, setCreate] = useState({
    hostel_name: student?.hostel || "",
    group_name: "",
    budget_inr: 150,
    preference: "any",
    diet_notes: "",
  });
  const [join, setJoin] = useState({ room_code: "", budget_inr: 150, preference: "any", diet_notes: "" });

  useEffect(() => {
    if (!student) {
      navigate("/start");
      return;
    }
    api.groups().then(setGroups).catch((e) => setError(e.message));
    api.mcp().then(setMcp).catch(() => {});
  }, []);

  async function onCreate(e) {
    e.preventDefault();
    setError("");
    try {
      const group = await api.createGroup(create);
      navigate(`/group/${group.room_code}`);
    } catch (err) {
      setError(err.message);
    }
  }

  async function onJoin(e) {
    e.preventDefault();
    setError("");
    try {
      const group = await api.joinGroup(join);
      navigate(`/group/${group.room_code}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="wrap">
      <Banner mcp={mcp} />
      <div className="row" style={{ justifyContent: "space-between", alignItems: "end" }}>
        <div>
          <div className="kicker">Dashboard</div>
          <h1>Hey {student?.name}, hungry with friends?</h1>
        </div>
        <button
          className="btn ghost small"
          onClick={() => {
            clearStudent();
            navigate("/");
          }}
        >
          Switch student
        </button>
      </div>
      {error && <p className="err">{error}</p>}
      <div className="grid-2" style={{ marginTop: 16 }}>
        <form className="card form" onSubmit={onCreate}>
          <h2>Create a group order</h2>
          <label>
            Hostel name
            <input
              value={create.hostel_name}
              onChange={(e) => setCreate({ ...create, hostel_name: e.target.value })}
              required
            />
          </label>
          <label>
            Group name
            <input
              value={create.group_name}
              onChange={(e) => setCreate({ ...create, group_name: e.target.value })}
              placeholder="Floor 3 night biryani"
              required
            />
          </label>
          <label>
            Your max budget (₹)
            <input
              type="number"
              min="40"
              value={create.budget_inr}
              onChange={(e) => setCreate({ ...create, budget_inr: Number(e.target.value) })}
            />
          </label>
          <label>
            Preference
            <select
              value={create.preference}
              onChange={(e) => setCreate({ ...create, preference: e.target.value })}
            >
              <option value="any">Any</option>
              <option value="veg">Vegetarian</option>
              <option value="nonveg">Non-veg OK</option>
            </select>
          </label>
          <button className="btn accent" type="submit">
            Generate room code
          </button>
        </form>
        <form className="card form" onSubmit={onJoin}>
          <h2>Join with a room code</h2>
          <label>
            Room code
            <input
              value={join.room_code}
              onChange={(e) => setJoin({ ...join, room_code: e.target.value.toUpperCase() })}
              placeholder="A1B2C3"
              required
            />
          </label>
          <label>
            Your max budget (₹)
            <input
              type="number"
              min="40"
              value={join.budget_inr}
              onChange={(e) => setJoin({ ...join, budget_inr: Number(e.target.value) })}
            />
          </label>
          <label>
            Preference
            <select value={join.preference} onChange={(e) => setJoin({ ...join, preference: e.target.value })}>
              <option value="any">Any</option>
              <option value="veg">Vegetarian</option>
              <option value="nonveg">Non-veg OK</option>
            </select>
          </label>
          <button className="btn primary" type="submit">
            Join group
          </button>
        </form>
      </div>
      <h2 style={{ marginTop: 28 }}>Active group orders</h2>
      {groups.length === 0 && <p className="muted">No groups yet. Create one or join a roommate’s code.</p>}
      <div className="grid-3">
        {groups.map((g) => (
          <button key={g.id} className="card" style={{ textAlign: "left" }} onClick={() => navigate(`/group/${g.room_code}`)}>
            <div className="pill">{g.room_code}</div>
            <h3>{g.group_name}</h3>
            <p>
              {g.hostel_name} · {g.member_count} students · {g.status}
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}

function GroupRoom() {
  const { code } = useParams();
  const student = getStudent();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [tab, setTab] = useState("members");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [vegOnly, setVegOnly] = useState(false);
  const [restaurants, setRestaurants] = useState([]);
  const [menu, setMenu] = useState(null);
  const [plan, setPlan] = useState(null);
  const [chat, setChat] = useState([
    {
      role: "bot",
      text: "CampusBite AI here. Try: We are 5 friends. Our budget is ₹100 each. Suggest dinner.",
    },
  ]);
  const [draft, setDraft] = useState("We are 5 friends. Our budget is ₹100 each. Suggest dinner.");
  const [busy, setBusy] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [coupons, setCoupons] = useState(null);

  async function refresh() {
    const group = await api.group(code);
    setData(group);
    if (group?.restaurant_id && menu?.id !== group.restaurant_id) {
      api.restaurant(group.restaurant_id).then(setMenu).catch(() => {});
    }
    return group;
  }

  useEffect(() => {
    if (!student) {
      navigate("/start");
      return;
    }
    refresh().catch((e) => setError(e.message));
    api
      .restaurants(vegOnly ? "?veg_only=true" : "")
      .then((r) => setRestaurants(r.restaurants))
      .catch(() => {});
  }, [code]);

  const me = data?.members?.find((m) => m.student_id === student?.id);
  const quote = data?.quote;

  async function saveBudget(e) {
    e.preventDefault();
    setSavedMsg("");
    const form = new FormData(e.target);
    try {
      await api.patchMe(code, {
        budget_inr: Number(form.get("budget_inr")),
        preference: form.get("preference"),
        diet_notes: form.get("diet_notes"),
      });
      await refresh();
      setSavedMsg("Budget and preferences saved.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function loadMenu(id) {
    setError("");
    try {
      await api.selectRestaurant(code, id);
      const detail = await api.restaurant(id, vegOnly ? "?veg_only=true" : "");
      setMenu(detail);
      setTab("menu");
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function addItem(itemId) {
    setError("");
    try {
      await api.addCart(code, { menu_item_id: itemId, quantity: 1 });
      await refresh();
    } catch (err) {
      if (err.payload?.detail?.code === "BUDGET_EXCEEDED") {
        const ok = window.confirm(`${err.message}\n\nAllow this over-budget add for yourself only?`);
        if (ok) {
          await api.addCart(code, { menu_item_id: itemId, quantity: 1, allow_over_budget: true });
          await api.patchMe(code, { allow_over_budget: true });
          await refresh();
          return;
        }
      }
      setError(err.message);
    }
  }

  async function changeQty(line, quantity) {
    try {
      await api.patchCart(code, line.id, { quantity });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function runOptimiser(apply) {
    setBusy(true);
    setError("");
    try {
      const result = await api.optimize(code, apply);
      setPlan(result);
      if (apply) {
        setTab("cart");
        if (result.group?.restaurant_id) {
          const detail = await api.restaurant(result.group.restaurant_id);
          setMenu(detail);
        }
      } else {
        setTab("ai");
      }
      await refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmMe() {
    try {
      await api.patchMe(code, { confirmed: true });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function placeOrder() {
    setBusy(true);
    setError("");
    try {
      const result = await api.place(code, { confirm: true });
      setTab("track");
      await refresh();
      if (result.simulated) {
        window.alert(result.warning);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function sendChat(e) {
    e.preventDefault();
    const message = draft.trim();
    if (!message) return;
    setChat((c) => [...c, { role: "me", text: message }]);
    setDraft("");
    try {
      const res = await api.assistant({ message, room_code: code });
      setChat((c) => [...c, { role: "bot", text: res.reply }]);
      if (res.plan) setPlan({ best: res.plan, alternatives: [] });
    } catch (err) {
      setChat((c) => [...c, { role: "bot", text: err.message }]);
    }
  }

  const filteredRestaurants = useMemo(() => {
    const q = query.toLowerCase();
    return restaurants.filter((r) => {
      if (vegOnly && !r.veg_only) return false;
      return `${r.name} ${r.cuisine}`.toLowerCase().includes(q);
    });
  }, [restaurants, query, vegOnly]);

  if (!data) {
    return (
      <div className="wrap">
        <p>{error || "Loading group…"}</p>
      </div>
    );
  }

  return (
    <div className="wrap">
      <Banner mcp={data.mcp} />
      <div className="kicker">Room {data.room_code}</div>
      <h1>
        {data.group_name} <span className="muted">· {data.hostel_name}</span>
      </h1>
      <p>
        Share this code with roommates. Status: <strong>{data.status}</strong>
        {data.mcp_mode === "simulated" && (
          <span className="pill sim" style={{ marginLeft: 8 }}>
            Simulated MCP
          </span>
        )}
      </p>
      {error && <p className="err">{error}</p>}
      <div className="tabs">
        {["members", "discover", "menu", "ai", "cart", "confirm", "track"].map((t) => (
          <button key={t} className={`tab ${tab === t ? "on" : ""}`} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>
      <div className="workspace">
        <aside className="card">
          <h2>Members</h2>
          {data.members.map((m) => {
            const bill = quote?.bills?.find((b) => b.student_id === m.student_id);
            const pct = bill ? Math.min(100, (bill.contribution_paise / m.budget_paise) * 100) : 0;
            return (
              <div className="member" key={m.id}>
                <div>
                  <strong>
                    {m.name} {m.student_id === student.id ? "(you)" : ""}
                  </strong>
                  <div className="muted">
                    cap {inr(m.budget_inr)} · {m.preference}
                    {m.confirmed ? " · confirmed" : ""}
                  </div>
                  <div className={`bar ${bill && !bill.within_budget ? "over" : ""}`}>
                    <span style={{ width: `${pct}%` }} />
                  </div>
                </div>
                <div className="muted">{bill ? inr(bill.contribution_inr) : "—"}</div>
              </div>
            );
          })}
        </aside>
        <main className="card">
          {tab === "members" && (
            <form className="form" onSubmit={saveBudget}>
              <h2>Your budget & preference</h2>
              <label>
                Max spend (₹)
                <input name="budget_inr" type="number" min="40" defaultValue={me?.budget_inr || 150} />
              </label>
              <label>
                Food preference
                <select name="preference" defaultValue={me?.preference || "any"}>
                  <option value="any">Any</option>
                  <option value="veg">Vegetarian</option>
                  <option value="nonveg">Non-veg OK</option>
                </select>
              </label>
              <label>
                Diet notes
                <input name="diet_notes" defaultValue={me?.diet_notes || ""} placeholder="Jain, no onion, extra spicy" />
              </label>
              {savedMsg && <p className="ok">{savedMsg}</p>}
              <div className="row">
                <button className="btn primary" type="submit">
                  Save
                </button>
                <button className="btn ghost" type="button" onClick={() => setTab("discover")}>
                  Discover restaurants →
                </button>
                <button className="btn accent" type="button" onClick={() => setTab("ai")}>
                  Run AI Optimiser →
                </button>
              </div>
            </form>
          )}
          {tab === "discover" && (
            <>
              <div className="row">
                <input
                  placeholder="Search restaurants or cuisine"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
                <label style={{ flexDirection: "row", alignItems: "center" }}>
                  <input type="checkbox" checked={vegOnly} onChange={(e) => setVegOnly(e.target.checked)} /> Veg only
                </label>
              </div>
              <p className="muted">
                Discovery currently uses the labelled CampusBite catalog mapped to MCP tool{" "}
                <code>search_restaurants</code>.
              </p>
              <div className="rest-grid">
                {filteredRestaurants.map((r) => (
                  <button
                    key={r.id}
                    className={`rest ${data.restaurant_id === r.id ? "active" : ""}`}
                    onClick={() => loadMenu(r.id)}
                  >
                    <img src={r.image_url} alt="" />
                    <div className="body">
                      <strong>{r.name}</strong>
                      <div className="muted">
                        {r.cuisine} · {r.rating}★ · {r.eta_mins} min
                      </div>
                      {r.simulated && <span className="pill sim">Sample menu</span>}
                    </div>
                  </button>
                ))}
              </div>
            </>
          )}
          {tab === "menu" && (
            <>
              {!menu && <p>Pick a restaurant in Discover first.</p>}
              {menu && (
                <>
                  <h2>{menu.name}</h2>
                  <p className="muted">{menu.cuisine} · mapped to get_restaurant_menu / search_menu</p>
                  <div className="row" style={{ marginBottom: 10 }}>
                    <input
                      placeholder="Filter dishes"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                    <label style={{ flexDirection: "row", alignItems: "center" }}>
                      <input type="checkbox" checked={vegOnly} onChange={(e) => setVegOnly(e.target.checked)} /> Veg only
                    </label>
                  </div>
                  {menu.items
                    .filter((item) => !query || item.name.toLowerCase().includes(query.toLowerCase()))
                    .filter((item) => !vegOnly || item.is_veg)
                    .map((item) => (
                      <div className="menu-item" key={item.id}>
                        <span className={`dot ${item.is_veg ? "" : "nv"}`} />
                        <div>
                          <strong>{item.name}</strong>
                          <div className="muted">{item.description}</div>
                        </div>
                        <div>
                          <div>{inr(item.price_inr)}</div>
                          <button className="btn small accent" onClick={() => addItem(item.id)}>
                            Add
                          </button>
                        </div>
                      </div>
                    ))}
                </>
              )}
            </>
          )}
          {tab === "ai" && (
            <>
              <h2>AI Budget Optimiser</h2>
              <p>
                The engine splits delivery, reserves GST, then picks value dishes that fit each cap. It will
                not silently overspend.
              </p>
              <div className="row">
                <button className="btn accent" disabled={busy} onClick={() => runOptimiser(false)}>
                  Recommend combinations
                </button>
                <button className="btn primary" disabled={busy} onClick={() => runOptimiser(true)}>
                  Apply best plan to cart
                </button>
              </div>
              {plan?.best && (
                <div style={{ marginTop: 16 }}>
                  <span className={`pill ${plan.best.feasible ? "green" : "warn"}`}>
                    {plan.best.feasible ? "Feasible" : "Conflicts"} · fairness {plan.best.fairness_score}
                  </span>
                  <p>{plan.best.explanation}</p>
                  <ol>
                    {plan.best.steps.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ol>
                  {plan.best.conflicts?.map((c) => (
                    <p className="err" key={c.message}>
                      {c.message}
                    </p>
                  ))}
                  {plan.best.alternatives?.length > 0 && (
                    <>
                      <h3>Cheaper alternatives</h3>
                      {plan.best.alternatives.map((a) => (
                        <p key={a.item_id + a.for} className="muted">
                          For {a.for}: {a.name} · {inr(a.price_inr)}
                        </p>
                      ))}
                    </>
                  )}
                </div>
              )}
              <h2 style={{ marginTop: 24 }}>CampusBite AI</h2>
              <div className="chat">
                {chat.map((m, i) => (
                  <div key={i} className={`bubble ${m.role}`}>
                    {m.text}
                  </div>
                ))}
              </div>
              <form className="row" onSubmit={sendChat} style={{ marginTop: 8 }}>
                <input value={draft} onChange={(e) => setDraft(e.target.value)} />
                <button className="btn primary" type="submit">
                  Ask
                </button>
              </form>
            </>
          )}
          {tab === "cart" && (
            <>
              <h2>Group cart</h2>
              {data.cart.length === 0 && <p>Cart is empty. Discover food or apply an AI plan.</p>}
              {data.cart.map((line) => {
                const owner = data.members.find((m) => m.student_id === line.student_id);
                return (
                  <div className="menu-item" key={line.id}>
                    <span className={`dot ${line.is_veg ? "" : "nv"}`} />
                    <div>
                      <strong>{line.name}</strong>
                      <div className="muted">
                        {owner?.name} · {inr(line.unit_price_inr)}
                      </div>
                    </div>
                    <div className="row">
                      {line.student_id === student.id && (
                        <>
                          <button className="btn small ghost" onClick={() => changeQty(line, line.quantity - 1)}>
                            −
                          </button>
                          <span>{line.quantity}</span>
                          <button className="btn small ghost" onClick={() => changeQty(line, line.quantity + 1)}>
                            +
                          </button>
                        </>
                      )}
                      {line.student_id !== student.id && <span>×{line.quantity}</span>}
                    </div>
                  </div>
                );
              })}
              {quote && (
                <div style={{ marginTop: 12 }}>
                  <p>Food {inr(quote.group_subtotal_inr)}</p>
                  <p>Packaging {inr(quote.packaging_inr)}</p>
                  <p>Delivery {inr(quote.delivery_inr)}</p>
                  <p>GST {inr(quote.gst_inr)}</p>
                  <h3>Total {inr(quote.group_total_inr)}</h3>
                  <p className="muted">Vs ordering alone: save {inr(quote.group_saving_inr)} on delivery duplication.</p>
                  <div className="row" style={{ marginTop: 10 }}>
                    <button
                      className="btn ghost small"
                      type="button"
                      onClick={async () => {
                        setError("");
                        try {
                          const res = await api.coupons(code);
                          setCoupons(res);
                        } catch (err) {
                          setError(err.message);
                        }
                      }}
                    >
                      Check coupons (MCP)
                    </button>
                    <button className="btn accent" type="button" onClick={() => setTab("confirm")}>
                      Review &amp; confirm →
                    </button>
                  </div>
                  {coupons && (
                    <div className="card" style={{ marginTop: 12 }}>
                      <div className="kicker">
                        {coupons.simulated ? "Simulated sample coupons" : "Swiggy MCP coupons"} · {coupons.mcp_tool}
                      </div>
                      {coupons.note && <p className="muted">{coupons.note}</p>}
                      {Array.isArray(coupons.coupons) &&
                        coupons.coupons.map((c) => (
                          <p key={c.code}>
                            <strong>{c.code}</strong> — {c.title}{" "}
                            <span className={`pill ${c.eligible ? "green" : "sim"}`}>
                              {c.eligible ? "Eligible" : `Min ₹${c.min_order_inr}`}
                            </span>
                          </p>
                        ))}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
          {tab === "confirm" && (
            <>
              <h2>Order confirmation</h2>
              <p>Each student must confirm their own contribution. Nothing is charged until then.</p>
              {quote?.bills?.map((b) => (
                <div className="member" key={b.student_id}>
                  <div>
                    <strong>{b.name}</strong>
                    <div className="muted">
                      {b.assignments.map((a) => a.item_name).join(", ") || "No items"}
                    </div>
                  </div>
                  <div>
                    {inr(b.contribution_inr)} / {inr(b.budget_inr)}
                    {!b.within_budget && <div className="err">Over budget</div>}
                  </div>
                </div>
              ))}
              <div className="row" style={{ marginTop: 12 }}>
                <button className="btn primary" onClick={confirmMe} disabled={me?.confirmed}>
                  {me?.confirmed ? "You confirmed" : `Confirm my ${inr(quote?.bills?.find((b) => b.student_id === student.id)?.contribution_inr)}`}
                </button>
                <button className="btn accent" disabled={busy || !data.all_confirmed} onClick={placeOrder}>
                  Lock group & start tracking
                </button>
              </div>
              {!data.all_confirmed && <p className="muted">Waiting on every member’s confirmation.</p>}
            </>
          )}
          {tab === "track" && <Track code={code} />}
        </main>
        <aside className="card">
          <h2>Contribution</h2>
          {quote ? (
            <>
              <h3>{inr(quote.group_total_inr)}</h3>
              <p className="muted">Fairness {quote.fairness_score}</p>
              {quote.bills.map((b) => (
                <p key={b.student_id}>
                  {b.name}: {inr(b.contribution_inr)} {b.within_budget ? "" : "⚠"}
                </p>
              ))}
            </>
          ) : (
            <p className="muted">Add food to see the split.</p>
          )}
        </aside>
      </div>
    </div>
  );
}

function Track({ code }) {
  const [track, setTrack] = useState(null);
  useEffect(() => {
    let alive = true;
    async function load() {
      try {
        const data = await api.track(code);
        if (alive) setTrack(data);
      } catch {
        /* ignore polling errors */
      }
    }
    load();
    const id = setInterval(load, 4000);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, [code]);
  if (!track) return <p>No tracking yet. Confirm and lock the group first.</p>;
  return (
    <>
      <h2>Tracking</h2>
      {track.simulated && (
        <p className="pill warn">Simulated journey — not a live Swiggy delivery.</p>
      )}
      {track.simulated_order_id && <p>Demo order id {track.simulated_order_id}</p>}
      <div className="timeline">
        {track.timeline.map((step) => (
          <div className={`step ${step.reached ? "done" : ""}`} key={step.at + step.label}>
            <div className="node" />
            <div>
              <strong>{step.label}</strong>
              <div className="muted">{step.detail}</div>
            </div>
          </div>
        ))}
        {track.timeline.length === 0 && <p>Lock the order on the Confirm tab to start the demo timeline.</p>}
      </div>
    </>
  );
}

function Research() {
  const [meta, setMeta] = useState(null);
  useEffect(() => {
    api.surveyMeta().then(setMeta).catch(() => {});
  }, []);
  return (
    <div className="wrap">
      <div className="kicker">Primary research</div>
      <h1>Campus insight — placeholders until fieldwork</h1>
      <p>
        Competition submissions must not invent survey numbers. Responses stored in this prototype:{" "}
        <strong>{meta?.response_count ?? "…"}</strong>. Findings stay empty until a real campus run.
      </p>
      <div className="grid-2">
        <article className="card">
          <h2>Observed problem (qualitative brief)</h2>
          <p>
            Hostel students often want to share a Swiggy order. Coordination of menus, veg constraints and
            unequal wallets happens in chat threads. Delivery fees punish solo orders.
          </p>
        </article>
        <article className="card">
          <h2>Research results</h2>
          <p>Ordering frequency: <em>Awaiting campus survey</em></p>
          <p>Average budget: <em>Awaiting campus survey</em></p>
          <p>Group habit: <em>Awaiting campus survey</em></p>
          <p>Coordination difficulty: <em>Awaiting campus survey</em></p>
          <p>Interest in CampusBite: <em>Awaiting campus survey</em></p>
        </article>
      </div>
    </div>
  );
}

function Survey() {
  const [ok, setOk] = useState("");
  const [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.target).entries());
    form.avg_budget_inr = Number(form.avg_budget_inr || 0);
    try {
      const res = await api.survey(form);
      setOk(res.message);
      setError("");
      e.target.reset();
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <div className="wrap" style={{ maxWidth: 640 }}>
      <div className="kicker">Fieldwork template</div>
      <h1>Student food-ordering survey</h1>
      <p>Use this on campus. Do not pre-fill fictional answers.</p>
      <form className="card form" onSubmit={submit}>
        <label>
          Campus / hostel
          <input name="campus" required />
        </label>
        <label>
          How often do you order food in?
          <select name="frequency" required>
            <option value="">Select</option>
            <option>Daily</option>
            <option>2–3 times a week</option>
            <option>Weekly</option>
            <option>Rarely</option>
          </select>
        </label>
        <label>
          Typical personal budget per order (₹)
          <input name="avg_budget_inr" type="number" min="0" required />
        </label>
        <label>
          Do you order with friends?
          <select name="group_habit" required>
            <option value="">Select</option>
            <option>Usually as a group</option>
            <option>Sometimes</option>
            <option>Almost always alone</option>
          </select>
        </label>
        <label>
          What’s hard about coordinating a group order?
          <textarea name="coordination_pain" rows="3" />
        </label>
        <label>
          How do you prefer to handle individual budgets?
          <textarea name="budget_preference" rows="2" />
        </label>
        <label>
          Interest in CampusBite
          <select name="interest" required>
            <option value="">Select</option>
            <option>Would use weekly</option>
            <option>Would try once</option>
            <option>Not interested</option>
          </select>
        </label>
        <label>
          Anything else
          <textarea name="notes" rows="2" />
        </label>
        {ok && <p className="ok">{ok}</p>}
        {error && <p className="err">{error}</p>}
        <button className="btn primary" type="submit">
          Store response
        </button>
      </form>
    </div>
  );
}

export default function App() {
  return (
    <>
      <Shell />
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/start" element={<Start />} />
        <Route path="/app" element={<Dashboard />} />
        <Route path="/group/:code" element={<GroupRoom />} />
        <Route path="/research" element={<Research />} />
        <Route path="/survey" element={<Survey />} />
      </Routes>
      <footer className="footer">CampusBite complements Swiggy. Simulated orders are never claimed as live Swiggy transactions.</footer>
    </>
  );
}

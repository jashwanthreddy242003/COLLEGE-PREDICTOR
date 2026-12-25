import React, { useState, useEffect, createContext, useContext } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useLocation,
  useNavigate,
  useParams,
} from "react-router-dom";
import {
  GraduationCap,
  Menu,
  X,
  ArrowRight,
  ChartNoAxesColumn,
  CalendarDays,
  BookOpen,
  Compass,
  Landmark,
  GitCompare,
  Bookmark,
  MapPin,
  Search,
  ShieldCheck,
  Target,
  Info,
  History,
  ChevronDown,
} from "lucide-react";
import "@fontsource-variable/manrope";
import "./style.css";
import { api, useData, session, signedIn, logout } from "./api";
const Context = createContext();
const money = (n) =>
  n == null ? "Fee unavailable" : "₹" + n.toLocaleString("en-IN");
const formData = (e) =>
  Object.fromEntries(
    [...new FormData(e.currentTarget)].filter(([, v]) => v !== ""),
  );
const links = {
  "/": "Home",
  "/predict": "College Predictor",
  "/colleges": "Explore Colleges",
  "/compare": "Compare",
  "/about": "About",
};
function Logo() {
  return (
    <Link className="logo" to="/">
      <GraduationCap size={36} strokeWidth={2.4} />
      <span>
        Rank<b>Path</b>
      </span>
    </Link>
  );
}
function App() {
  const [logged, setLogged] = useState(false),
    [open, toggle] = useState(false),
    [compare, setCompare] = useState([]);
  const options = useData("options/");
  const { pathname } = useLocation();
  useEffect(() => {
    const update = () => setLogged(signedIn());
    window.addEventListener("session", update);
    return () => window.removeEventListener("session", update);
  }, []);
  useEffect(() => {
    toggle(false);
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <Context.Provider value={{ ...options, logged, compare, setCompare }}>
      <header>
        <div className="wrap flex items-center justify-between">
          <Logo />
          <button
            className="mobile"
            aria-label="Toggle menu"
            onClick={() => toggle(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
          <nav className={open ? "open" : ""}>
            {Object.entries(links).map(([url, title]) => (
              <NavLink key={url} to={url}>
                {title}
                {url === "/compare" && compare.length
                  ? " (" + compare.length + ")"
                  : ""}
              </NavLink>
            ))}
            {logged ? (
              <>
                <Link className="btn" to="/dashboard">
                  Dashboard
                </Link>
                <button onClick={logout}>Log out</button>
              </>
            ) : (
              <>
                <Link className="login" to="/login">
                  Log in
                </Link>
                <Link className="btn" to="/register">
                  Sign up <ArrowRight size={16} />
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/predict" element={<Predict />} />
          <Route path="/colleges" element={<Catalog />} />
          <Route path="/colleges/:id" element={<Detail />} />
          <Route path="/compare" element={<Compare />} />
          {["login", "register", "contact"].map((type) => (
            <Route
              key={type}
              path={"/" + type}
              element={<Account key={type} type={type} />}
            />
          ))}
          <Route
            path="/dashboard"
            element={logged ? <Dashboard /> : <Account type="login" />}
          />
          <Route
            path="/history"
            element={
              logged ? (
                <Page title="Prediction history">
                  <Past />
                </Page>
              ) : (
                <Account type="login" />
              )
            }
          />
          <Route
            path="/about"
            element={
              <Page title="About RankPath">
                <article className="stack">
                  <p>
                    RankPath helps TG and AP EAPCET students compare engineering
                    programmes using last year’s closing ranks and tuition fees.
                  </p>
                  <Method />
                  <Link to="/contact">Contact us →</Link>
                </article>
              </Page>
            }
          />
          <Route
            path="*"
            element={
              <Page title="Page not found">
                <Link to="/">Return home</Link>
              </Page>
            }
          />
        </Routes>
      </main>
      <footer>
        <div className="wrap flex flex-wrap justify-between items-center gap-5">
          <Logo />
          <small>Historical cutoffs cannot guarantee admission.</small>
          <Link to="/about">About us</Link>
          <Link to="/contact">Contact us</Link>
        </div>
      </footer>
    </Context.Provider>
  );
}
function Page({ title, children }) {
  return (
    <section className="wrap page stack">
      <h1>{title}</h1>
      {children}
    </section>
  );
}
function Wait({ error }) {
  return (
    <p className={error ? "error" : "animate-pulse"} role="status">
      {error || "Loading…"}
    </p>
  );
}
function Demo() {
  return (
    <span className="demo">
      <Info size={15} /> Demo data
    </span>
  );
}
function Field({
  name,
  label,
  icon: Icon,
  initial,
  optional = false,
  ...props
}) {
  const { data } = useContext(Context);
  const values = data[name];
  return (
    <label>
      {label}
      <span className={"field " + (Icon ? "hasIcon" : "")}>
        {Icon && <Icon size={19} />}
        {values ? (
          <>
            <select
              name={name}
              defaultValue={initial ?? (optional ? "" : values[0])}
              required={!optional}
              {...props}
            >
              {optional && <option value="">Any {label.toLowerCase()}</option>}
              {values.map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
            <ChevronDown size={16} />
          </>
        ) : (
          <input
            name={name}
            defaultValue={initial}
            type="number"
            min={1}
            required={!optional}
            {...props}
          />
        )}
      </span>
    </label>
  );
}
function Basics({ initial = {} }) {
  const { data } = useContext(Context);
  return (
    <>
      <Field
        name="exam"
        label="Entrance exam"
        icon={BookOpen}
        initial={initial.exam || data.exam.find((x) => x.startsWith("TG"))}
      />
      <Field
        name="rank"
        label="Your rank"
        icon={ChartNoAxesColumn}
        placeholder="Enter your rank"
        initial={initial.rank}
      />
      <Field
        name="year"
        label="Exam year"
        icon={CalendarDays}
        min={2001}
        max={2101}
        initial={
          initial.year ||
          (data.demo && data.years.length
            ? data.years[0] + 1
            : new Date().getFullYear())
        }
      />
    </>
  );
}
function Home() {
  const { data, error } = useContext(Context),
    go = useNavigate();
  return (
    <>
      <section className="hero">
        <div className="wrap">
          <div className="eyebrow">
            <span /> TG & AP EAPCET
          </div>
          <h1>
            Find the right college
            <br />
            for <em>your rank.</em>
          </h1>
          <p>
            Explore colleges, check past cutoffs, and compare your options for
            TG and AP EAPCET counselling.
          </p>
        </div>
      </section>
      <div className="wrap">
        <article className="quick">
          <div className="flex items-center justify-between gap-2">
            <h2>
              <span className="symbol">
                <Compass />
              </span>
              College Predictor
            </h2>
            {data?.demo && <Demo />}
          </div>
          {!data ? (
            <Wait error={error} />
          ) : data.exam.length ? (
            <form
              className="quickform"
              onSubmit={(e) => {
                e.preventDefault();
                go("/predict", { state: formData(e) });
              }}
            >
              <Basics />
              <button className="btn">
                Predict colleges <ArrowRight size={19} />
              </button>
            </form>
          ) : (
            <p>No exams available yet.</p>
          )}
          <small className="flex gap-2 items-center">
            <ShieldCheck size={17} />
            Based on historical closing ranks. Admission is not guaranteed.
          </small>
        </article>
        <section className="tools">
          <h2>Plan your counselling</h2>
          <div className="grid md:grid-cols-3 gap-5">
            {[
              [
                Landmark,
                "Explore colleges",
                "Browse branches, districts and fees.",
                "/colleges",
              ],
              [
                GitCompare,
                "Compare colleges",
                "See up to three colleges side by side.",
                "/compare",
              ],
              [
                Bookmark,
                "Saved colleges",
                "Revisit your personal shortlist.",
                "/dashboard",
              ],
            ].map(([Icon, title, desc, url]) => (
              <Link key={url} to={url}>
                <article>
                  <span className="symbol">
                    <Icon />
                  </span>
                  <ArrowRight className="float-right" />
                  <h3>{title}</h3>
                  <p>{desc}</p>
                </article>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
function Method() {
  return (
    <div className="stack">
      <h3>How to read your matches</h3>
      <p>
        We compare your rank with the previous year’s closing rank for the same
        exam, category, gender, locality and round. A lower rank is better.
      </p>
      <p>
        <b>Safe</b> means your rank is at most 80% of the closing rank.{" "}
        <b>Moderate</b> covers higher ranks up to the cutoff. <b>Ambitious</b>{" "}
        means your rank exceeds the cutoff.
      </p>
      <p>
        These labels describe historical differences only. They do not measure
        admission probability or confirm eligibility. Verify counselling rules
        and fees with the official authority.
      </p>
    </div>
  );
}
function Pager({ page, count, change }) {
  return (
    count > 12 && (
      <div className="flex gap-4 items-center">
        <button disabled={page === 1} onClick={() => change(page - 1)}>
          Previous
        </button>
        {page} / {Math.ceil(count / 12)}
        <button disabled={page * 12 >= count} onClick={() => change(page + 1)}>
          Next
        </button>
      </div>
    )
  );
}
function Predict() {
  const { data, error } = useContext(Context),
    initial = useLocation().state || {};
  const [result, set] = useState(null),
    [busy, loading] = useState(false),
    [failure, fail] = useState("");
  async function submit(criteria, page = 1) {
    loading(true);
    fail("");
    set(null);
    try {
      const response = await api("predict/?page=" + page, "POST", criteria);
      set({ ...response, criteria, page });
      requestAnimationFrame(() =>
        document.getElementById("results")?.scrollIntoView(),
      );
    } catch (e) {
      fail(e.message);
    } finally {
      loading(false);
    }
  }
  return (
    <Page title="College predictor">
      {!data ? (
        <Wait error={error} />
      ) : !data.exam.length ? (
        <p>No exams available.</p>
      ) : (
        <>
          <article className="stack">
            {data.demo && (
              <div>
                <Demo /> Fictional examples only. Available cutoff years —{" "}
                {data.years.join(", ")}.
              </div>
            )}
            <form
              className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5"
              onChange={() => set(null)}
              onSubmit={(e) => {
                e.preventDefault();
                submit(formData(e));
              }}
            >
              <Basics initial={initial} />
              {Object.entries({
                category: "Category",
                gender: "Gender",
                locality: "Local status",
                round: "Counselling round",
                district: "District",
                branch: "Branch",
              }).map(([name, label]) => (
                <Field
                  key={name}
                  {...{ name, label }}
                  initial={
                    initial[name] ??
                    (name === "category" && data.category.includes("OC")
                      ? "OC"
                      : undefined)
                  }
                  optional={["district", "branch"].includes(name)}
                />
              ))}
              <Field
                name="max_fee"
                label="Max annual fee (₹)"
                initial={initial.max_fee}
                min="0"
                placeholder="No limit"
                optional
              />
              <button className="btn self-end" disabled={busy}>
                <Target />
                {busy ? "Checking…" : "Show matches"}
              </button>
            </form>
            <small>Setting a budget excludes colleges with unknown fees.</small>
            {failure && <Wait error={failure} />}
          </article>
          {result && (
            <div id="results" className="stack">
              <h2>
                {result.count} matches using {result.year} cutoffs
              </h2>
              {!result.count && (
                <p>
                  No matching cutoff data. Check the year and preferences or
                  widen your filters.
                </p>
              )}
              <p>
                {result.missing} records with missing closing ranks excluded.
                Admission is not guaranteed.
              </p>
              {result.results.map((c) => (
                <article className="stack" key={c.id}>
                  <div className="flex flex-wrap gap-3 justify-between">
                    <Link to={"/colleges/" + c.college_id}>
                      <h3>
                        {c.college} · {c.code}
                      </h3>
                    </Link>
                    <span className={"badge " + c.chance}>{c.chance}</span>
                  </div>
                  <p>
                    {c.city}, {c.district} · {c.affiliation}
                  </p>
                  <strong>{c.branch}</strong>
                  <p>
                    Closing rank {c.closing_rank} · Annual fee {money(c.fee)}
                  </p>
                  <small>
                    {c.demo ? "DEMO · " : ""}
                    {c.year} · {c.source}{" "}
                    {c.fee_source && c.fee_source !== c.source
                      ? " · Fee source " + c.fee_source
                      : ""}
                  </small>
                </article>
              ))}
              <Pager {...result} change={(n) => submit(result.criteria, n)} />
            </div>
          )}
          <Method />
        </>
      )}
    </Page>
  );
}
function Campus({ c, full = false, saved = false, removed }) {
  const { compare, setCompare, logged } = useContext(Context),
    go = useNavigate();
  const [marked, mark] = useState(saved || c.is_saved),
    [err, fail] = useState("");
  const chosen = compare.includes(c.id);
  async function save() {
    if (!logged) return go("/login");
    try {
      await api("saved/" + c.id + "/", marked ? "DELETE" : "PUT");
      mark(!marked);
      if (marked) removed?.();
    } catch (e) {
      fail(e.message);
    }
  }
  return (
    <article className="stack">
      {c.demo && <Demo />}
      <small>
        {c.code} · {c.affiliation}
      </small>
      <Link to={"/colleges/" + c.id}>
        <h3>{c.name}</h3>
      </Link>
      <p className="flex gap-2">
        <MapPin size={18} />
        {c.city}, {c.district}
      </p>
      {c.offerings.map((o) => (
        <div key={o.id}>
          <b>{o.branch}</b>
          {!o.fees.length && <p>Fee unavailable</p>}
          {o.fees.slice(0, full ? undefined : 1).map((f) => (
            <p key={f.year}>
              {money(f.amount)} / year · {f.year}
              {full && " · " + f.source}
            </p>
          ))}
        </div>
      ))}
      <div className="flex gap-4 flex-wrap">
        <button onClick={save}>
          <Bookmark size={16} fill={marked ? "currentColor" : "none"} />
          {marked ? "Remove" : "Save"}
        </button>
        <button
          disabled={!chosen && compare.length === 3}
          onClick={() =>
            setCompare(
              chosen ? compare.filter((id) => id !== c.id) : [...compare, c.id],
            )
          }
        >
          {chosen ? "Remove from comparison" : "+ Compare"}
        </button>
      </div>
      {err && <Wait error={err} />}
    </article>
  );
}
function Catalog({ saved = false }) {
  const { data, error } = useContext(Context);
  const [query, filter] = useState(""),
    [page, change] = useState(1),
    [rev, bump] = useState(0);
  const rows = useData(
    (saved ? "saved" : "colleges") +
      "/?page=" +
      page +
      "&rev=" +
      rev +
      "&" +
      query,
  );
  return (
    <Page title={saved ? "Saved colleges" : "Explore colleges"}>
      {!saved && data && (
        <form
          className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4"
          onSubmit={(e) => e.preventDefault()}
          onChange={(e) => {
            filter(new URLSearchParams(formData(e)).toString());
            change(1);
          }}
        >
          <Field
            label="Search"
            name="search"
            type="search"
            placeholder="Name, city or code"
            icon={Search}
            optional
          />
          {["district", "exam", "branch"].map((name) => (
            <Field
              key={name}
              name={name}
              label={name[0].toUpperCase() + name.slice(1)}
              optional
            />
          ))}
        </form>
      )}
      {!rows.data ? (
        <Wait error={error || rows.error} />
      ) : (
        <>
          {!rows.data.count && (
            <p>
              {saved
                ? "No saved colleges yet."
                : "No colleges match these filters."}
            </p>
          )}
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
            {rows.data.results.map((c) => (
              <Campus
                key={c.id}
                c={c}
                saved={saved}
                removed={() => {
                  change(1);
                  bump(rev + 1);
                }}
              />
            ))}
          </div>
          <Pager page={page} count={rows.data.count} change={change} />
        </>
      )}
    </Page>
  );
}
function Detail() {
  const { id } = useParams(),
    [page, change] = useState(1);
  const college = useData("colleges/" + id + "/"),
    rows = useData("cutoffs/?college=" + id + "&page=" + page);
  return (
    <Page title="College details">
      {college.data ? (
        <Campus c={college.data} full />
      ) : (
        <Wait error={college.error} />
      )}
      <h2>Historical cutoffs</h2>
      {!rows.data ? (
        <Wait error={rows.error} />
      ) : (
        <>
          {!rows.data.count && <p>No cutoffs available.</p>}
          {rows.data.results.map((r) => (
            <article key={r.id}>
              <b>
                {r.branch} · {r.closing_rank ?? "Rank missing"}
              </b>
              <p>
                {[
                  r.exam,
                  r.year,
                  r.round,
                  r.category,
                  r.gender,
                  r.locality,
                  r.source,
                ].join(" · ")}
              </p>
            </article>
          ))}
          <Pager page={page} change={change} count={rows.data.count} />
        </>
      )}
    </Page>
  );
}
function Compare() {
  const { compare, setCompare } = useContext(Context);
  const rows = useData(
    compare.length >= 2 ? "compare/?id=" + compare.join("&id=") : null,
  );
  return (
    <Page title="Compare colleges">
      <Link to="/colleges">
        Select two or three colleges in Explore colleges →
      </Link>
      {compare.length > 0 && (
        <button onClick={() => setCompare([])}>
          Clear selection ({compare.length})
        </button>
      )}
      {compare.length >= 2 &&
        (rows.data ? (
          <div className="flex overflow-x-auto gap-4">
            {rows.data.map((c) => (
              <div className="min-w-72 flex-1" key={c.id}>
                <Campus c={c} full />
              </div>
            ))}
          </div>
        ) : (
          <Wait error={rows.error} />
        ))}
    </Page>
  );
}
function Past() {
  const [page, change] = useState(1),
    { data, error } = useData("history/?page=" + page);
  return !data ? (
    <Wait error={error} />
  ) : (
    <>
      {!data.count && <p>No previous predictions.</p>}
      {data.results.map((r) => (
        <article key={r.id}>
          <small>{new Date(r.created).toLocaleString()}</small>
          <h3>
            {r.criteria.exam} · Rank {r.criteria.rank} · {r.matches} matches
          </h3>
          <Link to="/predict" state={r.criteria}>
            Review inputs →
          </Link>
        </article>
      ))}
      <Pager {...{ page, change }} count={data.count} />
    </>
  );
}
function Dashboard() {
  const { data, error } = useData("me/"),
    [msg, set] = useState("");
  return (
    <>
      <Page title="Student dashboard">
        <Link to="/history">
          <History className="inline" /> Prediction history →
        </Link>
        {data ? (
          <article className="stack">
            <h3>{data.username}</h3>
            <form
              className="flex flex-wrap items-end gap-4"
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await api("me/", "PATCH", {
                    district: e.currentTarget.district.value,
                  });
                  set("Profile updated");
                } catch (e) {
                  set(e.message);
                }
              }}
            >
              <label>
                Home district
                <input name="district" defaultValue={data.district} />
              </label>
              <button className="btn">Update profile</button>
            </form>
            <p>{msg}</p>
          </article>
        ) : (
          <Wait error={error} />
        )}
      </Page>
      <Catalog saved />
    </>
  );
}
function Account({ type }) {
  const contact = type === "contact",
    register = type === "register",
    go = useNavigate();
  const [msg, set] = useState(""),
    [busy, loading] = useState(false);
  const title = contact ? "Contact us" : register ? "Create account" : "Log in";
  async function submit(e) {
    e.preventDefault();
    const body = formData(e),
      form = e.currentTarget;
    loading(true);
    set("");
    try {
      if (contact) {
        await api("contact/", "POST", body);
        form.reset();
        return set("Message received. Thank you!");
      }
      if (register) await api("register/", "POST", body);
      session(await api("login/", "POST", body));
      go("/dashboard");
    } catch (e) {
      set(e.message);
    } finally {
      loading(false);
    }
  }
  return (
    <div className="max-w-lg mx-auto">
      <Page title={title}>
        <article className="stack">
          <form className="stack" onSubmit={submit}>
            {contact ? (
              <>
                <label>
                  Email
                  <input name="email" type="email" required />
                </label>
                <label>
                  Message
                  <textarea name="message" required maxLength={2000} />
                </label>
              </>
            ) : (
              <>
                <label>
                  Username
                  <input required name="username" autoComplete="username" />
                </label>
                <label>
                  Password
                  <input
                    required
                    type="password"
                    name="password"
                    maxLength={128}
                    autoComplete={
                      register ? "new-password" : "current-password"
                    }
                  />
                </label>
              </>
            )}
            <button className="btn" disabled={busy}>
              {busy ? "Please wait…" : contact ? "Send message" : title}
            </button>
          </form>
          <p role="status">{msg}</p>
          {!contact && (
            <Link to={register ? "/login" : "/register"}>
              {register
                ? "Already registered? Log in"
                : "New here? Create account"}
            </Link>
          )}
        </article>
      </Page>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);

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
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  ArrowUpRight,
  CircleHelp,
  Users,
  SlidersHorizontal,
  ChevronRight,
  Scale,
  Check,
  BookMarked,
  Layers,
  ArrowLeft,
  Eye,
  EyeOff,
  Plus,
  Menu,
  X,
  ArrowRight,
  ChartNoAxesColumn,
  CalendarDays,
  BookOpen,
  Compass,
  Landmark,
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
import CollegeTabs, { Comparison, Source } from "./CollegeTabs";
import { collegeLocation, districtLabel } from "./districts";
import { api, useData, session, signedIn, logout } from "./api";
const Context = createContext();
const money = (n) =>
  n == null ? "Not Available" : "₹" + n.toLocaleString("en-IN");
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
      <span className="brandmark">
        <GraduationCap size={28} strokeWidth={2.1} />
      </span>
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
    function keydown(e) {
      if (e.key === "Escape") toggle(false);
    }
    window.addEventListener("keydown", keydown);
    return () => window.removeEventListener("keydown", keydown);
  }, []);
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
            aria-expanded={open}
            aria-controls="primary"
            onClick={() => toggle(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
          <nav
            id="primary"
            aria-label="Main navigation"
            onClick={(e) => {
              if (e.target.closest("a,button")) toggle(false);
            }}
            className={open ? "open" : ""}
          >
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
      {open && (
        <button
          className="scrim"
          aria-label="Close menu"
          onClick={() => toggle(false)}
        />
      )}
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
          <small>Past cutoffs are a guide. Admission is not guaranteed.</small>
          <Link to="/predict">Predict colleges</Link>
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
  const values =
    name === "district"
      ? [...data.district].sort((a, b) =>
          districtLabel(a).localeCompare(districtLabel(b)),
        )
      : data[name];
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
                <option key={v} value={v}>
                  {name === "district" ? districtLabel(v) : v}
                </option>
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
function Basics({ initial = {}, quick = false }) {
  const { data } = useContext(Context);
  return (
    <>
      {!quick && (
        <Field
          name="exam"
          label="Entrance exam"
          icon={BookOpen}
          initial={initial.exam || data.exam.find((x) => x.startsWith("TG"))}
        />
      )}
      <Field
        name="rank"
        label="Your rank"
        icon={ChartNoAxesColumn}
        inputMode="numeric"
        placeholder="Enter your rank"
        initial={initial.rank}
      />
      {quick && (
        <Field
          name="category"
          label="Category"
          icon={Users}
          initial={data.category.includes("OC") ? "OC" : undefined}
        />
      )}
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
  const { data, error, logged } = useContext(Context),
    go = useNavigate();
  const [chosen, choose] = useState("");
  const exams = [...(data?.exam || [])].sort((a, b) => b.localeCompare(a));
  const exam = chosen || exams[0];
  const catalog = useData("colleges/?page=1");
  return (
    <>
      <section className="hero">
        <div className="wrap">
          <div className="eyebrow">
            <span /> TG & AP EAPCET
          </div>
          <h1>
            Your rank.
            <br />
            Your next{" "}
            <em>
              campus.
              <svg
                viewBox="0 0 260 17"
                preserveAspectRatio="none"
                aria-hidden="true"
              >
                <path
                  d="M2 13Q91 -5 222 4Q239 5 258 10Q138 2 12 17Z"
                  fill="#f6b732"
                />
              </svg>
            </em>
          </h1>
          <p>
            Find colleges that match your rank, check branch-wise cutoffs and
            build your counselling shortlist.
          </p>
          <div className="heroLinks">
            <Link to="/colleges">
              <Landmark size={18} />
              Explore colleges
              <ArrowUpRight size={16} />
            </Link>
            <a href="#guide">
              <CircleHelp size={18} />
              How it works
            </a>
          </div>
        </div>
      </section>
      <div className="wrap">
        <article className="quick">
          <div className="quickHead">
            <h2>
              <span className="symbol">
                <Compass />
              </span>
              College Predictor
            </h2>
            {exam && (
              <div className="switch" role="group" aria-label="Entrance exam">
                {exams.map((x) => (
                  <button
                    key={x}
                    aria-pressed={exam === x}
                    onClick={() => choose(x)}
                  >
                    {x}
                  </button>
                ))}
              </div>
            )}
          </div>
          {!data ? (
            <Wait error={error} />
          ) : exam ? (
            <form
              className="quickform"
              onSubmit={(e) => {
                e.preventDefault();
                go("/predict", { state: { ...formData(e), exam } });
              }}
            >
              <Basics quick />
              <button className="btn">
                Predict colleges <ArrowRight size={19} />
              </button>
            </form>
          ) : (
            <p>No exams available yet.</p>
          )}
          <div className="quickNote">
            <small>
              <ShieldCheck size={16} />
              Based on past closing ranks. Admission is not guaranteed.
            </small>
            {data?.demo ? (
              <Demo />
            ) : (
              <Link to="/predict" state={{ exam }}>
                <SlidersHorizontal size={15} />
                All filters
              </Link>
            )}
          </div>
        </article>
        <section className="tools">
          <div className="sectionTitle">
            <h2>Plan your counselling</h2>
            {catalog.data && (
              <Link to="/colleges">
                View all {catalog.data.count} colleges <ArrowRight size={16} />
              </Link>
            )}
          </div>
          <div className="grid md:grid-cols-3 gap-5">
            {[
              [
                Landmark,
                "Explore colleges",
                "Browse by district, exam and branch.",
                "/colleges",
              ],
              [
                Scale,
                "Compare colleges",
                "Compare up to four colleges side by side.",
                "/compare",
              ],
              [
                BookMarked,
                "Your shortlist",
                logged
                  ? "Revisit colleges you saved."
                  : "Sign in to keep your favourites together.",
                "/dashboard",
              ],
            ].map(([Icon, title, desc, url]) => (
              <Link key={url} to={url}>
                <article>
                  <span className="symbol">
                    <Icon size={25} />
                  </span>
                  <ArrowUpRight size={21} className="float-right" />
                  <h3>{title}</h3>
                  <p>{desc}</p>
                </article>
              </Link>
            ))}
          </div>
        </section>
        <section id="guide">
          <div>
            <div className="eyebrow">How it works</div>
            <h2>From rank to shortlist</h2>
            <Link to="/predict" className="btn">
              Start a prediction <ArrowRight size={17} />
            </Link>
          </div>
          <div>
            {[
              [
                "Enter your rank",
                "Choose your exam, year and category. Use the rank on your scorecard.",
              ],
              [
                "Set your preferences",
                "Select gender, counselling round and local status. Narrow your search by branch or district.",
              ],
              [
                "Review your matches",
                "Compare your rank with last year’s closing ranks. Save colleges you want to revisit.",
              ],
            ].map(([heading, desc], i) => (
              <div key={heading} className="step">
                <b>0{i + 1}</b>
                <div>
                  <h3>{heading}</h3>
                  <p>{desc}</p>
                </div>
              </div>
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
        exam, category, gender, locality and round. “Unspecified” means the
        source does not separate local and non-local ranks. A lower rank is
        better.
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
      <div className="pager flex gap-4 items-center">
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
function RankSort({ order, onChange, compact = false }) {
  const Icon =
    order === "asc" ? ArrowUp : order === "desc" ? ArrowDown : ArrowUpDown;
  const label =
    order === "asc"
      ? "Sort closing rank highest to lowest"
      : "Sort closing rank lowest to highest";
  return (
    <button
      type="button"
      className="rankSort"
      aria-label={label}
      title={label}
      onClick={() => onChange(order === "asc" ? "desc" : "asc")}
    >
      Closing rank <Icon size={16} />
      {!compact && order && (
        <span>{order === "asc" ? "Lowest first" : "Highest first"}</span>
      )}
    </button>
  );
}
function Predict() {
  const { data, error } = useContext(Context),
    initial = useLocation().state || {};
  const [result, set] = useState(null),
    [busy, loading] = useState(false),
    [failure, fail] = useState("");
  async function submit(criteria, page = 1, order = "") {
    loading(true);
    fail("");
    set(null);
    try {
      const params = new URLSearchParams({ page });
      if (order) params.set("rank_order", order);
      const response = await api("predict/?" + params, "POST", criteria);
      set({ ...response, criteria, page, order });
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
          <article className="stack prediction">
            <h2>
              <span className="symbol">
                <Target />
              </span>{" "}
              Exam details
            </h2>
            {data.demo && (
              <div>
                <Demo /> Rows marked DEMO are fictional. Available cutoff years
                — {data.years.join(", ")}.
              </div>
            )}
            {data.locality.includes("Unspecified") && (
              <p className="notice">
                For TG EAPCET 2025 Final Phase, choose Unspecified for local
                status and leave the fee limit blank. The statement has no
                locality split or fees.
              </p>
            )}
            <form
              className="predictgrid"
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
                    (name === "locality" &&
                    data.round[0] === "Final Phase" &&
                    data.locality.includes("Unspecified")
                      ? "Unspecified"
                      : name === "category" && data.category.includes("OC")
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
              <button className="btn self-end submitMatch" disabled={busy}>
                <Target />
                {busy ? "Checking…" : "Show matches"}
              </button>
              <label className="ambitiousToggle">
                <input
                  type="checkbox"
                  name="include_ambitious"
                  value="true"
                  defaultChecked={!!initial.include_ambitious}
                />
                Include ambitious options with closing ranks below my rank
              </label>
            </form>
            <small>Setting a budget excludes colleges with unknown fees.</small>
            {failure && <Wait error={failure} />}
          </article>
          {result && (
            <div id="results" className="stack">
              <div className="eyebrow">
                {result.criteria.exam} · Rank{" "}
                {Number(result.criteria.rank).toLocaleString("en-IN")} ·{" "}
                {result.criteria.category} · {result.criteria.gender}
              </div>
              <div className="rankToolbar">
                <h2>
                  {result.count} programme matches using {result.year} cutoffs
                </h2>
                {result.count > 1 && (
                  <RankSort
                    order={result.order || "asc"}
                    onChange={(next) => submit(result.criteria, 1, next)}
                  />
                )}
              </div>
              {!result.criteria.include_ambitious && (
                <p className="notice">
                  Showing closing ranks of{" "}
                  {Number(result.criteria.rank).toLocaleString("en-IN")} and
                  above{result.order !== "desc" ? ", closest first" : ""}.
                </p>
              )}
              {!result.count && (
                <p>
                  No matching cutoff data. Check the year and preferences or
                  widen your filters.
                </p>
              )}
              <p>
                {result.missing > 0 &&
                  result.missing + " missing ranks excluded. "}
                Admission is not guaranteed.
              </p>
              {result.criteria.category === "SC" && (
                <p className="notice">
                  SC combines the available subgroup ranks for each programme.
                  The chance label uses the lowest closing rank in the range.
                  Your subgroup’s cutoff may differ.
                </p>
              )}
              {result.results.map((c) => (
                <article className="match" key={c.id}>
                  <div className="matchTitle">
                    <span className="code">{c.code}</span>
                    <span className={"badge " + c.chance}>{c.chance}</span>
                  </div>
                  <div>
                    <Link to={"/colleges/" + c.college_id}>
                      <h3>
                        {displayName(c.college)}{" "}
                        <ArrowUpRight size={18} className="inline" />
                      </h3>
                    </Link>
                    <p>
                      {collegeLocation(displayName(c.city), c.district)} ·{" "}
                      {c.affiliation}
                    </p>
                    <strong>{displayName(c.branch)}</strong>
                  </div>
                  <div className="numbers">
                    <div>
                      <small>Closing rank</small>
                      <b>{closingRank(c)}</b>
                    </div>
                    <div>
                      <small>Annual tuition · {c.year}</small>
                      <b>{c.fee == null ? "Not Available" : money(c.fee)}</b>
                    </div>
                  </div>
                  <small className="source">
                    {c.demo ? "DEMO · " : ""}
                    {c.year} · <Source url={c.source} date={c.verified_on} />{" "}
                    {c.fee_source && c.fee_source !== c.source ? (
                      <Source url={c.fee_source} />
                    ) : (
                      ""
                    )}
                  </small>
                </article>
              ))}
              <Pager
                {...result}
                change={(n) => submit(result.criteria, n, result.order)}
              />
            </div>
          )}
          <details className="method">
            <summary>How are matches classified?</summary>
            <Method />
          </details>
        </>
      )}
    </Page>
  );
}
function closingRank(row) {
  const low = row.closing_rank,
    high = row.closing_rank_max;
  if (low == null) return "N/A";
  return (
    low.toLocaleString("en-IN") +
    (high != null && high !== low ? " – " + high.toLocaleString("en-IN") : "")
  );
}
function displayName(value) {
  return value
    .replace(/\b(OF|AND|FOR|IN|THE|AT)\b/g, (w) => w.toLowerCase())
    .replace(/\bSCI\b/g, "Sci")
    .replace(/\b[A-Z]{4,}\b/g, (word) =>
      /^(?:JNTU|JNTUH|CBIT|VNR|IIIT|GNIT|SNIST|CVRH|MGIT|IIT|JNTUK|KITS|CVSR|MVSR|VJIT|VBIT|MLRIT|CMR|JNTUA|BVRIT|GITAM|MREC|IARE|GRIET|SRIT|KMIT|OUCE|CVR)$/.test(
        word,
      )
        ? word
        : word[0] + word.slice(1).toLowerCase(),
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
    <article className={"campus stack" + (full ? " full" : "")}>
      <div className="campusHead">
        <div className="seal">
          <Landmark size={22} />
        </div>
        <b>{c.code}</b>
        {c.demo && <Demo />}
        <button
          className="save"
          onClick={save}
          aria-label={marked ? "Remove from saved colleges" : "Save college"}
          title={marked ? "Remove from saved colleges" : "Save college"}
          aria-pressed={marked}
        >
          <Bookmark size={19} fill={marked ? "currentColor" : "none"} />
        </button>
      </div>
      <Link to={"/colleges/" + c.id}>
        <h3>{displayName(c.name)}</h3>
      </Link>
      <p className="place">
        <MapPin size={16} />
        {collegeLocation(displayName(c.city), c.district)}
      </p>
      <p className="place">
        <GraduationCap size={17} />
        {c.affiliation}
      </p>
      <div className="branches">
        <Layers size={16} />
        {c.offerings.length
          ? c.offerings.length +
            " " +
            (c.offerings.length === 1 ? "branch" : "branches")
          : "Branch details pending"}
      </div>
      <div className="actions">
        <button
          disabled={!chosen && compare.length === 4}
          onClick={() =>
            setCompare(
              chosen ? compare.filter((id) => id !== c.id) : [...compare, c.id],
            )
          }
        >
          {chosen ? (
            <>
              <Check size={16} />
              Added
            </>
          ) : (
            <>
              <Plus size={16} /> Compare
            </>
          )}
        </button>
        {full ? (
          <Link to="/compare">
            Compare list <ChevronRight size={15} />
          </Link>
        ) : (
          <Link to={"/colleges/" + c.id}>
            View details <ChevronRight size={15} />
          </Link>
        )}
      </div>
      {err && <Wait error={err} />}
    </article>
  );
}
function Catalog({ saved = false }) {
  const { data, error, compare } = useContext(Context);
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
          className="catalogFilters grid sm:grid-cols-2 lg:grid-cols-4 gap-4"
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
          <div className="summary">
            <strong>{rows.data.count} colleges</strong>
            {query && (
              <button
                onClick={() => {
                  document.querySelector(".catalogFilters")?.reset();
                  filter("");
                  change(1);
                }}
              >
                Clear filters <X size={15} />
              </button>
            )}
            <Link to="/compare">
              <Scale size={17} /> Compare ({compare.length}/4)
            </Link>
          </div>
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
  const { data } = useContext(Context);
  const { id } = useParams();
  const college = useData("colleges/" + id + "/");
  return (
    <Page title="College details">
      <Link className="inlineLink" to="/colleges">
        <ArrowLeft size={16} /> Back to colleges
      </Link>
      {college.data ? (
        <Campus c={college.data} full />
      ) : (
        <Wait error={college.error} />
      )}
      {college.data && (
        <CollegeTabs key={id} c={college.data} options={data}>
          <HistoricalCutoffs college={college.data} />
        </CollegeTabs>
      )}
    </Page>
  );
}

function HistoricalCutoffs({ college }) {
  const [order, setOrder] = useState("");
  function sort(next) {
    setOrder(next);
    change(1);
  }
  const [page, change] = useState(1);
  const [branch, setBranch] = useState("");
  const [gender, setGender] = useState("");
  const { data } = useContext(Context);
  const params = new URLSearchParams({ college: college.id, page });
  if (branch) params.set("branch", branch);
  if (gender) params.set("gender", gender);
  if (order) params.set("rank_order", order);
  const rows = useData("cutoffs/?" + params);
  const branches = college.offerings
    .map((o) => o.branch)
    .sort((a, b) => a.localeCompare(b));
  function update(nextBranch, nextGender) {
    setBranch(nextBranch);
    setGender(nextGender);
    change(1);
  }
  return (
    <section className="stack cutoffSection" aria-labelledby="cutoff-title">
      <div className="cutoffTitle">
        <h2 id="cutoff-title">Historical cutoffs</h2>
        {(branch || gender) && (
          <button onClick={() => update("", "")}>
            <X size={15} />
            Clear filters
          </button>
        )}
      </div>
      <div className="cutoffFilters">
        <label>
          Branch
          <span className="field hasIcon">
            <BookOpen size={18} />
            <select
              value={branch}
              onChange={(e) => update(e.target.value, gender)}
              aria-controls="rank-list"
            >
              <option value="">All branches</option>
              {branches.map((b) => (
                <option key={b} value={b}>
                  {displayName(b)}
                </option>
              ))}
            </select>
            <ChevronDown size={16} />
          </span>
        </label>
        <fieldset>
          <legend>Gender</legend>
          <div className="switch">
            {["", ...(data?.gender ?? ["Female", "Male"])].map((g) => (
              <button
                key={g}
                aria-pressed={gender === g}
                aria-controls="rank-list"
                onClick={() => update(branch, g)}
              >
                {g || "All"}
              </button>
            ))}
          </div>
        </fieldset>
      </div>
      <div className="mobileRankSort">
        <RankSort order={order} onChange={sort} />
      </div>
      <div
        id="rank-list"
        className="stack"
        aria-busy={!rows.data && !rows.error}
      >
        {!rows.data ? (
          <Wait error={rows.error} />
        ) : (
          <>
            <div role="status" className="rankCount">
              {rows.data.count
                ? rows.data.count +
                  " cutoff " +
                  (rows.data.count === 1 ? "record" : "records")
                : "No cutoffs available for this selection."}
            </div>
            {!!rows.data.count && (
              <>
                <small>
                  SC shows the lowest and highest available subgroup closing
                  ranks for the same branch and gender.
                </small>
                <div
                  className="ranksTable"
                  role="region"
                  aria-label="Historical closing ranks"
                  tabIndex={0}
                >
                  <table>
                    <thead>
                      <tr>
                        {[
                          "Branch",
                          "Category",
                          "Gender",
                          "Closing rank",
                          "Exam & source",
                        ].map((h) =>
                          h === "Closing rank" ? (
                            <th
                              key={h}
                              aria-sort={
                                order === "asc"
                                  ? "ascending"
                                  : order === "desc"
                                    ? "descending"
                                    : "none"
                              }
                            >
                              <RankSort compact order={order} onChange={sort} />
                            </th>
                          ) : (
                            <th key={h}>{h}</th>
                          ),
                        )}
                      </tr>
                    </thead>
                    <tbody>
                      {rows.data.results.map((r) => (
                        <tr key={r.id}>
                          <td>{displayName(r.branch)}</td>
                          <td>
                            <b>{r.category}</b>
                          </td>
                          <td>{r.gender}</td>
                          <td>
                            <strong>{closingRank(r)}</strong>
                          </td>
                          <td>
                            <details>
                              <summary>
                                {r.exam} · {r.year} · {r.round}
                              </summary>
                              <small>
                                Local status — {r.locality}
                                <br />
                                <Source url={r.source} date={r.verified_on} />
                              </small>
                            </details>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
            <Pager page={page} change={change} count={rows.data.count} />
          </>
        )}
      </div>
    </section>
  );
}
function Compare() {
  const { compare, setCompare } = useContext(Context);
  const rows = useData(
    compare.length >= 2 ? "compare/?id=" + compare.join("&id=") : null,
  );
  return (
    <Page title="Compare colleges">
      {!compare.length && (
        <article className="empty">
          <Scale size={42} />
          <h2>Start a comparison</h2>
          <p>Choose Compare on any college card to add it here.</p>
        </article>
      )}
      <Link to="/colleges">
        Select two to four colleges in Explore colleges →
      </Link>
      {compare.length > 0 && (
        <button onClick={() => setCompare([])}>
          Clear selection ({compare.length})
        </button>
      )}
      {compare.length >= 2 &&
        (rows.data ? (
          <>
            <Comparison colleges={rows.data} />
            <div className="flex overflow-x-auto gap-4">
              {rows.data.map((c) => (
                <div className="min-w-72 flex-1" key={c.id}>
                  <Campus c={c} />
                </div>
              ))}
            </div>
          </>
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
  const [reveal, show] = useState(false);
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
    <div className="authShell">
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
                  <span className="password">
                    <input
                      required
                      type={reveal ? "text" : "password"}
                      name="password"
                      maxLength={128}
                      autoComplete={
                        register ? "new-password" : "current-password"
                      }
                    />
                    <button
                      type="button"
                      aria-label={reveal ? "Hide password" : "Show password"}
                      onClick={() => show(!reveal)}
                    >
                      {reveal ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </span>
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

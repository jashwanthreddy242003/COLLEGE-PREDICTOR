import React, { useState } from "react";
import {
  ExternalLink,
  MapPin,
  Download,
  CheckCircle2,
  MinusCircle,
  HelpCircle,
} from "lucide-react";
import { useData } from "./api";
import "./research.css";
const na = "Not Available";
const number = (v) => Number(v).toLocaleString("en-IN");
const money = (v) => (v == null ? na : "₹" + number(v));
const ay = (y) => y + "–" + String(Number(y) + 1).slice(-2);
const link = (u) => /^https?:\/\//i.test(u);
const byYear = (a, b) => Number(b.year) - Number(a.year);
export function Source({ url, date }) {
  return link(url) ? (
    <a className="refLink" href={url} target="_blank" rel="noreferrer">
      Source {date && "· " + date} <ExternalLink size={12} />
    </a>
  ) : (
    <span>{url || na}</span>
  );
}
function Select({ label, value, set, items }) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => set(e.target.value)}>
        {items.map((v) => (
          <option key={v} value={v}>
            {v}
          </option>
        ))}
      </select>
    </label>
  );
}
function Bars({ rows, title }) {
  const max = Math.max(1, ...rows.map((r) => r.high || r.value));
  return (
    <div className="rpBars">
      <h3>{title}</h3>
      {!rows.length && <p>{na}</p>}
      {rows.map((r, i) => (
        <details key={i}>
          <summary>
            <span>{r.label}</span>
            <span className="rpRail">
              <i style={{ width: (100 * (r.high || r.value)) / max + "%" }} />
            </span>
            <b>{r.text}</b>
          </summary>
          <Source url={r.source} date={r.verified_on} />
        </details>
      ))}
    </div>
  );
}
function RankGraph({ c, options }) {
  const branches = c.offerings.map((o) => o.branch).sort();
  const [branch, b] = useState(
      branches.find(
        (x) => x.toUpperCase() === "COMPUTER SCIENCE AND ENGINEERING",
      ) || branches[0],
    ),
    [gender, g] = useState(
      c.facts.some((x) => x.value === "Women only") ? "Female" : "Male",
    ),
    [category, k] = useState(
      options.category.includes("OC") ? "OC" : options.category[0],
    );
  const { data, error } = useData(
    "cutoffs/?" +
      new URLSearchParams({ college: c.id, branch, gender, category }),
  );
  const order = ["First Phase", "Second Phase", "Final Phase", "Special Phase"];
  const rows = (data?.results || [])
    .filter((x) => x.closing_rank != null)
    .sort(
      (a, b) =>
        a.year - b.year || order.indexOf(a.round) - order.indexOf(b.round),
    )
    .map((r) => ({
      ...r,
      label: r.year + " · " + r.round,
      value: r.closing_rank,
      high: r.closing_rank_max,
      text:
        number(r.closing_rank) +
        (r.closing_rank_max > r.closing_rank
          ? " – " + number(r.closing_rank_max)
          : ""),
    }));
  return (
    <>
      <div className="rpControls">
        <Select label="Chart branch" value={branch} items={branches} set={b} />
        <Select
          label="Category"
          value={category}
          items={options.category}
          set={k}
        />
        <Select label="Gender" value={gender} items={options.gender} set={g} />
      </div>
      {data ? (
        <Bars title="Closing ranks by round" rows={rows} />
      ) : (
        <p>{error ? "Could not load ranks" : "Loading…"}</p>
      )}
      <small>
        Lower ranks are more competitive. Select a bar for its source. SC bars
        show the upper end of the range. Earlier EWS columns with different
        eligibility rules are omitted.
      </small>
    </>
  );
}
function Placements({ facts }) {
  const metrics = [
    "Median salary",
    "Students placed",
    "Average salary",
    "Domestic highest",
    "International highest",
    "Placement percentage",
  ];
  const [metric, set] = useState(metrics[0]),
    [branch, change] = useState("All branches");
  const rows = facts
    .filter(
      (f) =>
        f.field === metric &&
        (f.branch || "All branches") === branch &&
        f.status === "verified" &&
        Number.isFinite(Number(f.value)),
    )
    .sort((a, b) => a.year - b.year)
    .map((f) => ({
      ...f,
      label: ay(f.year),
      text:
        metric === "Students placed"
          ? number(f.value)
          : metric === "Placement percentage"
            ? f.value + "%"
            : money(f.value),
    }));
  return (
    <>
      <div className="rpControls">
        <Select
          label="Placement metric"
          items={metrics}
          value={metric}
          set={set}
        />
        <Select
          label="Coverage"
          items={[
            "All branches",
            ...new Set(
              facts
                .filter((f) => metrics.includes(f.field) && f.branch)
                .map((f) => f.branch),
            ),
          ]}
          value={branch}
          set={change}
        />
      </div>
      <Bars rows={rows} title={metric} />
      <small>
        College-level NIRF figures cover four-year undergraduate programmes.
        Select a bar for its source.
      </small>
    </>
  );
}
function Tuition({ colleges }) {
  const years = [
    ...new Set(
      colleges.flatMap((c) =>
        c.offerings.flatMap((o) => o.fees.map((f) => f.year)),
      ),
    ),
  ].sort((a, b) => b - a);
  const names = [
    ...new Set(colleges.flatMap((c) => c.offerings.map((o) => o.branch))),
  ].sort();
  const [year, y] = useState(
      years.find((v) => v <= new Date().getFullYear()) || years[0],
    ),
    [branch, b] = useState(
      names.find(
        (n) => n.toUpperCase() === "COMPUTER SCIENCE AND ENGINEERING",
      ) || names[0],
    ),
    [extras, e] = useState("");
  const fee = (o) => o?.fees.find((f) => f.year === Number(year));
  return (
    <>
      <div className="rpControls">
        <Select label="Branch" items={names} value={branch} set={b} />
        {!!years.length && (
          <Select
            label="Academic start year"
            items={years}
            value={year}
            set={y}
          />
        )}
        <label>
          Other annual costs (₹)
          <input
            type="number"
            min="0"
            placeholder="Optional"
            value={extras}
            onChange={(v) => e(v.target.value)}
          />
        </label>
      </div>
      <div className="rpGrid">
        {colleges.map((c) => {
          let f = fee(c.offerings.find((o) => o.branch === branch));
          return (
            <div className="rpTotal" key={c.code}>
              <small>{c.code} · Four-year estimate</small>
              <h2>
                {money(f && 4 * (f.amount + Math.max(0, Number(extras))))}
              </h2>
              <span>
                {money(f?.amount)} annual tuition {f && ay(f.year)}
              </span>
              {f && <Source url={f.source} date={f.verified_on} />}
            </div>
          );
        })}
      </div>
      <p>
        Estimate assumes the same tuition and entered costs each year. Published
        rates may change under later orders. Confirm the payable amount with the
        college.
      </p>
      <div className="rpScroll">
        <table>
          <thead>
            <tr>
              <th>Branch</th>
              {colleges.map((c) => (
                <th key={c.id}>
                  {c.code} · {year ? ay(year) : na}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {names.map((n) => (
              <tr key={n}>
                <td>{n}</td>
                {colleges.map((c) => {
                  const o = c.offerings.find((o) => o.branch === n),
                    f = fee(o);
                  return (
                    <td key={c.id}>
                      {o ? money(f?.amount) : "Not listed"}
                      {f && <Source url={f.source} date={f.verified_on} />}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
function Value({ f }) {
  let v = f.status === "absent" ? "Confirmed absent" : f.value;
  if (link(v))
    return (
      <a href={v} target="_blank" rel="noreferrer">
        {f.field === "Brochure" ? "Download brochure" : "Open " + f.field} ↗
      </a>
    );
  if (
    [
      "Annual tuition",
      "Median salary",
      "Average salary",
      "Domestic highest",
      "International highest",
    ].includes(f.field) &&
    Number.isFinite(Number(v))
  )
    v = money(v);
  return <b>{v}</b>;
}
function Grid({ c, fields, icons }) {
  return (
    <dl className="rpGrid">
      {fields.map((name) => {
        const entries = c.facts.filter((f) => f.field === name).sort(byYear);
        const Icon = !entries.length
          ? HelpCircle
          : entries[0].status === "absent"
            ? MinusCircle
            : CheckCircle2;
        return (
          <div key={name}>
            <dt>
              {icons && <Icon size={17} />}
              {name}
            </dt>
            {!entries.length ? (
              <dd>{na}</dd>
            ) : (
              entries.map((f, i) => (
                <dd key={i}>
                  <Value f={f} />
                  <small>
                    {[
                      f.branch,
                      f.year && (name === "NIRF" ? f.year : ay(f.year)),
                    ]
                      .filter(Boolean)
                      .join(" · ")}
                  </small>
                  <Source url={f.source} date={f.verified_on} />
                </dd>
              ))
            )}
          </div>
        );
      })}
    </dl>
  );
}
export function Comparison({ colleges }) {
  return (
    <section className="rpPanel">
      <h2>Compare course costs</h2>
      <Tuition colleges={colleges} />
      <div className="rpScroll">
        <table>
          <thead>
            <tr>
              <th>College details</th>
              {colleges.map((c) => (
                <th key={c.code}>{c.code}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {[
              "College type",
              "Affiliation",
              "Median salary",
              "Students placed",
              "NIRF",
              "NAAC grade",
              "Boys hostel",
              "Girls hostel",
            ].map((field) => (
              <tr key={field}>
                <td>{field}</td>
                {colleges.map((c) => {
                  const f = c.facts
                    .filter((x) => x.field === field && !x.branch)
                    .sort(byYear)[0];
                  return (
                    <td key={c.code}>
                      {f ? (
                        <>
                          <Value f={f} /> {f.year}
                          <Source url={f.source} date={f.verified_on} />
                        </>
                      ) : (
                        na
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
export default function CollegeTabs({ c, options, children }) {
  const [tab, set] = useState("Overview");
  const find = (name) =>
    c.facts
      .filter((x) => x.field === name && x.status === "verified")
      .sort(byYear)[0]?.value;
  const map =
    find("Map") ||
    "https://www.google.com/maps/search/?api=1&query=" +
      encodeURIComponent(
        c.name + ", " + (find("Address") || c.city) + ", Telangana",
      );
  return (
    <div className="rpResearch">
      <div className="rpActions">
        {find("Website") && (
          <a href={find("Website")} target="_blank" rel="noreferrer">
            <ExternalLink size={16} />
            Visit official website
          </a>
        )}
        <a href={map} target="_blank" rel="noreferrer">
          <MapPin size={16} />
          Search Google Maps
        </a>
        {find("Brochure") && (
          <a href={find("Brochure")} target="_blank" rel="noreferrer">
            <Download size={16} />
            Download brochure
          </a>
        )}
      </div>
      <div className="rpNav" role="group" aria-label="College sections">
        {Object.keys(c.sections).map((t) => (
          <button key={t} aria-pressed={tab === t} onClick={() => set(t)}>
            {t}
          </button>
        ))}
      </div>
      <section className="rpPanel">
        <h2>{tab}</h2>
        {tab === "Courses & Fees" && <Tuition colleges={[c]} />}
        {tab === "Cutoffs" && options && c.offerings.length > 0 && (
          <RankGraph c={c} options={options} />
        )}
        {tab === "Placements" && <Placements facts={c.facts} />}
        {tab === "Cutoffs" ? (
          <details>
            <summary>Source statements by year and round</summary>
            <Grid c={c} fields={c.sections[tab]} />
          </details>
        ) : (
          <Grid c={c} fields={c.sections[tab]} icons={tab === "Facilities"} />
        )}
        {tab === "Cutoffs" && children}
      </section>
    </div>
  );
}

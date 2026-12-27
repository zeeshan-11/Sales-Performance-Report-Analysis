import { useState, useMemo } from "react";
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, AreaChart, Area, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ComposedChart } from "recharts";

const DATA = {"monthly":[{"Month":"2022-01","Revenue":137245,"Profit":62250,"Orders":112,"Marketing":26418},{"Month":"2022-02","Revenue":137542,"Profit":62590,"Orders":91,"Marketing":21065},{"Month":"2022-03","Revenue":109299,"Profit":49875,"Orders":92,"Marketing":24300},{"Month":"2022-04","Revenue":169058,"Profit":78380,"Orders":99,"Marketing":28798},{"Month":"2022-05","Revenue":161998,"Profit":72228,"Orders":110,"Marketing":27805},{"Month":"2022-06","Revenue":120070,"Profit":54262,"Orders":98,"Marketing":25649},{"Month":"2022-07","Revenue":172095,"Profit":76819,"Orders":110,"Marketing":28409},{"Month":"2022-08","Revenue":172797,"Profit":77729,"Orders":95,"Marketing":25738},{"Month":"2022-09","Revenue":117809,"Profit":52644,"Orders":92,"Marketing":25870},{"Month":"2022-10","Revenue":157953,"Profit":71287,"Orders":95,"Marketing":33009},{"Month":"2022-11","Revenue":221057,"Profit":98595,"Orders":93,"Marketing":36036},{"Month":"2022-12","Revenue":214278,"Profit":95293,"Orders":109,"Marketing":43529},{"Month":"2023-01","Revenue":130350,"Profit":59044,"Orders":103,"Marketing":25170},{"Month":"2023-02","Revenue":158120,"Profit":71317,"Orders":101,"Marketing":23362},{"Month":"2023-03","Revenue":136709,"Profit":60308,"Orders":101,"Marketing":27812},{"Month":"2023-04","Revenue":146383,"Profit":66089,"Orders":103,"Marketing":26825},{"Month":"2023-05","Revenue":160048,"Profit":70197,"Orders":112,"Marketing":30414},{"Month":"2023-06","Revenue":178158,"Profit":79171,"Orders":96,"Marketing":24304},{"Month":"2023-07","Revenue":171814,"Profit":75672,"Orders":109,"Marketing":27097},{"Month":"2023-08","Revenue":184060,"Profit":83073,"Orders":96,"Marketing":26561},{"Month":"2023-09","Revenue":149935,"Profit":68844,"Orders":104,"Marketing":27198},{"Month":"2023-10","Revenue":192457,"Profit":89814,"Orders":111,"Marketing":37471},{"Month":"2023-11","Revenue":213893,"Profit":97205,"Orders":103,"Marketing":36386},{"Month":"2023-12","Revenue":218718,"Profit":98624,"Orders":113,"Marketing":41472},{"Month":"2024-01","Revenue":120544,"Profit":54145,"Orders":98,"Marketing":24827},{"Month":"2024-02","Revenue":136541,"Profit":61669,"Orders":95,"Marketing":23362},{"Month":"2024-03","Revenue":193898,"Profit":89690,"Orders":108,"Marketing":26175},{"Month":"2024-04","Revenue":185023,"Profit":83798,"Orders":107,"Marketing":27758},{"Month":"2024-05","Revenue":178005,"Profit":79507,"Orders":108,"Marketing":30355},{"Month":"2024-06","Revenue":247309,"Profit":106279,"Orders":112,"Marketing":28748},{"Month":"2024-07","Revenue":171217,"Profit":75989,"Orders":129,"Marketing":33091},{"Month":"2024-08","Revenue":209474,"Profit":93461,"Orders":120,"Marketing":32476},{"Month":"2024-09","Revenue":186370,"Profit":81383,"Orders":101,"Marketing":29115},{"Month":"2024-10","Revenue":201796,"Profit":92541,"Orders":109,"Marketing":32067},{"Month":"2024-11","Revenue":168368,"Profit":76355,"Orders":101,"Marketing":37163},{"Month":"2024-12","Revenue":287395,"Profit":126981,"Orders":102,"Marketing":39262},{"Month":"2025-01","Revenue":171186,"Profit":73548,"Orders":116,"Marketing":26571},{"Month":"2025-02","Revenue":156227,"Profit":70424,"Orders":113,"Marketing":25810},{"Month":"2025-03","Revenue":165136,"Profit":76600,"Orders":101,"Marketing":29917},{"Month":"2025-04","Revenue":178448,"Profit":79872,"Orders":97,"Marketing":26267},{"Month":"2025-05","Revenue":227245,"Profit":100246,"Orders":107,"Marketing":27656},{"Month":"2025-06","Revenue":165635,"Profit":75024,"Orders":103,"Marketing":25944},{"Month":"2025-07","Revenue":194939,"Profit":91505,"Orders":108,"Marketing":27510},{"Month":"2025-08","Revenue":179018,"Profit":77863,"Orders":111,"Marketing":29951},{"Month":"2025-09","Revenue":165731,"Profit":75450,"Orders":95,"Marketing":25838},{"Month":"2025-10","Revenue":223181,"Profit":99454,"Orders":108,"Marketing":36661},{"Month":"2025-11","Revenue":236237,"Profit":107455,"Orders":100,"Marketing":37998},{"Month":"2025-12","Revenue":279467,"Profit":129086,"Orders":103,"Marketing":39405}],
"products":[{"Product":"Laptop","Revenue":2988592,"Profit":1338139,"Units":2798},{"Product":"Smartphone","Revenue":2816039,"Profit":1277797,"Units":3666},{"Product":"Tablet","Revenue":988604,"Profit":441296,"Units":2009},{"Product":"Smartwatch","Revenue":798304,"Profit":355597,"Units":2395},{"Product":"Headphones","Revenue":515931,"Profit":230629,"Units":3102},{"Product":"Monitor","Revenue":295816,"Profit":134225,"Units":757},{"Product":"Keyboard","Revenue":102883,"Profit":47489,"Units":1222},{"Product":"Charger","Revenue":54070,"Profit":24469,"Units":1752}],
"segments":[{"Customer_Segment":"Business","Revenue":2459824,"Profit":1118322,"Orders":1471},{"Customer_Segment":"Consumer","Revenue":4829888,"Profit":2166255,"Orders":2781},{"Customer_Segment":"Enterprise","Revenue":1270528,"Profit":565063,"Orders":748}],
"channels":[{"Channel":"Online","Revenue":4360110,"Marketing":711594,"Orders":2496},{"Channel":"Retail","Revenue":2907531,"Marketing":495611,"Orders":1747},{"Channel":"Wholesale","Revenue":1292600,"Marketing":217419,"Orders":757}],
"regions":[{"Region":"East","Revenue":2157645,"Profit":961357},{"Region":"North","Revenue":2001901,"Profit":889774},{"Region":"South","Revenue":2224915,"Profit":1007764},{"Region":"West","Revenue":2175780,"Profit":990745}]};

const COLORS = ["#3b82f6","#f59e0b","#10b981","#ef4444","#8b5cf6","#ec4899","#06b6d4","#f97316"];
const fmt = (v) => `$${(v/1000).toFixed(0)}K`;
const fmtM = (v) => `$${(v/1e6).toFixed(1)}M`;
const fmtFull = (v) => `$${v.toLocaleString()}`;

const KPICard = ({ label, value, sub, color, icon }) => (
  <div style={{
    background: "white", borderRadius: 16, padding: "20px 24px",
    boxShadow: "0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
    borderLeft: `4px solid ${color}`, minWidth: 180, flex: 1,
    transition: "transform 0.2s, box-shadow 0.2s", cursor: "default"
  }}
  onMouseEnter={e => { e.currentTarget.style.transform = "translateY(-2px)"; e.currentTarget.style.boxShadow = "0 8px 25px rgba(0,0,0,0.1)"; }}
  onMouseLeave={e => { e.currentTarget.style.transform = "translateY(0)"; e.currentTarget.style.boxShadow = "0 1px 3px rgba(0,0,0,0.06)"; }}
  >
    <div style={{ fontSize: 12, fontWeight: 600, color: "#94a3b8", textTransform: "uppercase", letterSpacing: 1 }}>{icon} {label}</div>
    <div style={{ fontSize: 28, fontWeight: 800, color: "#0f172a", marginTop: 6, fontFamily: "'DM Sans', sans-serif" }}>{value}</div>
    {sub && <div style={{ fontSize: 12, color: "#64748b", marginTop: 4 }}>{sub}</div>}
  </div>
);

const ChartCard = ({ title, children, span = 1 }) => (
  <div style={{
    background: "white", borderRadius: 16, padding: 24,
    boxShadow: "0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
    gridColumn: span > 1 ? `span ${span}` : "auto"
  }}>
    <h3 style={{ margin: "0 0 20px", fontSize: 15, fontWeight: 700, color: "#1e293b", letterSpacing: -0.3 }}>{title}</h3>
    {children}
  </div>
);

const TabButton = ({ active, onClick, children }) => (
  <button onClick={onClick} style={{
    padding: "8px 20px", borderRadius: 10, border: "none", cursor: "pointer",
    fontSize: 13, fontWeight: 600, transition: "all 0.2s",
    background: active ? "#1e293b" : "transparent",
    color: active ? "white" : "#64748b",
  }}>{children}</button>
);

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: "#1e293b", borderRadius: 10, padding: "12px 16px", boxShadow: "0 8px 30px rgba(0,0,0,0.2)" }}>
      <div style={{ color: "#94a3b8", fontSize: 11, marginBottom: 6 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color, fontSize: 13, fontWeight: 600 }}>
          {p.name}: {typeof p.value === "number" && p.value > 1000 ? fmtFull(p.value) : p.value}
        </div>
      ))}
    </div>
  );
};

export default function SalesDashboard() {
  const [activeTab, setActiveTab] = useState("overview");
  const [yearFilter, setYearFilter] = useState("all");

  const years = ["all", "2022", "2023", "2024", "2025"];

  const filtered = useMemo(() => {
    if (yearFilter === "all") return DATA.monthly;
    return DATA.monthly.filter(d => d.Month.startsWith(yearFilter));
  }, [yearFilter]);

  const totals = useMemo(() => {
    const r = filtered.reduce((a, d) => ({ rev: a.rev + d.Revenue, prof: a.prof + d.Profit, ord: a.ord + d.Orders, mkt: a.mkt + d.Marketing }), { rev: 0, prof: 0, ord: 0, mkt: 0 });
    return { ...r, margin: ((r.prof / r.rev) * 100).toFixed(1), aov: Math.round(r.rev / r.ord), roas: (r.rev / r.mkt).toFixed(1) };
  }, [filtered]);

  const seasonality = useMemo(() => {
    const months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
    return months.map((m, i) => {
      const matching = DATA.monthly.filter(d => parseInt(d.Month.split("-")[1]) === i + 1);
      const avgRev = matching.reduce((s, d) => s + d.Revenue, 0) / (matching.length || 1);
      const avgProf = matching.reduce((s, d) => s + d.Profit, 0) / (matching.length || 1);
      return { month: m, Revenue: Math.round(avgRev), Profit: Math.round(avgProf) };
    });
  }, []);

  const channelData = DATA.channels.map(c => ({
    ...c, ROAS: +(c.Revenue / c.Marketing).toFixed(1), CAC: +(c.Marketing / c.Orders).toFixed(0)
  }));

  const segWithMargin = DATA.segments.map(s => ({
    ...s, Margin: +((s.Profit / s.Revenue) * 100).toFixed(1), AOV: Math.round(s.Revenue / s.Orders)
  }));

  return (
    <div style={{ minHeight: "100vh", background: "#f8fafc", fontFamily: "'DM Sans', -apple-system, sans-serif" }}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />

      {/* Header */}
      <div style={{ background: "linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #0f172a 100%)", padding: "32px 40px 24px", color: "white" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 16 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 800, letterSpacing: -0.5 }}>Sales Performance Analysis</h1>
            <p style={{ margin: "6px 0 0", color: "#94a3b8", fontSize: 14 }}>Historical trends, seasonality, segmentation & marketing ROI — Jan 2022 to Dec 2025</p>
          </div>
          <div style={{ display: "flex", gap: 6, background: "rgba(255,255,255,0.08)", borderRadius: 12, padding: 4 }}>
            {years.map(y => (
              <button key={y} onClick={() => setYearFilter(y)} style={{
                padding: "6px 16px", borderRadius: 8, border: "none", cursor: "pointer", fontSize: 13, fontWeight: 600,
                background: yearFilter === y ? "white" : "transparent",
                color: yearFilter === y ? "#0f172a" : "#94a3b8", transition: "all 0.2s"
              }}>{y === "all" ? "All Years" : y}</button>
            ))}
          </div>
        </div>

        {/* Navigation */}
        <div style={{ display: "flex", gap: 4, marginTop: 20, background: "rgba(255,255,255,0.06)", borderRadius: 12, padding: 4, width: "fit-content" }}>
          {[["overview","Overview"],["products","Products"],["segments","Customers"],["marketing","Marketing"]].map(([id, label]) => (
            <button key={id} onClick={() => setActiveTab(id)} style={{
              padding: "8px 22px", borderRadius: 8, border: "none", cursor: "pointer", fontSize: 13, fontWeight: 600, transition: "all 0.2s",
              background: activeTab === id ? "white" : "transparent",
              color: activeTab === id ? "#0f172a" : "#94a3b8"
            }}>{label}</button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div style={{ padding: "24px 40px 60px", maxWidth: 1400, margin: "0 auto" }}>

        {/* KPI Cards */}
        <div style={{ display: "flex", gap: 16, marginBottom: 24, flexWrap: "wrap" }}>
          <KPICard label="Revenue" value={fmtM(totals.rev)} sub={`${filtered.length} months`} color="#3b82f6" icon="📈" />
          <KPICard label="Profit" value={fmtM(totals.prof)} sub={`${totals.margin}% margin`} color="#10b981" icon="💰" />
          <KPICard label="Orders" value={totals.ord.toLocaleString()} sub={`AOV: $${totals.aov}`} color="#f59e0b" icon="📦" />
          <KPICard label="Marketing ROAS" value={`${totals.roas}x`} sub={`Spend: ${fmtM(totals.mkt)}`} color="#8b5cf6" icon="📣" />
        </div>

        {/* ── OVERVIEW TAB ── */}
        {activeTab === "overview" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
            <ChartCard title="Revenue & Profit Trend" span={2}>
              <ResponsiveContainer width="100%" height={320}>
                <AreaChart data={filtered}>
                  <defs>
                    <linearGradient id="gRev" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#3b82f6" stopOpacity={0.15}/><stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/></linearGradient>
                    <linearGradient id="gProf" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#10b981" stopOpacity={0.15}/><stop offset="95%" stopColor="#10b981" stopOpacity={0}/></linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Month" tick={{ fontSize: 11, fill: "#94a3b8" }} interval={2} />
                  <YAxis tickFormatter={fmt} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                  <Area type="monotone" dataKey="Revenue" stroke="#3b82f6" strokeWidth={2.5} fill="url(#gRev)" />
                  <Area type="monotone" dataKey="Profit" stroke="#10b981" strokeWidth={2.5} fill="url(#gProf)" />
                </AreaChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Seasonality — Avg Monthly Revenue">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={seasonality}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <YAxis tickFormatter={fmt} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="Revenue" radius={[6,6,0,0]}>
                    {seasonality.map((_, i) => <Cell key={i} fill={[10,11].includes(i) ? "#f59e0b" : [0,1].includes(i) ? "#94a3b8" : "#3b82f6"} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Revenue by Region">
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie data={DATA.regions} dataKey="Revenue" nameKey="Region" cx="50%" cy="50%" outerRadius={100} innerRadius={50} paddingAngle={3} label={({ Region, percent }) => `${Region} ${(percent * 100).toFixed(0)}%`} labelLine={{ strokeWidth: 1 }}>
                    {DATA.regions.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>
        )}

        {/* ── PRODUCTS TAB ── */}
        {activeTab === "products" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
            <ChartCard title="Revenue by Product" span={2}>
              <ResponsiveContainer width="100%" height={350}>
                <BarChart data={DATA.products} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tickFormatter={fmtM} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <YAxis type="category" dataKey="Product" tick={{ fontSize: 12, fill: "#475569", fontWeight: 600 }} width={90} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                  <Bar dataKey="Revenue" fill="#3b82f6" radius={[0,6,6,0]} barSize={24} />
                  <Bar dataKey="Profit" fill="#10b981" radius={[0,6,6,0]} barSize={24} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Profit Margin by Product">
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={DATA.products.map(p => ({ ...p, Margin: +((p.Profit / p.Revenue) * 100).toFixed(1) }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Product" tick={{ fontSize: 10, fill: "#94a3b8" }} angle={-30} textAnchor="end" height={60} />
                  <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} unit="%" />
                  <Tooltip />
                  <Bar dataKey="Margin" name="Profit Margin %" radius={[6,6,0,0]}>
                    {DATA.products.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Units Sold by Product">
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie data={DATA.products} dataKey="Units" nameKey="Product" cx="50%" cy="50%" outerRadius={110} innerRadius={45} label={({ Product, percent }) => percent > 0.06 ? `${Product}` : ""} labelLine={{ strokeWidth: 1 }}>
                    {DATA.products.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>
        )}

        {/* ── SEGMENTS TAB ── */}
        {activeTab === "segments" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
            <ChartCard title="Customer Segment Revenue" span={1}>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={segWithMargin}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Customer_Segment" tick={{ fontSize: 12, fill: "#475569" }} />
                  <YAxis tickFormatter={fmtM} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                  <Bar dataKey="Revenue" fill="#3b82f6" radius={[6,6,0,0]} />
                  <Bar dataKey="Profit" fill="#10b981" radius={[6,6,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Segment Metrics Radar">
              <ResponsiveContainer width="100%" height={300}>
                <RadarChart data={segWithMargin.map(s => ({
                  segment: s.Customer_Segment,
                  "Revenue ($M)": +(s.Revenue / 1e6).toFixed(2),
                  "Profit Margin (%)": s.Margin,
                  "Avg Order ($100s)": +(s.AOV / 100).toFixed(1),
                  "Orders (100s)": +(s.Orders / 100).toFixed(1)
                }))}>
                  <PolarGrid stroke="#e2e8f0" />
                  <PolarAngleAxis dataKey="segment" tick={{ fontSize: 12, fill: "#475569" }} />
                  <PolarRadiusAxis tick={{ fontSize: 10, fill: "#94a3b8" }} />
                  <Radar name="Revenue ($M)" dataKey="Revenue ($M)" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.15} />
                  <Radar name="Profit Margin (%)" dataKey="Profit Margin (%)" stroke="#10b981" fill="#10b981" fillOpacity={0.15} />
                  <Tooltip />
                </RadarChart>
              </ResponsiveContainer>
            </ChartCard>

            {/* Segment detail table */}
            <ChartCard title="Segment Detail" span={2}>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                  <thead>
                    <tr style={{ borderBottom: "2px solid #e2e8f0" }}>
                      {["Segment","Revenue","Profit","Orders","AOV","Margin"].map(h => (
                        <th key={h} style={{ padding: "10px 16px", textAlign: "left", color: "#64748b", fontWeight: 700, fontSize: 11, textTransform: "uppercase", letterSpacing: 0.8 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {segWithMargin.map((s, i) => (
                      <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                        <td style={{ padding: "12px 16px", fontWeight: 600, color: "#1e293b" }}>
                          <span style={{ display: "inline-block", width: 8, height: 8, borderRadius: 4, background: COLORS[i], marginRight: 8 }} />
                          {s.Customer_Segment}
                        </td>
                        <td style={{ padding: "12px 16px" }}>{fmtM(s.Revenue)}</td>
                        <td style={{ padding: "12px 16px" }}>{fmtM(s.Profit)}</td>
                        <td style={{ padding: "12px 16px" }}>{s.Orders.toLocaleString()}</td>
                        <td style={{ padding: "12px 16px" }}>${s.AOV}</td>
                        <td style={{ padding: "12px 16px" }}>
                          <span style={{ background: s.Margin > 44 ? "#dcfce7" : "#fef3c7", color: s.Margin > 44 ? "#166534" : "#92400e", padding: "2px 10px", borderRadius: 20, fontSize: 12, fontWeight: 600 }}>
                            {s.Margin}%
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </ChartCard>
          </div>
        )}

        {/* ── MARKETING TAB ── */}
        {activeTab === "marketing" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
            <ChartCard title="Revenue vs Marketing Spend" span={2}>
              <ResponsiveContainer width="100%" height={320}>
                <ComposedChart data={filtered}>
                  <defs>
                    <linearGradient id="gMkt" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.2}/><stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/></linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Month" tick={{ fontSize: 11, fill: "#94a3b8" }} interval={2} />
                  <YAxis yAxisId="left" tickFormatter={fmt} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <YAxis yAxisId="right" orientation="right" tickFormatter={fmt} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                  <Bar yAxisId="left" dataKey="Revenue" fill="#3b82f6" radius={[4,4,0,0]} opacity={0.7} barSize={14} />
                  <Area yAxisId="right" type="monotone" dataKey="Marketing" stroke="#8b5cf6" fill="url(#gMkt)" strokeWidth={2} />
                </ComposedChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="ROAS by Channel">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={channelData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Channel" tick={{ fontSize: 12, fill: "#475569" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <Tooltip />
                  <Bar dataKey="ROAS" name="Return on Ad Spend" radius={[8,8,0,0]}>
                    {channelData.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Customer Acquisition Cost">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={channelData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="Channel" tick={{ fontSize: 12, fill: "#475569" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} unit="$" />
                  <Tooltip />
                  <Bar dataKey="CAC" name="CAC ($)" radius={[8,8,0,0]}>
                    {channelData.map((_, i) => <Cell key={i} fill={[COLORS[3], COLORS[1], COLORS[5]][i]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            {/* Channel detail table */}
            <ChartCard title="Channel Performance" span={2}>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                  <thead>
                    <tr style={{ borderBottom: "2px solid #e2e8f0" }}>
                      {["Channel","Revenue","Marketing Spend","Orders","ROAS","CAC"].map(h => (
                        <th key={h} style={{ padding: "10px 16px", textAlign: "left", color: "#64748b", fontWeight: 700, fontSize: 11, textTransform: "uppercase", letterSpacing: 0.8 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {channelData.map((c, i) => (
                      <tr key={i} style={{ borderBottom: "1px solid #f1f5f9" }}>
                        <td style={{ padding: "12px 16px", fontWeight: 600, color: "#1e293b" }}>{c.Channel}</td>
                        <td style={{ padding: "12px 16px" }}>{fmtM(c.Revenue)}</td>
                        <td style={{ padding: "12px 16px" }}>{fmtM(c.Marketing)}</td>
                        <td style={{ padding: "12px 16px" }}>{c.Orders.toLocaleString()}</td>
                        <td style={{ padding: "12px 16px" }}>
                          <span style={{ background: "#ede9fe", color: "#5b21b6", padding: "2px 10px", borderRadius: 20, fontSize: 12, fontWeight: 700 }}>{c.ROAS}x</span>
                        </td>
                        <td style={{ padding: "12px 16px" }}>${c.CAC}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </ChartCard>
          </div>
        )}
      </div>
    </div>
  );
}

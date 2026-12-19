
import { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle, Bell, Bot, Boxes, ChevronDown,
  CircleDollarSign, FileText, Gauge, Lightbulb,
  Menu, MessageSquareText, ScanSearch, Settings,
  ShieldCheck, Sparkles, Users, X, RefreshCw,
  ArrowUpRight
} from 'lucide-react'

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ScatterChart,
  Scatter,
  ZAxis
} from 'recharts'

import { api } from './services/api'

import {
  Badge, Empty, EvidenceList, InsightCard, Panel,
  Trend, SentimentCharts, ComparisonTable, Changes,
  ReportButton, time, productName
} from './components/Intelligence'

const nav = [
  ['Overview', Gauge],
  ['Competitors', Users],
  ['Product Comparison', Boxes],
  ['Price Intelligence', CircleDollarSign],
  ['Customer Sentiment', MessageSquareText],
  ['AI Insights', Bot],
  ['Market Opportunities', Lightbulb],
  ['Alerts', Bell],
  ['Ask AI', Sparkles],
  ['Reports', FileText],
  ['Settings', Settings]
]

const questions = [
  'Which competitor has the strongest pricing advantage?',
  'What are the most common customer complaints?',
  'What changed recently?',
  'What opportunities should we investigate?'
]

const input = (name, label, type = 'text', required = true) => (
  <label key={name} className="field">
    {label}
    <input
      name={name}
      type={type}
      required={required}
      min={type === 'number' ? 1 : undefined}
    />
  </label>
)

// --------------------------------------------------
// COMPETITOR AND PRODUCT CATALOG
// --------------------------------------------------

function Catalog({ data, run }) {
  return (
    <div className="grid gap-5 xl:grid-cols-2">

      <Panel
        title="Tracked competitors"
        subtitle="Pause or resume monitoring"
      >
        <form
          onSubmit={e => {
            e.preventDefault()
            const form = Object.fromEntries(new FormData(e.currentTarget))
            run('/competitors', 'POST', form)
          }}
          className="form-grid"
        >
          {input('name', 'Competitor name')}
          {input('website', 'Website', 'url')}
          <button className="primary">Add competitor</button>
        </form>

        <div className="stack mt-5">
          {data.competitors.map(c => (
            <article key={c.id} className="record">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <strong>{c.name}</strong>
                  <p className="muted">{c.website}</p>
                </div>

                <button
                  className="secondary"
                  onClick={() =>
                    run(`/competitors/${c.id}`, 'PATCH', {
                      active: !c.active
                    })
                  }
                >
                  {c.active ? 'Pause' : 'Resume'}
                </button>
              </div>
            </article>
          ))}
        </div>
      </Panel>

      <Panel
        title="Tracked product variants"
        subtitle="Exact brand, model, RAM and storage matching"
      >
        <form
          onSubmit={e => {
            e.preventDefault()
            const f = Object.fromEntries(new FormData(e.currentTarget))

            run('/products', 'POST', {
              ...f,
              ram_gb: Number(f.ram_gb),
              storage_gb: Number(f.storage_gb)
            })
          }}
          className="form-grid"
        >
          {input('brand', 'Brand')}
          {input('model', 'Model')}
          {input('ram_gb', 'RAM (GB)', 'number')}
          {input('storage_gb', 'Storage (GB)', 'number')}
          <button className="primary">Add product</button>
        </form>

        <div className="stack mt-5">
          {data.products.map(p => (
            <article
              className="record flex items-center justify-between gap-2"
              key={p.id}
            >
              <div>
                <strong>{productName(p)}</strong>
                <p className="muted">{p.ram_gb}/{p.storage_gb} GB</p>
              </div>

              <button
                className="secondary"
                onClick={() =>
                  run(`/products/${p.id}`, 'PATCH', {
                    active: !p.active
                  })
                }
              >
                {p.active ? 'Pause' : 'Resume'}
              </button>
            </article>
          ))}
        </div>
      </Panel>

      <Panel
        title="Competitor profiles"
        subtitle="Observed pricing strengths and customer feedback"
        className="xl:col-span-2"
      >
        <div className="grid gap-4 md:grid-cols-2">
          {data.profiles.map(p => (
            <article key={p.name} className="record">
              <h4 className="font-semibold text-lg">{p.name}</h4>

              <div className="my-3 flex flex-wrap gap-2">
                <Badge>{p.listings} listings</Badge>
                <Badge tone="green">{p.pricing_wins} price wins</Badge>
              </div>

              <h5 className="text-emerald-300 text-xs uppercase mb-2">
                Praised features
              </h5>

              {p.strengths.map(t => (
                <div key={t.name} className="mb-2 text-sm">
                  {t.name} · {t.count} mentions
                  <EvidenceList sources={t.evidence}/>
                </div>
              ))}

              <h5 className="text-rose-300 text-xs uppercase mt-4 mb-2">
                Complaint themes
              </h5>

              {p.weaknesses.map(t => (
                <div key={t.name} className="mb-2 text-sm">
                  {t.name} · {t.count} mentions
                  <EvidenceList sources={t.evidence}/>
                </div>
              ))}
            </article>
          ))}
        </div>
      </Panel>
    </div>
  )
}

// --------------------------------------------------
// PRODUCT COMPARISON
// --------------------------------------------------

function Compare({ data }) {
  const [query, setQuery] = useState('')
  const [available, setAvailable] = useState(false)

  const rows = data.comparisons.filter(
    r =>
      productName(r.product).toLowerCase().includes(query.toLowerCase()) &&
      (!available || r.gap !== null)
  )

  return (
    <Panel
      title="Matched smartphone comparisons"
      subtitle="Price spread calculated against the lowest in-stock regular price"
    >
      <div className="flex flex-wrap gap-3 mb-4">
        <input
          aria-label="Filter products"
          placeholder="Search brand or model"
          value={query}
          onChange={e => setQuery(e.target.value)}
        />

        <label className="check">
          <input
            type="checkbox"
            checked={available}
            onChange={e => setAvailable(e.target.checked)}
          />
          Comparable in-stock listings only
        </label>
      </div>

      <ComparisonTable
        rows={rows}
        competitors={data.competitors}
      />
    </Panel>
  )
}

// --------------------------------------------------
// CUSTOMER SENTIMENT
// --------------------------------------------------

function Sentiment({ data }) {
  const [filter, setFilter] = useState('All')
  const [scope, setScope] = useState('All')

  const themes = data.sentiment.themes.filter(
    t =>
      (filter === 'All' || t.sentiment === filter) &&
      (scope === 'All' || t.scope === scope)
  )

  return (
    <div className="stack">
      <SentimentCharts data={data.sentiment}/>

      <Panel
        title="Review themes"
        subtitle={data.sentiment.method}
        action={
          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Sentiment"
              value={filter}
              onChange={e => setFilter(e.target.value)}
            >
              {['All', 'Positive', 'Neutral', 'Negative'].map(x => (
                <option key={x}>{x}</option>
              ))}
            </select>

            <select
              aria-label="Theme scope"
              value={scope}
              onChange={e => setScope(e.target.value)}
            >
              {['All', 'Marketplace', 'Product'].map(x => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </div>
        }
      >
        <div className="grid gap-3 lg:grid-cols-2">
          {themes.length ? themes.map(t => (
            <article
              key={`${t.competitor}-${t.name}-${t.sentiment}`}
              className="record"
            >
              <div className="flex flex-wrap gap-2 items-center">
                <Badge tone={t.sentiment === 'Negative' ? 'rose' : 'green'}>
                  {t.sentiment}
                </Badge>
                <Badge tone="violet">{t.scope}</Badge>
              </div>

              <h4 className="mt-3 font-semibold">
                {t.name} · {t.count} mentions
              </h4>

              <p className="muted">{t.competitor}</p>
              <EvidenceList sources={t.evidence}/>
            </article>
          )) : <Empty/>}
        </div>
      </Panel>
    </div>
  )
}

// --------------------------------------------------
// SWOT
// --------------------------------------------------

function SWOT({ data }) {
  return (
    <Panel
      title="SWOT evidence matrix"
      subtitle="Observed competitor strengths and weaknesses, and potential strategic responses"
    >
      <div className="grid gap-3 md:grid-cols-2">
        {Object.entries(data.swot).map(([category, items], i) => (
          <article className="record" key={category}>
            <Badge tone={['green', 'rose', 'cyan', 'amber'][i]}>
              {category}
            </Badge>

            {items.length ? items.map((item, j) => (
              <div key={item.id || j} className="mt-3">
                <strong className="text-sm">{item.title}</strong>
                <EvidenceList sources={item.evidence}/>
              </div>
            )) : <Empty>No matching evidence.</Empty>}
          </article>
        ))}
      </div>
    </Panel>
  )
}

// --------------------------------------------------
// ASK AI WITH HINDSIGHT MEMORY
// --------------------------------------------------

function Ask({ config }) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [busy, setBusy] = useState(false)
  const [useModel, setUseModel] = useState(false)
  const [error, setError] = useState('')

  async function submit(q) {
    setQuestion(q)
    setBusy(true)
    setError('')
    setAnswer(null)

    try {
      setAnswer(
        await api('/ask', 'POST', {
          question: q,
          use_llm: useModel
        })
      )
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Panel
      title="Ask MarketIntel"
      subtitle="AI-powered competitive intelligence with historical memory"
    >
      <div className="prompt-box">
        <Sparkles size={28} className="text-cyan-400"/>

        <h2 className="text-2xl font-semibold mt-3">
          What would you like to investigate?
        </h2>

        <div className="grid gap-2 sm:grid-cols-2 my-5">
          {questions.map(q => (
            <button
              className="suggestion"
              key={q}
              onClick={() => submit(q)}
              disabled={busy}
            >
              {q}
              <ArrowUpRight size={16}/>
            </button>
          ))}
        </div>

        <form
          onSubmit={e => {
            e.preventDefault()
            submit(question)
          }}
        >
          <textarea
            aria-label="Your question"
            value={question}
            onChange={e => setQuestion(e.target.value)}
            placeholder="Ask about historical competitor prices..."
            required
            minLength={3}
          />

          <div className="flex flex-wrap gap-3 items-center mt-3">
            <button className="primary" disabled={busy}>
              {busy ? 'Analyzing...' : 'Analyze with AI'}
            </button>

            {config?.llm_configured && (
              <label className="check">
                <input
                  type="checkbox"
                  checked={useModel}
                  onChange={e => setUseModel(e.target.checked)}
                />
                Use configured AI model
              </label>
            )}
          </div>
        </form>
      </div>

      {error && <p className="error">{error}</p>}

      {answer && (
        <div className="stack mt-5">

          <article className="insight-card">
            <Badge tone="violet">
              {answer.engine || 'MarketIntel AI'}
            </Badge>

            <h3 className="font-semibold text-xl mt-3">
              AI Analysis
            </h3>

            <p className="whitespace-pre-line leading-7 mt-3">
              {answer.answer}
            </p>

            {answer.interpretation && (
              <div className="insight-part mt-4">
                <span>Interpretation</span>
                <p>{answer.interpretation}</p>
              </div>
            )}

            {(answer.recommendations || []).map((item, index) => (
              <div className="insight-part action" key={index}>
                <span>Recommendation</span>
                <p>{item}</p>
              </div>
            ))}

            <EvidenceList sources={answer.evidence || []}/>
          </article>

          <Panel
            title="Hindsight Historical Intelligence"
            subtitle="Information recalled from previous observations"
          >
            {answer.memory_insight ? (
              <div className="insight-card">
                <Badge tone="green">Memory reflection</Badge>

                <p className="whitespace-pre-line leading-7 mt-3">
                  {answer.memory_insight}
                </p>
              </div>
            ) : (
              <Empty>No historical reflection available.</Empty>
            )}

            {answer.historical_memories?.length > 0 && (
              <div className="stack mt-4">
                <h4 className="font-semibold">
                  Retrieved memories ({answer.historical_memories.length})
                </h4>

                {answer.historical_memories.map((memory, index) => (
                  <article className="record" key={index}>
                    <Badge tone="cyan">
                      {memory.type || 'Memory'}
                    </Badge>

                    <p className="mt-2 text-sm leading-6">
                      {memory.text}
                    </p>
                  </article>
                ))}
              </div>
            )}
          </Panel>

        </div>
      )}
    </Panel>
  )
}

// --------------------------------------------------
// ALERTS
// --------------------------------------------------

function Alerts({ data, run }) {
  const [filter, setFilter] = useState('Unread')

  const list = data.alerts.filter(
    a =>
      filter === 'All' ||
      (filter === 'Unread' ? !a.acknowledged : a.acknowledged)
  )

  return (
    <Panel
      title="Intelligence alerts"
      subtitle="Price movement, offer, stock, complaint and opportunity signals"
      action={
        <select
          value={filter}
          aria-label="Alert status"
          onChange={e => setFilter(e.target.value)}
        >
          {['Unread', 'Acknowledged', 'All'].map(x => (
            <option key={x}>{x}</option>
          ))}
        </select>
      }
    >
      <div className="stack">
        {list.length ? list.map(a => (
          <article className="record" key={a.id}>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={a.severity === 'high' ? 'rose' : 'amber'}>
                {a.severity}
              </Badge>

              <Badge>{a.kind}</Badge>
              <span className="muted ml-auto">{time(a.created_at)}</span>
            </div>

            <div className="flex justify-between items-start gap-3 mt-3">
              <div>
                <h4 className="font-semibold">{a.title}</h4>
                <p className="muted">{a.detail}</p>
              </div>

              <button
                className="secondary"
                onClick={() =>
                  run(`/alerts/${a.id}`, 'PATCH', {
                    active: !a.acknowledged
                  })
                }
              >
                {a.acknowledged ? 'Reopen' : 'Acknowledge'}
              </button>
            </div>

            <EvidenceList sources={a.evidence}/>
          </article>
        )) : <Empty>No alerts in this view.</Empty>}
      </div>
    </Panel>
  )
}

// --------------------------------------------------
// REPORTS
// --------------------------------------------------

function Reports() {
  const [reports, setReports] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/reports').then(setReports).catch(e => setError(e.message))
  }, [])

  async function generate() {
    setBusy(true)
    setError('')

    try {
      const r = await api('/reports', 'POST')
      setReports(old => [r, ...old])
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Panel
      title="Intelligence reports"
      subtitle="Generate a shareable briefing with supporting evidence"
      action={
        <button
          className="primary"
          disabled={busy}
          onClick={generate}
        >
          <FileText size={16}/>
          {busy ? 'Generating…' : 'Generate report'}
        </button>
      }
    >
      {error && <p className="error">{error}</p>}

      <div className="stack">
        {reports.length ? reports.map(r => (
          <article className="record" key={r.id}>
            <div className="flex flex-wrap justify-between items-center gap-2">
              <div>
                <h4 className="font-semibold">{r.title}</h4>
                <p className="muted">
                  {time(r.created_at)} · {r.sample_data ? 'Simulated' : 'Recorded'}
                </p>
              </div>

              <ReportButton report={r}/>
            </div>

            <details className="evidence">
              <summary>
                Read report
                <ChevronDown size={15}/>
              </summary>

              <pre className="report-content">{r.content}</pre>
            </details>
          </article>
        )) : <Empty>Generate your first briefing.</Empty>}
      </div>
    </Panel>
  )
}

// --------------------------------------------------
// SETTINGS
// --------------------------------------------------

function Configuration({ config, data, run, refresh }) {
  const [token, setToken] = useState('')
  const [json, setJson] = useState('')
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function discover(e) {
    e.preventDefault()
    setBusy(true)
    setError('')

    try {
      setResults((await api('/sources/search', 'POST', { query })).results)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">

      <Panel
        title="Integration status"
        subtitle="Configured on the backend with environment variables"
      >
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Database', config?.database],
            ['LLM provider', config?.llm_configured ? 'Configured' : 'Not configured'],
            ['Source search', config?.search_configured ? 'Configured' : 'Not configured'],
            ['Authorized live feed', config?.feed_configured ? 'Configured' : 'Not configured']
          ].map(([key, val]) => (
            <article key={key} className="record">
              <p className="muted">{key}</p>
              <strong>{val || 'Unknown'}</strong>
            </article>
          ))}
        </div>

        <div className="mt-4">
          <Badge tone="amber">{config?.data_mode || 'Unknown'} mode</Badge>
          <p className="muted mt-2">
            Set DATA_MODE and server-only credentials in the project .env.
            Restart the backend to apply changes.
          </p>
        </div>
      </Panel>

      <Panel
        title="Workspace access"
        subtitle="Optional token for a protected deployment"
      >
        <form
          onSubmit={e => {
            e.preventDefault()
            sessionStorage.setItem('marketintel-token', token)
            setToken('')
            refresh()
          }}
          className="flex flex-wrap gap-3"
        >
          <input
            className="flex-1"
            aria-label="Workspace token"
            type="password"
            value={token}
            placeholder="Workspace access token"
            onChange={e => setToken(e.target.value)}
          />
          <button className="primary">Set access token</button>
        </form>
      </Panel>

      <Panel
        title="Import verified observations"
        subtitle="JSON import uses tracked variants and source URLs. Current mode determines provenance label."
      >
        <form
          onSubmit={e => {
            e.preventDefault()

            try {
              const parsed = JSON.parse(json)
              setError('')
              run('/import', 'POST', parsed)
            } catch (e) {
              setError('Invalid JSON')
            }
          }}
        >
          <textarea
            aria-label="Observation JSON"
            placeholder={'{"observations": [], "reviews": []}'}
            value={json}
            onChange={e => setJson(e.target.value)}
            required
          />

          <div className="flex flex-wrap gap-3 items-center mt-3">
            <button className="primary">Import JSON</button>

            <label className="secondary cursor-pointer">
              Load JSON file
              <input
                type="file"
                accept="application/json,.json"
                className="hidden"
                onChange={async e => {
                  if (e.target.files[0]) {
                    setJson(await e.target.files[0].text())
                  }
                }}
              />
            </label>
          </div>
        </form>
      </Panel>

      <Panel
        title="Source discovery"
        subtitle="Search leads require verification before import"
      >
        <form onSubmit={discover} className="flex gap-3">
          <input
            aria-label="Source search"
            className="min-w-0 flex-1"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Find smartphone marketplace sources"
            required
          />

          <button
            className="primary"
            disabled={busy || !config?.search_configured}
          >
            {busy ? 'Searching…' : 'Search'}
          </button>
        </form>

        {!config?.search_configured && (
          <p className="muted mt-2">
            Configure BRAVE_API_KEY to enable search.
          </p>
        )}

        {error && <p className="error">{error}</p>}

        {results.map(r => (
          <article key={r.url} className="record mt-3">
            <a
              className="link"
              href={r.url}
              target="_blank"
              rel="noreferrer"
            >
              {r.title}
            </a>
            <p className="muted">{r.snippet}</p>
          </article>
        ))}
      </Panel>

      {data && (
        <Panel title="Scan history">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Completed</th>
                  <th>Method</th>
                  <th>Status</th>
                  <th>New records</th>
                </tr>
              </thead>

              <tbody>
                {data.scans.map(s => (
                  <tr key={s.id}>
                    <td>{time(s.completed_at)}</td>
                    <td>{s.method}</td>
                    <td>{s.status}</td>
                    <td>{s.inserted_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </div>
  )
}

// --------------------------------------------------
// NEW: COMPETITOR PERFORMANCE CHART
// --------------------------------------------------

function CompetitorPerformance({ data }) {
  const chartData = data.competitors.map(competitor => {
    const profile = data.profiles.find(
      p => p.name === competitor.name
    )

    return {
      name: competitor.name,
      wins: Number(profile?.pricing_wins || 0),
      listings: Number(profile?.listings || 0)
    }
  })

  return (
    <Panel
      className="dashboard-equal-panel"
      title="Competitor Performance"
      subtitle="Pricing wins and observed listings"
    >
      {chartData.length > 0 ? (
        <div className="competitor-chart-large">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{ top: 28, right: 18, left: 2, bottom: 24 }}
              barCategoryGap="28%"
              barGap={8}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis
                dataKey="name"
                stroke="#94a3b8"
                tick={{ fill: '#cbd5e1', fontSize: 12 }}
                axisLine={{ stroke: '#64748b' }}
                tickLine={{ stroke: '#64748b' }}
              />
              <YAxis
                stroke="#94a3b8"
                allowDecimals={false}
                tick={{ fill: '#cbd5e1', fontSize: 12 }}
                axisLine={{ stroke: '#64748b' }}
                tickLine={{ stroke: '#64748b' }}
              />
              <Tooltip
                contentStyle={{
                  background: '#14243a',
                  border: '1px solid #334155',
                  borderRadius: 9,
                  color: '#ffffff'
                }}
              />
              <Legend
                verticalAlign="bottom"
                wrapperStyle={{ color: '#cbd5e1', paddingTop: 14 }}
              />
              <Bar
                dataKey="wins"
                name="Pricing wins"
                fill="#2999e8"
                radius={[6, 6, 0, 0]}
                maxBarSize={76}
              />
              <Bar
                dataKey="listings"
                name="Listings"
                fill="#20c9ad"
                radius={[6, 6, 0, 0]}
                maxBarSize={76}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <Empty>No competitor data available.</Empty>
      )}
    </Panel>
  )
}


// --------------------------------------------------
// MARKET POSITIONING
// --------------------------------------------------

function MarketPositioning({ data }) {
  const profiles = data.profiles || []

  const chartData = profiles.map(profile => ({
    name: profile.name || 'Competitor',
    pricingWins: Number(profile.pricing_wins || 0),
    listings: Number(profile.listings || 0)
  }))

  const totalListings = chartData.reduce(
    (sum, item) => sum + item.listings, 0
  )

  const totalPricingWins = chartData.reduce(
    (sum, item) => sum + item.pricingWins, 0
  )

  const pricingWinRate = totalListings
    ? (totalPricingWins / totalListings) * 100
    : 0

  const maxWins = Math.max(1, ...chartData.map(item => item.pricingWins))
  const maxListings = Math.max(1, ...chartData.map(item => item.listings))

  const listingBars = chartData.map(item => ({
    name: item.name,
    value: item.listings
  }))

  const winBars = chartData.map(item => ({
    name: item.name,
    value: item.pricingWins
  }))

  const competitorDot = ({ cx, cy, payload }) => (
    <g>
      <circle
        cx={cx}
        cy={cy}
        r={6}
        fill="#55b7f5"
        stroke="#d8f0ff"
        strokeWidth={1.5}
      />
      <text
        x={cx}
        y={cy - 13}
        fill="#dcecff"
        fontSize={11}
        textAnchor="middle"
      >
        {payload.name.length > 18
          ? payload.name.slice(0, 18) + '…'
          : payload.name}
      </text>
    </g>
  )

  return (
    <Panel
      className="dashboard-equal-panel"
      title="Market Positioning"
      subtitle="Competitor pricing advantage vs observed market presence"
    >
      <div className="market-positioning-layout">
        <div className="market-positioning-plot">
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={330}>
              <ScatterChart margin={{ top: 30, right: 20, bottom: 25, left: 0 }}>
                <CartesianGrid stroke="#26384d" strokeDasharray="3 3" />
                <XAxis
                  type="number"
                  dataKey="pricingWins"
                  name="Pricing wins"
                  domain={[0, maxWins * 1.2]}
                  stroke="#91a5bd"
                  tick={{ fill: '#91a5bd', fontSize: 11 }}
                  label={{
                    value: 'Pricing advantage →',
                    position: 'insideBottom',
                    offset: -12,
                    fill: '#91a5bd',
                    fontSize: 11
                  }}
                />
                <YAxis
                  type="number"
                  dataKey="listings"
                  name="Observed listings"
                  domain={[0, maxListings * 1.2]}
                  stroke="#91a5bd"
                  tick={{ fill: '#91a5bd', fontSize: 11 }}
                  label={{
                    value: 'Market presence',
                    angle: -90,
                    position: 'insideLeft',
                    fill: '#91a5bd',
                    fontSize: 11
                  }}
                />
                <ZAxis range={[120, 260]} />
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  contentStyle={{
                    background: '#14243a',
                    border: '1px solid #344b68',
                    borderRadius: 8,
                    color: '#ffffff'
                  }}
                  formatter={(value, name) => [value, name]}
                  labelFormatter={() => 'Competitor'}
                />
                <Scatter
                  name="Competitors"
                  data={chartData}
                  shape={competitorDot}
                />
              </ScatterChart>
            </ResponsiveContainer>
          ) : (
            <Empty>No competitor positioning data available.</Empty>
          )}
          <div className="market-positioning-axis-hints">
            <span>Low</span>
            <span>High</span>
          </div>
        </div>

        <div className="market-positioning-kpis">
          <div className="market-positioning-kpi">
            <span className="market-positioning-label">Observed listings</span>
            <strong>{totalListings.toLocaleString('en-IN')}</strong>
            <ResponsiveContainer width="100%" height={58}>
              <BarChart data={listingBars}>
                <Bar dataKey="value" fill="#419fe8" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="market-positioning-kpi">
            <span className="market-positioning-label">Pricing win rate</span>
            <strong>{pricingWinRate.toFixed(1)}%</strong>
            <ResponsiveContainer width="100%" height={58}>
              <BarChart data={winBars}>
                <Bar dataKey="value" fill="#46b8a7" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="market-positioning-kpi">
            <span className="market-positioning-label">Competitors tracked</span>
            <strong>{chartData.length}</strong>
            <ResponsiveContainer width="100%" height={58}>
              <BarChart data={listingBars}>
                <Bar dataKey="value" fill="#8b83f6" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <p className="market-positioning-note">
        Position is estimated from recorded pricing wins and observed listings;
        it is not a measure of actual market share.
      </p>
    </Panel>
  )
}

// --------------------------------------------------
// COMPETITOR FEATURE INSIGHTS
// --------------------------------------------------

// These are starter/demo observations for the UI. Replace them with verified
// feature evidence from your own collection pipeline before presenting as facts.
const FEATURE_ROWS = [
  { feature: 'Exchange Offer', amazon: true, flipkart: true, target: true },
  { feature: 'No-Cost EMI', amazon: true, flipkart: true, target: false },
  { feature: 'Extended Warranty', amazon: true, flipkart: false, target: false },
  { feature: 'Fast Delivery (≤ 2 days)', amazon: true, flipkart: true, target: true }
]

function FeatureComparison() {
  const rows = FEATURE_ROWS.map(row => {
    let status = 'On Track'
    if (!row.target && row.amazon && row.flipkart) status = 'Gap'
    else if (!row.target && (row.amazon || row.flipkart)) status = 'Opportunity'
    return { ...row, status }
  })

  return (
    <Panel
      className="dashboard-bottom-panel"
      title="Competitor Feature Insights"
      subtitle="Key features offered by competitors compared with our target product"
    >
      <div className="feature-table-wrap">
        <table className="feature-table">
          <thead>
            <tr>
              <th>Feature</th>
              <th>Amazon India</th>
              <th>Flipkart</th>
              <th>Our Product (Target)</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(row => (
              <tr key={row.feature}>
                <td className="feature-name">{row.feature}</td>
                {[row.amazon, row.flipkart, row.target].map((available, index) => (
                  <td key={index} className="feature-check-cell">
                    <span className={available ? 'feature-check yes' : 'feature-check no'}>
                      {available ? '✓' : '×'}
                    </span>
                  </td>
                ))}
                <td>
                  <span className={`feature-status ${row.status.toLowerCase().replaceAll(' ', '-')}`}>
                    <span />{row.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="feature-data-note">
        Demo feature audit for layout preview. Verify each feature against current competitor listings before treating it as confirmed evidence.
      </p>
    </Panel>
  )
}

function TargetRecommendations() {
  return (
    <Panel
      className="dashboard-bottom-panel"
      title="Target Status & Recommendations"
      subtitle="Actions suggested by the feature comparison"
    >
      <div className="target-recommendations">
        <article className="target-recommendation good">
          <span className="recommendation-symbol">✓</span>
          <p><strong>Strong coverage:</strong> Exchange offers and fast delivery are already in place.</p>
        </article>
        <article className="target-recommendation priority">
          <span className="recommendation-symbol">!</span>
          <p><strong>Priority to consider:</strong> Add No-Cost EMI to close the gap against both competitors.</p>
        </article>
        <article className="target-recommendation opportunity">
          <span className="recommendation-symbol">☆</span>
          <p><strong>Opportunity:</strong> Evaluate Extended Warranty as a possible differentiator.</p>
        </article>
      </div>
      <p className="feature-data-note">
        Recommendations are illustrative and should be validated against implementation cost, customer demand and source evidence.
      </p>
    </Panel>
  )
}

// --------------------------------------------------
// OVERVIEW DASHBOARD
// --------------------------------------------------

function Overview({ data, navigate }) {
  const m = data.metrics

  return (
    <div className="stack overview-stack">
      {/* KPI CARDS */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ['Competitors', m.competitors, `${m.listings} observed listings`, 'cyan'],
          ['Products tracked', m.products, 'Exact variant matching', 'violet'],
          ['Price changes', m.price_changes, 'Latest observations', 'amber'],
          ['Opportunities', m.opportunities, 'Cross-signal analysis', 'green']
        ].map(([label, value, detail, tone]) => (
          <article className="metric" key={label}>
            <div className="flex items-center justify-between">
              <span className="muted">{label}</span>
              <span className={`metric-dot badge-${tone}`}/>
            </div>
            <div className="metric-value">{value}</div>
            <p className="muted">{detail}</p>
          </article>
        ))}
      </div>

      {/* FULL-WIDTH PRICE TREND */}
      <section className="w-full min-w-0">
        <Trend
          data={data.price_trends}
          products={data.products.filter(p => p.active)}
          competitors={data.competitors}
        />
      </section>

      {/* EQUAL-HEIGHT COMPETITOR ANALYTICS */}
      <div className="grid gap-5 xl:grid-cols-2 items-stretch overview-equal-grid">
        <div className="min-w-0">
          <CompetitorPerformance data={data}/>
        </div>
        <div className="min-w-0">
          <MarketPositioning data={data}/>
        </div>
      </div>

      {/* FEATURE COMPARISON AND TARGET RECOMMENDATIONS */}
      <div className="grid gap-5 xl:grid-cols-[1.35fr_1fr] items-stretch overview-equal-grid">
        <div className="min-w-0">
          <FeatureComparison />
        </div>
        <div className="min-w-0">
          <TargetRecommendations />
        </div>
      </div>
    </div>
  )
}

// --------------------------------------------------
// MAIN WORKSPACE
// --------------------------------------------------

export default function Workspace() {
  const [active, setActive] = useState('Overview')
  const [data, setData] = useState(null)
  const [config, setConfig] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [menu, setMenu] = useState(false)

  const refresh = useCallback(async () => {
    setError('')

    try {
      const [d, c] = await Promise.all([
        api('/workspace'),
        api('/settings')
      ])

      setData(d)
      setConfig(c)
    } catch (e) {
      setError(e.message)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  function navigate(page) {
    setActive(page)
    setMenu(false)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  async function run(path, method = 'POST', body) {
    if (busy) return

    setBusy(true)
    setError('')
    setNotice('')

    try {
      const result = await api(path, method, body)

      setNotice(
        result.inserted_count !== undefined
          ? `Completed · ${result.inserted_count} new records`
          : 'Saved successfully'
      )

      await refresh()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const unread = data?.alerts.filter(x => !x.acknowledged).length || 0

  let page = null

  if (active === 'Settings') {
    page = (
      <Configuration
        config={config}
        data={data}
        run={run}
        refresh={refresh}
      />
    )
  } else if (data) {
    switch (active) {

      case 'Overview':
        page = <Overview data={data} navigate={navigate}/>
        break

      case 'Competitors':
        page = <Catalog data={data} run={run}/>
        break

      case 'Product Comparison':
        page = <Compare data={data}/>
        break

      case 'Price Intelligence':
        page = (
          <div className="stack">
            <Trend
              data={data.price_trends}
              products={data.products.filter(p => p.active)}
              competitors={data.competitors}
            />

            <Panel title="Price and availability movements">
              <Changes items={data.changes}/>
            </Panel>
          </div>
        )
        break

      case 'Customer Sentiment':
        page = <Sentiment data={data}/>
        break

      case 'AI Insights':
        page = (
          <div className="stack">
            <div className="grid gap-4 xl:grid-cols-2">
              {data.insights.map(x => (
                <InsightCard key={x.id} insight={x}/>
              ))}
            </div>

            {!data.insights.length && <Empty/>}

            <SWOT data={data}/>

            {config?.llm_configured && (
              <button
                className="primary self-start"
                onClick={() => navigate('Ask AI')}
              >
                Open AI synthesis
              </button>
            )}
          </div>
        )
        break

      case 'Market Opportunities':
        page = (
          <div className="grid gap-4 xl:grid-cols-2">
            {data.insights
              .filter(x => x.category === 'Opportunity')
              .map(x => (
                <InsightCard key={x.id} insight={x}/>
              ))}

            {!data.metrics.opportunities && (
              <Empty>No evidence-backed opportunities detected.</Empty>
            )}
          </div>
        )
        break

      case 'Alerts':
        page = <Alerts data={data} run={run}/>
        break

      case 'Ask AI':
        page = <Ask config={config}/>
        break

      case 'Reports':
        page = <Reports/>
        break
    }
  }

  return (
    <div className="app-shell">

      {/* SIDEBAR */}

      <aside className={`sidebar ${menu ? 'sidebar-open' : ''}`}>

        <div className="brand">
          <div className="brand-icon">
            <ScanSearch size={25}/>
          </div>

          <div>
            <strong>
              MarketIntel <span>AI</span>
            </strong>
            <small>Decision intelligence</small>
          </div>

          <button
            className="mobile-close"
            aria-label="Close navigation"
            onClick={() => setMenu(false)}
          >
            <X/>
          </button>
        </div>

        <nav>
          {nav.map(([label, Icon]) => (
            <button
              key={label}
              className={active === label ? 'nav-active' : ''}
              onClick={() => navigate(label)}
            >
              <Icon size={18}/>
              <span>{label}</span>

              {label === 'Alerts' && unread > 0 && (
                <span className="nav-count">{unread}</span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <ShieldCheck size={18}/>
          <div>
            <strong>Evidence mode</strong>
            <p>Source-linked observations</p>
          </div>
        </div>

      </aside>

      {menu && (
        <button
          className="overlay"
          aria-label="Close navigation"
          onClick={() => setMenu(false)}
        />
      )}

      {/* MAIN CONTENT */}

      <main className="main-area">

        <header className="topbar">
          <div className="flex items-center gap-3">

            <button
              className="menu-button"
              aria-label="Open navigation"
              onClick={() => setMenu(true)}
            >
              <Menu/>
            </button>

            <div>
              <p className="muted">Competitive intelligence workspace</p>
              <h1>{active}</h1>
            </div>
          </div>

          <div className="flex items-center gap-2">

            <Badge tone={data?.sample_data ? 'amber' : 'green'}>
              {data?.sample_data
                ? 'Simulated data'
                : data
                  ? 'Live-mode observations'
                  : 'Connecting'}
            </Badge>

            <button
              className="icon-button"
              aria-label="Open alerts"
              onClick={() => navigate('Alerts')}
            >
              <Bell size={19}/>
            </button>

            <button
              className="icon-button"
              aria-label="Settings"
              onClick={() => navigate('Settings')}
            >
              <Settings size={19}/>
            </button>

          </div>
        </header>

        <div className="content">

          <div className="page-heading">
            <div>
              <div className="eyebrow">
                <span/> MARKET INTELLIGENCE
              </div>

              <h2>
                {active === 'Overview'
                  ? 'Your market at a glance'
                  : active}
              </h2>

              <p>
                Last completed scan · {time(data?.scans[0]?.completed_at)}
              </p>
            </div>

            <div className="flex gap-2 flex-wrap">

              <button
                disabled={busy}
                className="secondary"
                onClick={refresh}
              >
                <RefreshCw size={16}/>
                Refresh
              </button>

              <button
                disabled={busy || !data}
                className="primary"
                onClick={() => run('/scans')}
              >
                <ScanSearch size={17}/>
                {busy
                  ? 'Working…'
                  : data?.sample_data
                    ? 'Run demo scan'
                    : 'Run scan'}
              </button>

            </div>
          </div>

          {error && (
            <div className="error">
              <AlertTriangle size={18}/>
              {error}

              {!data && (
                <button
                  onClick={() => navigate('Settings')}
                  className="secondary"
                >
                  Settings
                </button>
              )}
            </div>
          )}

          {notice && (
            <div className="notice" role="status">
              {notice}

              <button
                aria-label="Dismiss"
                onClick={() => setNotice('')}
              >
                <X size={16}/>
              </button>
            </div>
          )}

          {page || <Empty>Loading MarketIntel…</Empty>}

          <footer>
            MarketIntel AI · {data?.sample_data
              ? 'Simulated observations'
              : 'Recorded observations'}
            · Last scan {time(data?.scans[0]?.completed_at)}
          </footer>

        </div>
      </main>
    </div>
  )
}

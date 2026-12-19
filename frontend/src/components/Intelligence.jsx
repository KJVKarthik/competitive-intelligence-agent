import { useState } from 'react'
import { ArrowUpRight, ChevronDown, Check, ExternalLink, FileDown } from 'lucide-react'
import { AreaChart, Area, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar, Legend, PieChart, Pie, Cell } from 'recharts'

export const money = value => value == null ? '—' : new Intl.NumberFormat('en-IN', {style:'currency',currency:'INR', maximumFractionDigits: 2}).format(value)
export const time = value => value ? new Date(value).toLocaleString('en-IN', {timeZone:'Asia/Kolkata', dateStyle:'medium', timeStyle:'short'}) : 'No scans yet'
export const productName = p => `${p.brand} ${p.model}`
const colors = ['#22d3ee','#a78bfa','#fbbf24','#34d399','#fb7185','#60a5fa']
const chartTooltip = { background: '#111827', border: '1px solid #334155', borderRadius: 12, color: '#e2e8f0' }

export function Panel({title, subtitle, action, children, className=''}) {
  return <section className={`panel ${className}`}><header className="panel-header"><div><h3>{title}</h3>{subtitle && <p>{subtitle}</p>}</div>{action}</header>{children}</section>
}

export function Badge({children, tone='cyan'}) { return <span className={`badge badge-${tone}`}>{children}</span> }
export function Empty({children='No observations available yet.'}) { return <div className="empty">{children}</div> }

export function EvidenceList({sources = []}) {
  return <details className="evidence"><summary><span>Supporting evidence ({sources.length})</span><ChevronDown size={15}/></summary><div className="evidence-scroll">{sources.length ? sources.map(e => <article key={e.id} className="evidence-item"><div className="flex flex-wrap items-center gap-2"><Badge tone={e.kind==='review'?'violet':'cyan'}>{e.kind}</Badge><strong>{e.competitor}</strong>{e.sample_data && <Badge tone="amber">Simulated</Badge>}</div><p>{e.detail}</p><div className="flex flex-wrap items-center gap-3 text-xs text-slate-500"><span>{time(e.observed_at)} IST</span>{e.sample_data ? <span>Fixture · {e.id.slice(0,8)}</span> : <a href={e.source_url} target="_blank" rel="noreferrer" className="link">Source <ExternalLink size={12}/></a>}</div></article>) : <Empty>No linked evidence.</Empty>}</div></details>
}

export function InsightCard({insight}) {
  const tone = insight.category === 'Opportunity' ? 'green' : insight.category === 'Threat' ? 'rose' : 'violet'
  return <article className="insight-card"><div className="flex items-center justify-between gap-3"><Badge tone={tone}>{insight.category}</Badge><span className="text-xs text-slate-400">{insight.confidence} confidence</span></div><h4>{insight.title}</h4><div className="insight-part"><span>Observed fact</span><p>{insight.fact}</p></div><div className="insight-part"><span>Interpretation</span><p>{insight.interpretation}</p></div><div className="insight-part action"><span>Recommended action</span><p>{insight.action}</p></div><EvidenceList sources={insight.evidence}/></article>
}

export function Trend({data, products, competitors}) {
  const [selected, setSelected] = useState('')
  const id = products.some(p => p.id===selected) ? selected : products.find(p=>data[p.id]?.length)?.id || products[0]?.id
  const points = data[id] || []
  return <Panel title="Competitor price trend" subtitle="Daily lowest observed in-stock listing · regular prices" action={<select aria-label="Trend product" value={id || ''} onChange={e=>setSelected(e.target.value)}>{products.map(p=><option key={p.id} value={p.id}>{productName(p)}</option>)}</select>}><div className="chart">{points.length ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={points}><defs>{competitors.map((c,i)=><linearGradient key={c.id} id={`g${i}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={colors[i%colors.length]} stopOpacity={.25}/><stop offset="1" stopColor={colors[i%colors.length]} stopOpacity={0}/></linearGradient>)}</defs><CartesianGrid stroke="#ffffff0b" vertical={false}/><XAxis dataKey="date" axisLine={false} tickLine={false} tick={{fill:'#8290a5',fontSize:11}} tickFormatter={x=>x.slice(5)}/><YAxis axisLine={false} tickLine={false} tick={{fill:'#8290a5',fontSize:11}} tickFormatter={x=>`₹${Math.round(x/1000)}k`} domain={['auto','auto']}/><Tooltip contentStyle={chartTooltip} formatter={money}/><Legend/>{competitors.filter(c=>c.active).map((c,i)=><Area key={c.id} type="monotone" dataKey={c.name} stroke={colors[i%colors.length]} strokeWidth={2} fill={`url(#g${i})`} connectNulls={false}/>)}</AreaChart></ResponsiveContainer> : <Empty>No price history for this variant.</Empty>}</div></Panel>
}

export function SentimentCharts({data}) {
  const sentimentColors = ['#34d399','#94a3b8','#fb7185']
  return <div className="grid gap-5 xl:grid-cols-2"><Panel title="Review sentiment" subtitle={`${data.total} recorded reviews · rating-based`}><div className="chart">{data.total ? <ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={data.distribution} dataKey="value" nameKey="name" innerRadius="59%" outerRadius="82%" paddingAngle={3}>{data.distribution.map((s,i)=><Cell key={s.name} fill={sentimentColors[i]} stroke="none"/>)}</Pie><Tooltip contentStyle={chartTooltip}/><Legend/></PieChart></ResponsiveContainer> : <Empty/>}</div></Panel><Panel title="Sentiment by marketplace" subtitle="Count of reviews in the observed sample"><div className="chart">{data.total ? <ResponsiveContainer width="100%" height="100%"><BarChart data={data.by_competitor}><CartesianGrid stroke="#ffffff0b" vertical={false}/><XAxis dataKey="competitor" tick={{fill:'#8290a5',fontSize:11}}/><YAxis allowDecimals={false} tick={{fill:'#8290a5',fontSize:11}}/><Tooltip contentStyle={chartTooltip}/><Legend/>{['Positive','Neutral','Negative'].map((s,i)=><Bar key={s} dataKey={s} stackId="a" fill={sentimentColors[i]}/>)}</BarChart></ResponsiveContainer> : <Empty/>}</div></Panel></div>
}

export function ComparisonTable({rows, competitors}) {
  return <div className="table-wrap"><table><thead><tr><th>Matched product</th>{competitors.filter(c=>c.active).map(c=><th key={c.id}>{c.name}</th>)}<th>Price advantage</th></tr></thead><tbody>{rows.map(r=><tr key={r.product.id}><td><strong>{productName(r.product)}</strong><p className="muted">{r.product.ram_gb} GB RAM · {r.product.storage_gb} GB</p></td>{competitors.filter(c=>c.active).map(c=>{const x=r.listings.find(l=>l.competitor===c.name);return <td key={c.id}>{x?<><strong>{money(x.price)}</strong><span className="muted block">{x.discount_percent!=null?`${x.discount_percent}% off MRP`:''}</span><Badge tone={x.availability==='in_stock'?'green':'amber'}>{x.availability.replaceAll('_',' ')}</Badge>{x.conditional_offer && <p className="muted mt-1">{x.conditional_offer}</p>}<EvidenceList sources={[x.evidence]}/></>:<span className="muted">No observation</span>}</td>})}<td>{r.cheapest?<><Badge tone="green">{r.cheapest}</Badge><p>{money(r.gap)} · {r.gap_percent}%</p></>:r.gap===0?'Tied':'Insufficient in-stock offers'}</td></tr>)}</tbody></table>{!rows.length && <Empty/>}</div>
}

export function Changes({items}) {
  return <div className="stack">{items.length ? items.map(c=><article className="record" key={c.id}><div className="flex items-center justify-between gap-3"><div><strong>{c.product}</strong><p className="muted">{c.competitor}</p></div><Badge tone={c.percent<0?'green':c.percent>0?'rose':'cyan'}>{c.percent>0?'+':''}{c.percent}%</Badge></div><p className="text-sm mt-2 text-slate-300">{money(c.previous_price)} <ArrowUpRight size={13} className="inline"/> {money(c.current_price)}</p>{c.availability_changed&&<p className="muted">Availability changed · {c.availability.replaceAll('_',' ')}</p>}{c.offer_changed&&<p className="muted">Offer changed · {c.offer||'removed'}</p>}<EvidenceList sources={c.evidence}/></article>):<Empty>No changes between the latest observations.</Empty>}</div>
}

export function downloadReport(report) {
  const url=URL.createObjectURL(new Blob([report.content],{type:'text/markdown;charset=utf-8'})); const a=document.createElement('a');a.href=url;a.download=`marketintel-${report.created_at.slice(0,10)}-${report.id.slice(0,8)}.md`;a.click();URL.revokeObjectURL(url)
}

export function ReportButton({report}) { return <button className="secondary" onClick={()=>downloadReport(report)}><FileDown size={16}/> Download</button> }

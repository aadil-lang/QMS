import { useEffect, useState } from 'react';
import { 
  Download, Filter, Loader2, FileText, TrendingUp, AlertTriangle, 
  CheckCircle, Clock, PieChart as PieChartIcon, BarChart3, List
} from 'lucide-react';
import { 
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, 
  CartesianGrid, Tooltip, Legend, ResponsiveContainer 
} from 'recharts';
import { clsx } from 'clsx';
import { reportsApi } from '../api/complaintsApi';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4', '#14b8a6', '#f43f5e'];
const RISK_COLORS: Record<string, string> = { LOW: '#10b981', MEDIUM: '#f59e0b', HIGH: '#f97316', CRITICAL: '#ef4444', UNASSIGNED: '#64748b' };

function KPICard({ title, value, icon: Icon, colorClass }: any) {
  return (
    <div className="card p-5 flex items-center gap-4 bg-slate-900 border border-slate-800 relative overflow-hidden">
      <div className={clsx("absolute -right-4 -top-4 w-16 h-16 rounded-full opacity-10 blur-xl", colorClass)} />
      <div className={clsx("p-3 rounded-xl bg-slate-800/50", colorClass)}>
        <Icon size={24} />
      </div>
      <div>
        <p className="text-sm font-semibold text-slate-400">{title}</p>
        <p className="text-2xl font-bold text-slate-100">{value}</p>
      </div>
    </div>
  );
}

function ReportCard({ title, icon: Icon, children, className = "" }: any) {
  return (
    <div className={clsx("card bg-slate-900 border border-slate-800 flex flex-col", className)}>
      <div className="flex items-center gap-2 p-4 border-b border-slate-800/50">
        <Icon size={16} className="text-slate-400" />
        <h3 className="text-sm font-bold text-slate-200">{title}</h3>
      </div>
      <div className="p-5 flex-1 flex flex-col">
        {children}
      </div>
    </div>
  );
}

export default function Reports() {
  const [filters, setFilters] = useState({
    start_date: '',
    end_date: '',
    product_id: '',
    batch_number: '',
    category: '',
    risk_level: '',
    status: ''
  });
  const [activeFilters, setActiveFilters] = useState(filters);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    reportsApi.getDashboard(activeFilters)
      .then(res => setData(res.data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, [activeFilters]);

  const handleApplyFilters = () => setActiveFilters(filters);
  
  const handleClearFilters = () => {
    const empty = { start_date: '', end_date: '', product_id: '', batch_number: '', category: '', risk_level: '', status: '' };
    setFilters(empty);
    setActiveFilters(empty);
  };

  const handleExportCSV = (tableData: any[], filename: string) => {
    if (!tableData || !tableData.length) return;
    const headers = Object.keys(tableData[0]).join(',');
    const rows = tableData.map(row => 
      Object.values(row).map(v => typeof v === 'string' ? `"${v.replace(/"/g, '""')}"` : v).join(',')
    );
    const csv = [headers, ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-200px)]">
        <Loader2 size={32} className="animate-spin text-brand-500" />
      </div>
    );
  }

  const { kpis, trends, categories, products, batches, risks, root_causes, capa, statuses } = data || {};

  // Construct Human Review data for Report 6
  const pendingReview = statuses?.find((s: any) => s.name === 'UNDER_REVIEW')?.count || 0;
  const reviewed = (statuses?.find((s: any) => s.name === 'INVESTIGATING')?.count || 0) + 
                   (statuses?.find((s: any) => s.name === 'RESOLVED')?.count || 0) + 
                   (statuses?.find((s: any) => s.name === 'CLOSED')?.count || 0);
  
  const humanReviewData = [
    { name: 'Pending Review', count: pendingReview },
    { name: 'Reviewed', count: reviewed },
    { name: 'Other', count: kpis?.total_complaints - (pendingReview + reviewed) || 0 }
  ].filter(d => d.count > 0);

  return (
    <div className="space-y-6 animate-fade-in max-w-[1600px] mx-auto pb-10">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Reports & Analytics</h1>
          <p className="text-slate-400 text-sm mt-1">Management insights and AI quality analytics</p>
        </div>
      </div>

      {/* Global Filters */}
      <div className="card p-4 bg-slate-900 border border-slate-800">
        <div className="flex items-center gap-2 mb-4 text-sm font-semibold text-slate-300">
          <Filter size={16} /> Global Filters
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
          <input type="date" className="input text-xs" value={filters.start_date} onChange={e => setFilters(f => ({ ...f, start_date: e.target.value }))} title="Start Date" />
          <input type="date" className="input text-xs" value={filters.end_date} onChange={e => setFilters(f => ({ ...f, end_date: e.target.value }))} title="End Date" />
          <input type="text" placeholder="Batch Number" className="input text-xs" value={filters.batch_number} onChange={e => setFilters(f => ({ ...f, batch_number: e.target.value }))} />
          <select className="input text-xs" value={filters.category} onChange={e => setFilters(f => ({ ...f, category: e.target.value }))}>
            <option value="">All Categories</option>
            <option value="Packaging">Packaging</option>
            <option value="Physical Defect">Physical Defect</option>
            <option value="Labeling">Labeling</option>
            <option value="Contamination">Contamination</option>
            <option value="Adverse Event">Adverse Event</option>
            <option value="Efficacy">Efficacy</option>
          </select>
          <select className="input text-xs" value={filters.risk_level} onChange={e => setFilters(f => ({ ...f, risk_level: e.target.value }))}>
            <option value="">All Risks</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="CRITICAL">Critical</option>
          </select>
          <select className="input text-xs" value={filters.status} onChange={e => setFilters(f => ({ ...f, status: e.target.value }))}>
            <option value="">All Statuses</option>
            <option value="UPLOADED">Uploaded</option>
            <option value="AI_ANALYZED">AI Analyzed</option>
            <option value="UNDER_REVIEW">Under Review</option>
            <option value="INVESTIGATING">Investigating</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
          <div className="flex gap-2">
            <button onClick={handleApplyFilters} className="btn-primary text-xs flex-1 py-1">Apply</button>
            <button onClick={handleClearFilters} className="btn-ghost bg-slate-800 text-xs px-2">Clear</button>
          </div>
        </div>
      </div>

      {loading && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 backdrop-blur-sm">
          <Loader2 size={32} className="animate-spin text-brand-500" />
        </div>
      )}

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KPICard title="Total Complaints" value={kpis?.total_complaints || 0} icon={FileText} colorClass="text-blue-400 bg-blue-500" />
        <KPICard title="Critical Complaints" value={kpis?.critical_complaints || 0} icon={AlertTriangle} colorClass="text-red-400 bg-red-500" />
        <KPICard title="Needs Human Review" value={kpis?.needs_review || 0} icon={Clock} colorClass="text-orange-400 bg-orange-500" />
        <KPICard title="Open Complaints" value={kpis?.open_complaints || 0} icon={BarChart3} colorClass="text-brand-400 bg-brand-500" />
        <KPICard title="Closed Complaints" value={kpis?.closed_complaints || 0} icon={CheckCircle} colorClass="text-emerald-400 bg-emerald-500" />
      </div>

      {/* Charts Section 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Report 1: Complaint Trend */}
        <ReportCard title="Complaint Volume Trend" icon={TrendingUp} className="lg:col-span-2">
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" stroke="#64748b" tick={{ fill: '#64748b', fontSize: 12 }} />
                <YAxis stroke="#64748b" tick={{ fill: '#64748b', fontSize: 12 }} allowDecimals={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '0.5rem' }} 
                  itemStyle={{ color: '#e2e8f0' }} 
                />
                <Line type="monotone" dataKey="count" name="Complaints" stroke="#3b82f6" strokeWidth={3} dot={{ r: 4, fill: '#3b82f6' }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ReportCard>

        {/* Report 2: Category Distribution */}
        <ReportCard title="Category Distribution" icon={PieChartIcon}>
          <div className="h-64 w-full flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categories}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="count"
                >
                  {categories?.map((_: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '0.5rem' }} 
                  itemStyle={{ color: '#e2e8f0' }} 
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </ReportCard>
      </div>

      {/* Charts Section 2 (AI Analytics) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Report 5: AI Risk Distribution */}
        <ReportCard title="AI Risk Distribution" icon={AlertTriangle}>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={risks} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" stroke="#64748b" tick={{ fill: '#64748b', fontSize: 12 }} allowDecimals={false} />
                <YAxis dataKey="name" type="category" stroke="#64748b" tick={{ fill: '#64748b', fontSize: 10 }} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '0.5rem' }} 
                  cursor={{ fill: '#1e293b' }}
                />
                <Bar dataKey="count" name="Complaints" radius={[0, 4, 4, 0]}>
                  {risks?.map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={RISK_COLORS[entry.name] || COLORS[0]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ReportCard>
      </div>

      {/* Charts Section 3 (More Analytics) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Report 6: Human Review Summary */}
        <ReportCard title="Human Review Summary" icon={PieChartIcon}>
          <div className="h-64 w-full flex items-center justify-center relative">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={humanReviewData}
                  cx="50%"
                  cy="50%"
                  innerRadius={70}
                  outerRadius={90}
                  paddingAngle={5}
                  dataKey="count"
                >
                  {humanReviewData.map((_: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={['#f59e0b', '#10b981', '#64748b'][index % 3]} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '0.5rem' }} 
                  itemStyle={{ color: '#e2e8f0' }} 
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none pb-4">
              <span className="text-3xl font-bold text-slate-200">{pendingReview}</span>
              <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Pending</span>
            </div>
          </div>
        </ReportCard>

        {/* Report 7: Root Cause Analysis */}
        <ReportCard title="AI Root Cause Analysis" icon={BarChart3}>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={root_causes} layout="vertical" margin={{ left: 50 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" stroke="#64748b" tick={{ fill: '#64748b', fontSize: 12 }} allowDecimals={false} />
                <YAxis dataKey="name" type="category" stroke="#64748b" tick={{ fill: '#64748b', fontSize: 11 }} width={120} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '0.5rem' }} 
                  cursor={{ fill: '#1e293b' }}
                />
                <Bar dataKey="count" name="Frequency" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ReportCard>
      </div>

      {/* Detailed Tables */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Report 3: Product-wise Complaints */}
        <ReportCard title="Product-wise Complaints" icon={List}>
          <div className="flex justify-end mb-3">
            <button onClick={() => handleExportCSV(products, 'product_complaints')} className="btn-ghost text-xs bg-slate-800">
              <Download size={14} /> Export CSV
            </button>
          </div>
          <div className="overflow-x-auto flex-1 border border-slate-800 rounded-lg">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-900 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Product Name</th>
                  <th className="px-4 py-3 text-center">Total</th>
                  <th className="px-4 py-3 text-center">Critical</th>
                  <th className="px-4 py-3 text-center">Review</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {products?.length ? products.map((p: any) => (
                  <tr key={p.id} className="hover:bg-slate-800/50">
                    <td className="px-4 py-3 font-medium text-slate-200">{p.name}</td>
                    <td className="px-4 py-3 text-center text-slate-300">{p.count}</td>
                    <td className="px-4 py-3 text-center text-red-400">{p.critical}</td>
                    <td className="px-4 py-3 text-center text-orange-400">{p.review}</td>
                  </tr>
                )) : (
                  <tr><td colSpan={4} className="px-4 py-8 text-center text-slate-500">No data available</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </ReportCard>

        {/* Report 4: Batch Analysis */}
        <ReportCard title="Batch Analysis" icon={List}>
          <div className="flex justify-end mb-3">
            <button onClick={() => handleExportCSV(batches, 'batch_analysis')} className="btn-ghost text-xs bg-slate-800">
              <Download size={14} /> Export CSV
            </button>
          </div>
          <div className="overflow-x-auto flex-1 border border-slate-800 rounded-lg">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-900 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Batch Number</th>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3 text-center">Total</th>
                  <th className="px-4 py-3 text-center">Critical</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {batches?.length ? batches.map((b: any) => (
                  <tr key={b.batch} className="hover:bg-slate-800/50">
                    <td className="px-4 py-3 font-mono text-slate-200">{b.batch}</td>
                    <td className="px-4 py-3 text-slate-400 truncate max-w-[120px]">{b.product}</td>
                    <td className="px-4 py-3 text-center text-slate-300 font-bold">{b.count}</td>
                    <td className="px-4 py-3 text-center text-red-400">{b.critical}</td>
                  </tr>
                )) : (
                  <tr><td colSpan={4} className="px-4 py-8 text-center text-slate-500">No data available</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </ReportCard>

        {/* Report 8: CAPA Insights */}
        <ReportCard title="AI CAPA Insights" icon={List} className="lg:col-span-2">
          <div className="flex justify-end mb-3">
            <button onClick={() => handleExportCSV(capa, 'capa_insights')} className="btn-ghost text-xs bg-slate-800">
              <Download size={14} /> Export CSV
            </button>
          </div>
          <div className="overflow-x-auto border border-slate-800 rounded-lg max-h-64">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-900 text-xs uppercase text-slate-400 border-b border-slate-800 sticky top-0 shadow-sm z-10">
                <tr>
                  <th className="px-4 py-3 w-3/4">Recommended Action</th>
                  <th className="px-4 py-3 text-center w-1/4">Frequency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {capa?.length ? capa.map((c: any, i: number) => (
                  <tr key={i} className="hover:bg-slate-800/50">
                    <td className="px-4 py-3 text-slate-300">{c.name}</td>
                    <td className="px-4 py-3 text-center">
                      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-brand-500/10 text-brand-400">
                        {c.count} instances
                      </span>
                    </td>
                  </tr>
                )) : (
                  <tr><td colSpan={2} className="px-4 py-8 text-center text-slate-500">No data available</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </ReportCard>
        
      </div>
    </div>
  );
}

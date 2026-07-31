import { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import {
  FileText, ShieldAlert, Clock, Activity, ArrowRight,
  RefreshCw, CheckCircle, AlertTriangle, Sparkles
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer,
  BarChart, Bar, PieChart, Pie, Cell
} from 'recharts';
import type { AppDispatch, RootState } from '../store';
import { fetchComplaints, fetchDashboardStats } from '../features/historySlice';
import RiskBadge from '../components/RiskBadge';
import StatusChip from '../components/StatusChip';

const COLORS = ['#10b981', '#f59e0b', '#ef4444', '#3b82f6'];

// Mock Data for Charts
const trendData = [
  { name: 'Mon', count: 12 }, { name: 'Tue', count: 19 }, { name: 'Wed', count: 15 },
  { name: 'Thu', count: 22 }, { name: 'Fri', count: 28 }, { name: 'Sat', count: 14 }, { name: 'Sun', count: 8 }
];

const riskData = [
  { name: 'Low', value: 45 }, { name: 'Medium', value: 30 }, { name: 'High', value: 15 }, { name: 'Critical', value: 10 }
];

const categoryData = [
  { name: 'Packaging', count: 40 }, { name: 'Product Quality', count: 25 }, 
  { name: 'Adverse Event', count: 15 }, { name: 'Efficacy', count: 20 }
];

const productData = [
  { name: 'Testamol 500', count: 45 }, { name: 'Pharmazol IV', count: 32 }, 
  { name: 'Immunex Cap', count: 23 }
];

function StatCard({ title, value, icon: Icon, color, trend }: { title: string; value: string | number; icon: any; color: string; trend?: string }) {
  return (
    <div className="card p-5 relative overflow-hidden group hover:border-slate-700 transition-colors">
      <div className={`absolute top-0 right-0 p-4 opacity-10 transition-transform group-hover:scale-110 group-hover:-rotate-12 ${color.replace('text-', 'text-')}`}>
        <Icon size={64} />
      </div>
      <div className="relative z-10">
        <p className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1">{title}</p>
        <div className="flex items-end gap-3">
          <p className="text-3xl font-black text-slate-100">{value}</p>
          {trend && <span className="text-xs font-medium text-emerald-400 mb-1">{trend}</span>}
        </div>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const { items, loading, dashboardStats } = useSelector((state: RootState) => state.history);

  useEffect(() => {
    dispatch(fetchDashboardStats());
    dispatch(fetchComplaints({ page: 1, size: 5, sort_by: 'created_at', sort_desc: true }));
  }, [dispatch]);

  // Derived mock stats for new KPI cards if backend stats don't cover everything
  const total = dashboardStats.total || 0;
  const critical = dashboardStats.critical || 0;
  const openComplaints = Math.max(0, total - 12); // Mock
  const needsReview = dashboardStats.pendingReview || 0;
  const closed = 12; // Mock
  const avgResolution = '4.2 Days'; // Mock

  return (
    <div className="space-y-6 animate-fade-in max-w-[1600px] mx-auto pb-10">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Quality Operations Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">What requires your attention today?</p>
        </div>
        <button
          onClick={() => { dispatch(fetchDashboardStats()); dispatch(fetchComplaints({ page: 1, size: 5 })); }}
          className="btn-ghost text-xs bg-slate-900 border border-slate-800"
        >
          <RefreshCw size={14} /> Refresh Data
        </button>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard title="Total Complaints" value={loading ? '-' : total} icon={FileText} color="text-slate-400" trend="+5% this week" />
        <StatCard title="Open Complaints" value={loading ? '-' : openComplaints} icon={Activity} color="text-blue-400" />
        <StatCard title="Critical" value={loading ? '-' : critical} icon={AlertTriangle} color="text-red-500" />
        <StatCard title="Needs Review" value={loading ? '-' : needsReview} icon={Clock} color="text-orange-400" />
        <StatCard title="Closed" value={loading ? '-' : closed} icon={CheckCircle} color="text-emerald-500" />
        <StatCard title="Avg Resolution" value={loading ? '-' : avgResolution} icon={Activity} color="text-brand-400" trend="-12% faster" />
      </div>

      {/* Main Grid Area */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        
        {/* Left Column (Charts) - spans 2 cols */}
        <div className="xl:col-span-2 space-y-6">
          {/* Main Trend Chart */}
          <div className="card p-5">
            <h2 className="text-sm font-bold text-slate-200 mb-6">Complaint Trend (Last 7 Days)</h2>
            <div className="h-[250px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="name" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                  <RechartsTooltip 
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '8px', fontSize: '12px' }}
                    itemStyle={{ color: '#e2e8f0' }}
                  />
                  <Area type="monotone" dataKey="count" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorCount)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Secondary Charts Row */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="card p-5">
              <h2 className="text-sm font-bold text-slate-200 mb-6">Risk Distribution</h2>
              <div className="h-[200px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={riskData} innerRadius={60} outerRadius={80} paddingAngle={5} dataKey="value">
                      {riskData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <RechartsTooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '8px', fontSize: '12px' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <h2 className="text-sm font-bold text-slate-200 mb-6">Complaints by Category</h2>
              <div className="h-[200px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={categoryData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} tickLine={false} axisLine={false} />
                    <YAxis stroke="#64748b" fontSize={10} tickLine={false} axisLine={false} />
                    <RechartsTooltip cursor={{ fill: '#1e293b' }} contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '8px', fontSize: '12px' }} />
                    <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-5">
              <h2 className="text-sm font-bold text-slate-200 mb-6">Top Products</h2>
              <div className="h-[200px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={productData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="name" stroke="#64748b" fontSize={10} tickLine={false} axisLine={false} />
                    <YAxis stroke="#64748b" fontSize={10} tickLine={false} axisLine={false} />
                    <RechartsTooltip cursor={{ fill: '#1e293b' }} contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: '8px', fontSize: '12px' }} />
                    <Bar dataKey="count" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column (Insights & Actions) */}
        <div className="space-y-6">
          
          {/* Aegis AI Insights */}
          <div className="card relative overflow-hidden bg-gradient-to-br from-brand-900/40 to-slate-900 border-brand-500/20">
            <div className="absolute top-0 right-0 p-4 opacity-5 pointer-events-none">
              <Sparkles size={120} className="text-brand-400" />
            </div>
            <div className="p-5 relative z-10">
              <div className="flex items-center gap-2 mb-4">
                <div className="p-1.5 rounded-lg bg-brand-500/20 text-brand-400">
                  <Sparkles size={16} />
                </div>
                <h2 className="text-sm font-bold text-brand-400">Aegis AI Insights</h2>
              </div>
              <ul className="space-y-3">
                <li className="p-3 bg-slate-900/60 rounded-lg border border-brand-500/10 text-sm text-slate-300 leading-relaxed shadow-sm">
                  <strong className="text-brand-300 block mb-1">Anomaly Detected</strong>
                  Packaging complaints increased by 12% this month across product line A.
                </li>
                <li className="p-3 bg-slate-900/60 rounded-lg border border-orange-500/20 text-sm text-slate-300 leading-relaxed shadow-sm">
                  <strong className="text-orange-400 block mb-1">Action Required</strong>
                  Three high-severity complaints require immediate human review.
                </li>
                <li className="p-3 bg-slate-900/60 rounded-lg border border-brand-500/10 text-sm text-slate-300 leading-relaxed shadow-sm">
                  <strong className="text-brand-300 block mb-1">Trend Watch</strong>
                  Overall complaint volume is trending upward compared to last quarter.
                </li>
              </ul>
            </div>
          </div>

          {/* Pending Actions / Recent */}
          <div className="card flex flex-col h-[calc(100%-350px)] min-h-[350px]">
            <div className="flex items-center justify-between p-5 border-b border-slate-800">
              <h2 className="text-sm font-bold text-slate-200">Pending Actions</h2>
              <button onClick={() => navigate('/complaints')} className="text-xs font-semibold text-brand-400 hover:text-brand-300 flex items-center gap-1">
                View All <ArrowRight size={14} />
              </button>
            </div>
            <div className="p-2 flex-1 overflow-y-auto">
              {loading ? (
                <div className="p-4 text-center text-xs text-slate-500">Loading actions...</div>
              ) : items.length === 0 ? (
                <div className="p-4 text-center text-xs text-slate-500">No pending actions.</div>
              ) : (
                <ul className="space-y-1">
                  {items.slice(0, 5).map((c: any) => (
                    <li key={c.id}>
                      <button 
                        onClick={() => navigate(`/complaint/${c.id}`)}
                        className="w-full text-left p-3 hover:bg-slate-800/50 rounded-lg transition-colors group flex items-start gap-3"
                      >
                        <div className="mt-0.5">
                          {c.status === 'NEEDS_HUMAN_REVIEW' ? (
                            <div className="w-2 h-2 rounded-full bg-orange-400" />
                          ) : (
                            <div className="w-2 h-2 rounded-full bg-brand-400" />
                          )}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between mb-1">
                            <span className="font-mono text-xs font-semibold text-slate-200">
                              {c.complaint_number || c.id?.slice(0, 8).toUpperCase()}
                            </span>
                            <span className="text-[10px] text-slate-500">{c.created_at ? format(new Date(c.created_at), 'MMM dd') : ''}</span>
                          </div>
                          <p className="text-xs text-slate-400 truncate">
                            {c.complaint_type || 'General Review'}
                          </p>
                        </div>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}

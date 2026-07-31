import { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import {
  Search, ChevronLeft, ChevronRight, RefreshCw, Filter,
  FileText, X, ArrowUpDown, Eye, CheckCircle2, AlertCircle
} from 'lucide-react';
import { clsx } from 'clsx';
import type { AppDispatch, RootState } from '../store';
import { fetchComplaints, setPage, setFilters, clearFilters } from '../features/historySlice';
import RiskBadge from '../components/RiskBadge';
import StatusChip from '../components/StatusChip';

const QUICK_FILTERS = [
  { label: 'All', value: '' },
  { label: 'Submitted', value: 'SUBMITTED' },
  { label: 'AI Processing', value: 'AI_PROCESSING' },
  { label: 'Needs Human Review', value: 'NEEDS_HUMAN_REVIEW' },
  { label: 'Under Investigation', value: 'UNDER_INVESTIGATION' },
  { label: 'Closed', value: 'CLOSED' }
];

const SEVERITY_OPTIONS = ['', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'];

function SkeletonRow() {
  return (
    <tr className="border-b border-slate-800">
      {[...Array(9)].map((_, i) => (
        <td key={i} className="px-4 py-4">
          <div className="h-4 bg-slate-800 rounded animate-pulse" style={{ width: `${50 + (i % 3) * 15}%` }} />
        </td>
      ))}
    </tr>
  );
}

export default function Complaints() {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const { items, total, page, size, loading, filters } = useSelector((s: RootState) => s.history);
  
  const [localSearch, setLocalSearch] = useState(filters.search);
  const [activeTab, setActiveTab] = useState(filters.status || '');

  const totalPages = Math.ceil(total / size);

  useEffect(() => {
    dispatch(fetchComplaints({
      page,
      size,
      sort_by: filters.sort_by,
      sort_desc: filters.sort_desc,
      complaint_number: filters.search || undefined,
      status: filters.status || undefined,
      severity: filters.severity || undefined,
    }));
  }, [dispatch, page, filters]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    dispatch(setFilters({ search: localSearch }));
  };

  const handleQuickFilter = (status: string) => {
    setActiveTab(status);
    dispatch(setFilters({ status, page: 1 }));
  };

  const toggleSort = (field: string) => {
    if (filters.sort_by === field) {
      dispatch(setFilters({ sort_desc: !filters.sort_desc }));
    } else {
      dispatch(setFilters({ sort_by: field, sort_desc: true }));
    }
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-[1600px] mx-auto">
      {/* Header */}
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Complaints</h1>
          <p className="text-slate-400 text-sm mt-1">Manage and track all customer complaints</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => dispatch(fetchComplaints({ page, size, sort_by: filters.sort_by, sort_desc: filters.sort_desc }))}
            className="btn-ghost text-xs bg-slate-900 border border-slate-800"
          >
            <RefreshCw size={14} /> Refresh Data
          </button>
        </div>
      </div>

      {/* Quick Filters Tab Bar */}
      <div className="flex items-center gap-1 border-b border-slate-800 overflow-x-auto pb-px">
        {QUICK_FILTERS.map((f) => (
          <button
            key={f.label}
            onClick={() => handleQuickFilter(f.value)}
            className={clsx(
              'px-4 py-2.5 text-sm font-medium border-b-2 whitespace-nowrap transition-colors',
              activeTab === f.value 
                ? 'border-brand-500 text-brand-400' 
                : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
            )}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <form onSubmit={handleSearch} className="flex items-center gap-2 flex-1 min-w-[300px] max-w-md">
          <div className="relative flex-1">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={localSearch}
              onChange={e => setLocalSearch(e.target.value)}
              placeholder="Search by Complaint ID or Customer..."
              className="input pl-9 py-2 text-sm bg-slate-900/50"
            />
          </div>
          <button type="submit" className="btn-primary py-2 px-4 shadow-sm">
            Search
          </button>
        </form>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-sm">
            <Filter size={14} className="text-slate-500" />
            <span className="text-slate-400">Severity:</span>
            <select
              value={filters.severity}
              onChange={e => dispatch(setFilters({ severity: e.target.value, page: 1 }))}
              className="input text-xs py-1.5 w-32 bg-slate-900/50"
            >
              {SEVERITY_OPTIONS.map(s => <option key={s} value={s}>{s || 'All'}</option>)}
            </select>
          </div>
          {(filters.search || filters.severity || filters.status) && (
            <button onClick={() => { dispatch(clearFilters()); setLocalSearch(''); setActiveTab(''); }} className="btn-ghost text-xs text-red-400 hover:text-red-300">
              <X size={13} /> Clear Filters
            </button>
          )}
        </div>
      </div>

      {/* Enterprise Data Table */}
      <div className="card overflow-hidden shadow-xl shadow-black/20">
        <div className="overflow-x-auto">
          <table className="w-full text-sm whitespace-nowrap">
            <thead>
              <tr className="bg-slate-900 border-b border-slate-800">
                {[
                  { label: 'Complaint ID', field: 'complaint_number' },
                  { label: 'Customer', field: null },
                  { label: 'Product', field: null },
                  { label: 'Category', field: 'complaint_type' },
                  { label: 'Risk', field: 'severity' },
                  { label: 'Status', field: 'status' },
                  { label: 'Reviewer', field: null },
                  { label: 'Last Updated', field: 'created_at' },
                  { label: '', field: null },
                ].map(({ label, field }) => (
                  <th key={label} className="text-left px-5 py-4 text-xs font-bold text-slate-400 uppercase tracking-wider">
                    {field ? (
                      <button onClick={() => toggleSort(field)} className="flex items-center gap-1.5 hover:text-slate-200 transition-colors">
                        {label}
                        <ArrowUpDown size={12} className={clsx(filters.sort_by === field ? 'text-brand-400' : 'text-slate-600')} />
                      </button>
                    ) : label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {loading ? (
                [...Array(10)].map((_, i) => <SkeletonRow key={i} />)
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-24 text-center text-slate-500">
                    <div className="flex flex-col items-center justify-center">
                      <div className="w-16 h-16 bg-slate-800/50 rounded-full flex items-center justify-center mb-4">
                        <FileText size={24} className="text-slate-600" />
                      </div>
                      <p className="text-base font-semibold text-slate-300">No complaints found</p>
                      <p className="text-sm mt-1">Try adjusting your search or filters.</p>
                    </div>
                  </td>
                </tr>
              ) : (
                items.map((c: any) => (
                  <tr
                    key={c.id}
                    className="hover:bg-slate-800/40 transition-colors group cursor-pointer"
                    onClick={() => navigate(`/complaint/${c.id}`)}
                  >
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        {c.status === 'NEEDS_HUMAN_REVIEW' && <AlertCircle size={14} className="text-orange-400" />}
                        {c.status === 'CLOSED' && <CheckCircle2 size={14} className="text-emerald-500" />}
                        <span className="font-mono text-sm text-slate-200 font-semibold">
                          {c.complaint_number || c.id?.slice(0, 8).toUpperCase()}
                        </span>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-slate-300">
                      <div className="flex flex-col">
                        <span className="font-medium truncate max-w-[180px]">{c.customer_name || 'City General Hospital'}</span>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-slate-400">
                      <span className="truncate max-w-[160px] block">{c.product_name || 'Testamol 500mg'}</span>
                    </td>
                    <td className="px-5 py-4 text-slate-300">
                      <span className="px-2.5 py-1 bg-slate-800 rounded-md text-xs font-medium border border-slate-700">
                        {c.complaint_type || 'General'}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <RiskBadge level={c.severity || c.risk_level || 'LOW'} size="sm" />
                    </td>
                    <td className="px-5 py-4">
                      <StatusChip status={c.status || 'SUBMITTED'} />
                    </td>
                    <td className="px-5 py-4 text-slate-400 text-xs">
                      {c.reviewer || 'Unassigned'}
                    </td>
                    <td className="px-5 py-4 text-slate-400 text-xs">
                      {c.created_at ? format(new Date(c.created_at), 'MMM dd, yyyy HH:mm') : '—'}
                    </td>
                    <td className="px-5 py-4 text-right">
                      <button className="text-brand-400 hover:text-brand-300 font-medium text-xs px-3 py-1.5 rounded bg-brand-500/10 opacity-0 group-hover:opacity-100 transition-opacity">
                        View Details
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between px-5 py-4 border-t border-slate-800 bg-slate-900/50">
          <p className="text-xs font-medium text-slate-400">
            Showing <span className="text-slate-200">{total === 0 ? 0 : ((page - 1) * size) + 1}</span> to <span className="text-slate-200">{Math.min(page * size, total)}</span> of <span className="text-slate-200">{total}</span> entries
          </p>
          {totalPages > 1 && (
            <div className="flex items-center gap-1.5">
              <button
                onClick={() => dispatch(setPage(page - 1))}
                disabled={page === 1 || loading}
                className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 disabled:opacity-40 transition-colors"
              >
                <ChevronLeft size={16} />
              </button>
              <div className="flex items-center gap-1 px-2">
                {[...Array(Math.min(totalPages, 5))].map((_, i) => {
                  // simple logic for up to 5 pages
                  const p = i + 1;
                  return (
                    <button
                      key={p}
                      onClick={() => dispatch(setPage(p))}
                      className={clsx('w-8 h-8 rounded-lg text-xs font-bold transition-colors', p === page ? 'bg-brand-600 text-white shadow-md shadow-brand-500/20' : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200')}
                    >
                      {p}
                    </button>
                  );
                })}
              </div>
              <button
                onClick={() => dispatch(setPage(page + 1))}
                disabled={page === totalPages || loading}
                className="p-1.5 rounded-lg border border-slate-700 hover:bg-slate-800 disabled:opacity-40 transition-colors"
              >
                <ChevronRight size={16} />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

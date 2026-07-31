import { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { format } from 'date-fns';
import {
  ArrowLeft, FileText, ShieldCheck, AlertTriangle, CheckCircle,
  List, Clock, User, Loader, BookOpen, ChevronDown, Paperclip,
  Activity, ClipboardEdit, History
} from 'lucide-react';
import { complaintsApi } from '../api/complaintsApi';
import RiskBadge from '../components/RiskBadge';
import StatusChip from '../components/StatusChip';
import { clsx } from 'clsx';

function InfoRow({ label, value }: { label: string; value?: string | null }) {
  return (
    <div className="flex flex-col">
      <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider">{label}</span>
      <span className="text-sm text-slate-200 font-medium mt-0.5">{value || '—'}</span>
    </div>
  );
}

function Section({ title, icon: Icon, defaultOpen = true, children }: { title: string; icon: any; defaultOpen?: boolean; children: React.ReactNode }) {
  return (
    <details className="group card overflow-hidden [&_summary::-webkit-details-marker]:hidden" open={defaultOpen}>
      <summary className="flex items-center justify-between p-4 cursor-pointer bg-slate-900/50 hover:bg-slate-800/50 transition-colors select-none">
        <div className="flex items-center gap-3">
          <Icon size={18} className="text-slate-400 group-open:text-brand-400 transition-colors" />
          <h2 className="text-sm font-bold text-slate-200">{title}</h2>
        </div>
        <ChevronDown size={18} className="text-slate-500 group-open:rotate-180 transition-transform" />
      </summary>
      <div className="p-5 border-t border-slate-800 bg-slate-900/20 text-sm text-slate-300">
        {children}
      </div>
    </details>
  );
}

export default function ComplaintDetails() {
  const location = useLocation();
  const navigate = useNavigate();
  const { id } = useParams();
  const [data, setData] = useState<any>(location.state?.data || null);
  const [loading, setLoading] = useState(!location.state?.data && !!id);
  const [error, setError] = useState<string | null>(null);

  const role = localStorage.getItem('workspaceRole') || 'qa';

  useEffect(() => {
    if (!location.state?.data && id) {
      setLoading(true);
      complaintsApi.getById(id)
        .then(res => setData({ complaint: res.data }))
        .catch(() => setError('Failed to load complaint details.'))
        .finally(() => setLoading(false));
    }
  }, [id, location.state]);

  if (loading) return (
    <div className="flex items-center justify-center h-64 text-slate-500">
      <Loader size={24} className="animate-spin mr-3" /> Loading investigation data...
    </div>
  );

  if (error || !data) return (
    <div className="text-center py-20 text-slate-500 space-y-4">
      <FileText size={48} className="mx-auto opacity-30" />
      <p className="text-lg">{error || 'No complaint data found.'}</p>
      <button onClick={() => navigate('/')} className="btn-primary">Return to Dashboard</button>
    </div>
  );

  const { complaint, extracted_fields, validation_result, risk_assessment, summary, root_cause, capa, human_review } = data;

  return (
    <div className="space-y-6 animate-fade-in max-w-[1200px] mx-auto pb-20">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
        <div className="flex items-start gap-4">
          <button onClick={() => navigate(-1)} className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors mt-1">
            <ArrowLeft size={18} />
          </button>
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-100">
                {complaint?.complaint_number || complaint?.id?.slice(0, 8).toUpperCase()}
              </h1>
              <StatusChip status={complaint?.status || 'SUBMITTED'} />
              <RiskBadge level={risk_assessment?.risk_level || complaint?.severity || 'LOW'} size="lg" />
            </div>
            <p className="text-slate-400 text-sm mt-1">
              Internal Investigation Workspace · ID: {complaint?.id}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-ghost bg-slate-900 text-xs">
            <FileText size={14} /> Export PDF
          </button>
          {role !== 'customer' && (
            <button className="btn-primary text-xs">
              <ClipboardEdit size={14} /> Update Status
            </button>
          )}
        </div>
      </div>

      {/* Unified Investigation Flow */}
      <div className="space-y-4 mt-8">
        
        {/* 1. Complaint Information */}
        <Section title="1. Complaint Information" icon={FileText} defaultOpen={true}>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <InfoRow label="Complaint Date" value={complaint?.complaint_date || extracted_fields?.complaint_date} />
            <InfoRow label="Complaint Type" value={complaint?.complaint_type || extracted_fields?.complaint_type} />
            <InfoRow label="Severity" value={complaint?.severity || extracted_fields?.severity} />
            <InfoRow label="Reporter" value={complaint?.customer_name || extracted_fields?.reporter_name} />
          </div>
          <div className="mt-6 p-4 bg-slate-900 rounded-lg border border-slate-800">
            <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">Original Description</p>
            <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-wrap">{complaint?.description || extracted_fields?.description || 'No description provided.'}</p>
          </div>
        </Section>

        {/* 2. Customer Information */}
        <Section title="2. Customer Information" icon={User} defaultOpen={false}>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <InfoRow label="Customer Name" value={complaint?.customer_name || complaint?.customer?.name || extracted_fields?.customer_name} />
            <InfoRow label="Contact Email" value={complaint?.customer_email || complaint?.customer?.email} />
            <InfoRow label="Contact Phone" value={complaint?.customer_phone || complaint?.customer?.phone} />
            <InfoRow label="Location" value={complaint?.customer_address || complaint?.customer?.location} />
          </div>
        </Section>

        {/* 3. Product Information */}
        <Section title="3. Product Information" icon={BookOpen} defaultOpen={false}>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <InfoRow label="Product Name" value={complaint?.product_name || complaint?.product?.name || extracted_fields?.product_name} />
            <InfoRow label="Batch/Lot Number" value={complaint?.batch_number || extracted_fields?.batch_number} />
            <InfoRow label="Manufacturing Date" value={complaint?.manufacturing_date || extracted_fields?.manufacturing_date} />
            <InfoRow label="Expiry Date" value={complaint?.expiry_date || extracted_fields?.expiry_date} />
          </div>
        </Section>

        {/* 4. Attachments */}
        <Section title="4. Attachments" icon={Paperclip} defaultOpen={false}>
          <div className="text-slate-500 italic text-sm py-4 text-center border-2 border-dashed border-slate-800 rounded-lg">
            No attachments uploaded for this complaint.
          </div>
        </Section>

        {/* 5. Complaint Timeline */}
        <Section title="5. Complaint Timeline" icon={Clock} defaultOpen={false}>
          <div className="space-y-4">
            <div className="flex gap-4">
              <div className="flex flex-col items-center">
                <div className="w-2.5 h-2.5 rounded-full bg-brand-500 mt-1.5" />
                <div className="w-px h-full bg-slate-800 my-1" />
              </div>
              <div className="pb-4">
                <p className="text-sm font-semibold text-slate-200">Complaint Logged</p>
                <p className="text-xs text-slate-500 mt-0.5">{complaint?.created_at ? format(new Date(complaint.created_at), 'PPPp') : 'N/A'}</p>
              </div>
            </div>
            <div className="flex gap-4">
              <div className="flex flex-col items-center">
                <div className="w-2.5 h-2.5 rounded-full bg-slate-600 mt-1.5" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-400">Current Status: {complaint?.status || 'SUBMITTED'}</p>
                <p className="text-xs text-slate-500 mt-0.5">Awaiting further actions.</p>
              </div>
            </div>
          </div>
        </Section>

        {/* QA Only Sections */}
        {role !== 'customer' && (
          <>
            {/* 6. AI Validation */}
            <Section title="6. AI Validation" icon={CheckCircle} defaultOpen={true}>
              <div className={clsx('inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold mb-4', validation_result?.valid ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-red-500/10 text-red-400 border border-red-500/20')}>
                <CheckCircle size={14} />
                {validation_result?.valid ? 'Validation Passed' : 'Validation Failed'}
              </div>
              {validation_result?.issues && validation_result.issues.length > 0 ? (
                <div className="space-y-2">
                  {validation_result.issues.map((issue: string, i: number) => (
                    <div key={i} className="flex items-start gap-2 text-sm text-slate-300 p-3 bg-slate-900 rounded-lg border border-slate-800">
                      <AlertTriangle size={16} className="text-amber-400 flex-shrink-0 mt-0.5" />
                      {issue}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-400">All fields passed automated structural validation.</p>
              )}
            </Section>

            {/* 7. AI Summary */}
            <Section title="7. AI Summary" icon={BookOpen} defaultOpen={true}>
              <p className="text-sm text-slate-200 leading-relaxed">{complaint?.ai_summary || summary?.summary || 'No AI summary generated.'}</p>
              {summary?.key_points && summary.key_points.length > 0 && (
                <div className="mt-4">
                  <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">Key Points</p>
                  <ul className="space-y-2">
                    {summary.key_points.map((pt: string, i: number) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-slate-400">
                        <span className="text-brand-500 mt-1 text-[10px]">●</span> {pt}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </Section>

            {/* 8. Risk Assessment */}
            <Section title="8. Risk Assessment" icon={ShieldCheck} defaultOpen={true}>
              <div className="flex items-center gap-4 mb-4">
                <RiskBadge level={complaint?.ai_risk || risk_assessment?.risk_level || 'LOW'} size="lg" />
                <div className="flex flex-col">
                  <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Risk Score</span>
                  <span className="text-lg font-bold text-slate-200">{complaint?.ai_confidence !== undefined && complaint?.ai_confidence !== null ? Math.round(complaint.ai_confidence * 100) : (risk_assessment?.risk_score ?? 'N/A')}</span>
                </div>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed mb-4">
                <span className="font-semibold text-slate-400">Reasoning: </span> 
                {risk_assessment?.reasoning || 'No risk reasoning provided.'}
              </p>
              {risk_assessment?.regulatory_flags && risk_assessment.regulatory_flags.length > 0 && (
                <div>
                  <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">Regulatory Flags</p>
                  <div className="flex flex-wrap gap-2">
                    {risk_assessment.regulatory_flags.map((flag: string, i: number) => (
                      <span key={i} className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2.5 py-1 rounded-full">
                        <AlertTriangle size={12} /> {flag}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </Section>

            {/* 9. Root Cause Analysis (RCA) */}
            <Section title="9. Root Cause Analysis (RCA)" icon={Activity} defaultOpen={true}>
              {root_cause?.probable_root_causes && root_cause.probable_root_causes.length > 0 ? (
                <div className="grid gap-3">
                  {root_cause.probable_root_causes.map((cause: string, i: number) => (
                    <div key={i} className="flex items-start gap-3 p-4 bg-slate-900 rounded-lg border border-slate-800">
                      <div className="w-6 h-6 rounded bg-amber-500/10 text-amber-400 flex items-center justify-center text-xs font-bold flex-shrink-0">
                        {i + 1}
                      </div>
                      <p className="text-sm text-slate-300 mt-0.5">{cause}</p>
                    </div>
                  ))}
                </div>
              ) : complaint?.ai_root_cause ? (
                <div className="grid gap-3">
                  <div className="flex items-start gap-3 p-4 bg-slate-900 rounded-lg border border-slate-800">
                    <div className="w-6 h-6 rounded bg-amber-500/10 text-amber-400 flex items-center justify-center text-xs font-bold flex-shrink-0">
                      1
                    </div>
                    <p className="text-sm text-slate-300 mt-0.5">{complaint.ai_root_cause}</p>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-500">No root causes identified.</p>
              )}
              {root_cause?.reasoning && (
                <div className="mt-4 p-4 bg-slate-900/50 rounded-lg border border-slate-800 text-sm text-slate-400 leading-relaxed">
                  <strong className="text-slate-300">Analysis Reasoning: </strong><br/>
                  {root_cause.reasoning}
                </div>
              )}
            </Section>

            {/* 10. CAPA Recommendations */}
            <Section title="10. CAPA Recommendations" icon={List} defaultOpen={true}>
              {capa?.corrective_actions || capa?.preventive_actions ? (
                <div className="grid md:grid-cols-2 gap-6">
                  <div>
                    <p className="text-xs font-bold text-emerald-400 uppercase tracking-wider mb-3 flex items-center gap-2">
                      <CheckCircle size={14} /> Corrective Actions
                    </p>
                    {capa?.corrective_actions?.length ? (
                      <ul className="space-y-2">
                        {capa.corrective_actions.map((a: string, i: number) => (
                          <li key={i} className="text-sm text-slate-300 flex items-start gap-2 p-3 bg-slate-900 rounded-lg border border-slate-800">
                            <span className="text-emerald-500 mt-1 text-[10px]">●</span> {a}
                          </li>
                        ))}
                      </ul>
                    ) : <p className="text-sm text-slate-500">None generated.</p>}
                  </div>
                  <div>
                    <p className="text-xs font-bold text-blue-400 uppercase tracking-wider mb-3 flex items-center gap-2">
                      <ShieldCheck size={14} /> Preventive Actions
                    </p>
                    {capa?.preventive_actions?.length ? (
                      <ul className="space-y-2">
                        {capa.preventive_actions.map((a: string, i: number) => (
                          <li key={i} className="text-sm text-slate-300 flex items-start gap-2 p-3 bg-slate-900 rounded-lg border border-slate-800">
                            <span className="text-blue-500 mt-1 text-[10px]">●</span> {a}
                          </li>
                        ))}
                      </ul>
                    ) : <p className="text-sm text-slate-500">None generated.</p>}
                  </div>
                </div>
              ) : complaint?.ai_capa ? (
                <div className="text-sm text-slate-300 leading-relaxed p-4 bg-slate-900 rounded-lg border border-slate-800 whitespace-pre-wrap">
                  {complaint.ai_capa}
                </div>
              ) : (
                <p className="text-sm text-slate-500">No CAPA recommendations generated.</p>
              )}
            </Section>

            {/* 11. Human Review */}
            <Section title="11. Human Review" icon={User} defaultOpen={true}>
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl mb-4">
                <div className="flex items-center gap-3 mb-4">
                  <div className={clsx('px-3 py-1 rounded-full text-xs font-bold', human_review?.needs_human_review ? 'bg-orange-500/20 text-orange-400' : 'bg-blue-500/20 text-blue-400')}>
                    {human_review?.needs_human_review ? 'MANUAL QA REVIEW REQUIRED' : 'STANDARD REVIEW REQUIRED'}
                  </div>
                  <span className="text-sm text-slate-400">Priority: <strong className="text-slate-200">{human_review?.review_priority || 'STANDARD'}</strong></span>
                </div>
                <div className="grid gap-4">
                  <div>
                    <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider">AI Recommendation</span>
                    <p className="text-sm text-slate-300 mt-1">{human_review?.recommendation || 'N/A'}</p>
                  </div>
                  <div>
                    <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider">Reason for Review</span>
                    <p className="text-sm text-slate-300 mt-1">{human_review?.review_reason || 'N/A'}</p>
                  </div>
                </div>
              </div>

              <div className="p-5 border-2 border-dashed border-slate-700 rounded-xl bg-slate-900/30">
                <h3 className="text-sm font-semibold text-slate-200 mb-4">Record Verification Decision</h3>
                  <div className="space-y-4">
                    <div className="flex gap-4">
                      <label className="flex items-center gap-2 text-sm text-slate-300">
                        <input type="radio" name="decision" className="text-brand-500 focus:ring-brand-500 bg-slate-800 border-slate-600" />
                        Approve & Proceed
                      </label>
                      <label className="flex items-center gap-2 text-sm text-slate-300">
                        <input type="radio" name="decision" className="text-brand-500 focus:ring-brand-500 bg-slate-800 border-slate-600" />
                        Request More Info
                      </label>
                      <label className="flex items-center gap-2 text-sm text-slate-300">
                        <input type="radio" name="decision" className="text-brand-500 focus:ring-brand-500 bg-slate-800 border-slate-600" />
                        Reject
                      </label>
                    </div>
                    <div>
                      <textarea 
                        placeholder="Enter review comments and rationale..." 
                        className="input w-full min-h-[100px] text-sm bg-slate-950"
                      />
                    </div>
                  <button className="btn-primary w-full sm:w-auto">Submit Verification</button>
                </div>
              </div>
            </Section>

            {/* 12. Investigation Notes */}
            <Section title="12. Investigation Notes" icon={ClipboardEdit} defaultOpen={false}>
              <div className="text-slate-500 italic text-sm py-4 text-center border-2 border-dashed border-slate-800 rounded-lg">
                No investigation notes added yet.
              </div>
              <button className="mt-4 text-xs font-semibold text-brand-400 hover:text-brand-300 flex items-center gap-1">
                + Add Note
              </button>
            </Section>

            {/* 13. Audit Trail */}
            <Section title="13. Audit Trail" icon={History} defaultOpen={false}>
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-500">
                    <th className="pb-2 font-medium">Timestamp</th>
                    <th className="pb-2 font-medium">Actor</th>
                    <th className="pb-2 font-medium">Action</th>
                  </tr>
                </thead>
                <tbody className="text-slate-300 divide-y divide-slate-800/50">
                  <tr>
                    <td className="py-3 text-xs text-slate-400">{complaint?.created_at ? format(new Date(complaint.created_at), 'PPPp') : 'N/A'}</td>
                    <td className="py-3">System / User</td>
                    <td className="py-3">Complaint Created</td>
                  </tr>
                </tbody>
              </table>
            </Section>

            {/* 14. Status History */}
            <Section title="14. Status History" icon={Activity} defaultOpen={false}>
              <div className="flex gap-4">
                <div className="flex flex-col items-center">
                  <div className="w-2.5 h-2.5 rounded-full bg-slate-600 mt-1.5" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-300">{complaint?.status || 'SUBMITTED'}</p>
                  <p className="text-xs text-slate-500 mt-0.5">Current Status</p>
                </div>
              </div>
            </Section>
          </>
        )}

      </div>
    </div>
  );
}


import {
  CheckCircle2, XCircle, ShieldCheck, AlertTriangle,
  ListChecks, BookOpen, User, Sparkles
} from 'lucide-react';
import { clsx } from 'clsx';
import type { AIAnalysis } from '../features/uploadSlice';
import RiskBadge from './RiskBadge';

/* ── Shared card wrapper ───────────────────────────────────────────── */
function AICard({
  title, icon: Icon, iconColor, children, accent,
}: {
  title: string;
  icon: any;
  iconColor: string;
  children: React.ReactNode;
  accent?: string;
}) {
  return (
    <div className={clsx('card overflow-hidden', accent)}>
      <div className="flex items-center gap-2.5 px-4 py-3 border-b border-slate-800">
        <div className={clsx('p-1.5 rounded-lg', iconColor)}>
          <Icon size={14} />
        </div>
        <h3 className="text-xs font-semibold text-slate-200 uppercase tracking-wider">{title}</h3>
      </div>
      <div className="p-4">{children}</div>
    </div>
  );
}

/* ── Validation Card ──────────────────────────────────────────────── */
function ValidationCard({ result }: { result: AIAnalysis['validation_result'] }) {
  if (!result) return null;
  const issues = [...(result.missing_fields || []), ...(result.validation_errors || []), ...(result.issues || [])];
  return (
    <AICard title="Validation" icon={result.valid ? CheckCircle2 : XCircle} iconColor={result.valid ? 'bg-emerald-500/15 text-emerald-400' : 'bg-red-500/15 text-red-400'}>
      <div className={clsx('inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold mb-3',
        result.valid ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-red-500/10 text-red-400 border border-red-500/20'
      )}>
        {result.valid ? <><CheckCircle2 size={11} /> Passed</> : <><XCircle size={11} /> Failed</>}
      </div>
      {issues.length > 0 && (
        <ul className="space-y-1.5">
          {issues.map((issue, i) => (
            <li key={i} className="flex items-start gap-2 text-xs text-slate-400 p-2 bg-slate-800 rounded-lg">
              <AlertTriangle size={11} className="text-amber-400 mt-0.5 flex-shrink-0" />
              {issue}
            </li>
          ))}
        </ul>
      )}
      {issues.length === 0 && <p className="text-xs text-slate-500">All required fields validated successfully.</p>}
    </AICard>
  );
}

/* ── Risk Card ────────────────────────────────────────────────────── */
function RiskCard({ risk }: { risk: AIAnalysis['risk_assessment'] }) {
  if (!risk) return null;
  const pct = Math.round((risk.confidence ?? 0) * 100);
  return (
    <AICard title="Risk Assessment" icon={ShieldCheck} iconColor="bg-orange-500/15 text-orange-400">
      <div className="flex items-center gap-3 mb-3">
        <RiskBadge level={risk.risk_level} size="lg" />
        <div className="flex-1">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[10px] text-slate-500 font-medium">Confidence</span>
            <span className="text-[10px] font-bold text-slate-300">{pct}%</span>
          </div>
          <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
            <div
              className={clsx('h-full rounded-full transition-all duration-700',
                pct >= 80 ? 'bg-emerald-500' : pct >= 50 ? 'bg-amber-500' : 'bg-red-500'
              )}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      </div>
      <p className="text-xs text-slate-400 leading-relaxed">{risk.reasoning}</p>
    </AICard>
  );
}

/* ── Summary Card ─────────────────────────────────────────────────── */
function SummaryCard({ summary }: { summary: AIAnalysis['summary'] }) {
  if (!summary) return null;
  return (
    <AICard title="AI Summary" icon={BookOpen} iconColor="bg-brand-500/15 text-brand-400">
      <p className="text-xs text-slate-300 leading-relaxed">{summary.summary}</p>
    </AICard>
  );
}

/* ── Root Cause Card ──────────────────────────────────────────────── */
function RootCauseCard({ rootCause }: { rootCause: AIAnalysis['root_cause'] }) {
  if (!rootCause) return null;
  const pct = Math.round((rootCause.confidence ?? 0) * 100);
  return (
    <AICard title="Probable Root Causes" icon={AlertTriangle} iconColor="bg-amber-500/15 text-amber-400">
      {rootCause.probable_root_causes.length > 0 ? (
        <ul className="space-y-2 mb-3">
          {rootCause.probable_root_causes.map((cause, i) => (
            <li key={i} className="flex items-start gap-2.5 text-xs text-slate-300 p-2.5 bg-slate-800 rounded-lg border border-slate-700">
              <span className="text-amber-400 font-bold text-xs mt-0.5 flex-shrink-0">{i + 1}.</span>
              {cause}
            </li>
          ))}
        </ul>
      ) : <p className="text-xs text-slate-500 mb-3">No root causes identified.</p>}
      {rootCause.reasoning && (
        <div className="p-2.5 bg-slate-950/60 rounded-lg border border-slate-800">
          <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1">Reasoning · {pct}% confidence</p>
          <p className="text-xs text-slate-400 leading-relaxed">{rootCause.reasoning}</p>
        </div>
      )}
    </AICard>
  );
}

/* ── CAPA Card ────────────────────────────────────────────────────── */
function CAPACard({ capa }: { capa: AIAnalysis['capa'] }) {
  if (!capa) return null;
  return (
    <AICard title="CAPA Recommendations" icon={ListChecks} iconColor="bg-emerald-500/15 text-emerald-400">
      <div className="space-y-4">
        {capa.corrective_actions?.length > 0 && (
          <div>
            <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">Corrective Actions</p>
            <ul className="space-y-1.5">
              {capa.corrective_actions.map((a, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-slate-300 p-2 bg-slate-800 rounded-lg">
                  <CheckCircle2 size={11} className="text-emerald-400 mt-0.5 flex-shrink-0" /> {a}
                </li>
              ))}
            </ul>
          </div>
        )}
        {capa.preventive_actions?.length > 0 && (
          <div>
            <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">Preventive Actions</p>
            <ul className="space-y-1.5">
              {capa.preventive_actions.map((a, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-slate-300 p-2 bg-slate-800 rounded-lg">
                  <ShieldCheck size={11} className="text-brand-400 mt-0.5 flex-shrink-0" /> {a}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </AICard>
  );
}

/* ── Human Review Card ────────────────────────────────────────────── */
function HumanReviewCard({ humanReview }: { humanReview: AIAnalysis['human_review'] }) {
  if (!humanReview) return null;
  const needs = humanReview.needs_human_review;
  return (
    <AICard
      title="Human Review Decision"
      icon={User}
      iconColor={needs ? 'bg-orange-500/15 text-orange-400' : 'bg-emerald-500/15 text-emerald-400'}
    >
      <div className={clsx('inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold mb-3 border',
        needs
          ? 'bg-orange-500/10 text-orange-400 border-orange-500/20'
          : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
      )}>
        {needs ? <><AlertTriangle size={12} /> Needs Human Review</> : <><CheckCircle2 size={12} /> Auto-Closed</>}
      </div>
      {needs && (
        <div className="space-y-2">
          {humanReview.review_priority && (
            <div className="flex items-center justify-between p-2.5 bg-slate-800 rounded-lg">
              <span className="text-[10px] text-slate-500 font-semibold uppercase tracking-wider">Priority</span>
              <RiskBadge level={humanReview.review_priority} size="sm" />
            </div>
          )}
          {humanReview.review_reason && (
            <div className="p-2.5 bg-slate-800 rounded-lg">
              <p className="text-[10px] text-slate-500 font-semibold uppercase tracking-wider mb-1">Reason</p>
              <p className="text-xs text-slate-300">{humanReview.review_reason}</p>
            </div>
          )}
        </div>
      )}
    </AICard>
  );
}

/* ── Main AIAnalysisPanel ─────────────────────────────────────────── */
interface AIAnalysisPanelProps {
  analysis: AIAnalysis | null;
  loading: boolean;
  currentStep: string;
}

export default function AIAnalysisPanel({ analysis, loading, currentStep }: AIAnalysisPanelProps) {
  if (!analysis && !loading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-center px-6">
        <div className="w-14 h-14 bg-brand-600/10 border border-brand-500/20 rounded-2xl flex items-center justify-center mb-4">
          <Sparkles size={24} className="text-brand-400" />
        </div>
        <h3 className="text-sm font-semibold text-slate-300 mb-1">AI Copilot Ready</h3>
        <p className="text-xs text-slate-500 leading-relaxed">
          Upload a complaint PDF or paste an email to trigger the AI analysis pipeline.
          Results will appear here automatically.
        </p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-center px-6">
        <div className="w-14 h-14 bg-brand-600/10 border border-brand-500/20 rounded-2xl flex items-center justify-center mb-4 animate-pulse">
          <Sparkles size={24} className="text-brand-400" />
        </div>
        <h3 className="text-sm font-semibold text-slate-300 mb-1">Analyzing Complaint…</h3>
        <p className="text-xs text-slate-500">
          {currentStep?.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3 animate-fade-in">
      <SummaryCard summary={analysis!.summary} />
      <ValidationCard result={analysis!.validation_result} />
      <RiskCard risk={analysis!.risk_assessment} />
      <RootCauseCard rootCause={analysis!.root_cause} />
      <CAPACard capa={analysis!.capa} />
      <HumanReviewCard humanReview={analysis!.human_review} />
    </div>
  );
}

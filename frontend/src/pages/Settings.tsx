import { Settings, Shield, Bell, Database, Sliders, ChevronRight } from 'lucide-react';

const settingSections = [
  {
    icon: Shield,
    title: 'Quality Standards',
    description: 'Configure FDA 21 CFR Part 11 compliance thresholds and risk scoring weights',
    color: 'text-brand-400 bg-brand-500/10',
  },
  {
    icon: Bell,
    title: 'Notifications',
    description: 'Set escalation alerts for CRITICAL and HIGH risk complaints',
    color: 'text-amber-400 bg-amber-500/10',
  },
  {
    icon: Database,
    title: 'Data Retention',
    description: 'Manage complaint record retention periods and archival policies',
    color: 'text-emerald-400 bg-emerald-500/10',
  },
  {
    icon: Sliders,
    title: 'AI Pipeline',
    description: 'Adjust LangGraph pipeline parameters, model selection, and CAPA templates',
    color: 'text-violet-400 bg-violet-500/10',
  },
];

export default function SettingsPage() {
  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-100">System Settings</h1>
        <p className="text-slate-400 text-sm mt-1">Manage QMS configuration and pipeline preferences</p>
      </div>

      {/* Placeholder notice */}
      <div className="flex items-start gap-3 p-4 bg-brand-500/5 border border-brand-500/20 rounded-xl">
        <Settings size={18} className="text-brand-400 flex-shrink-0 mt-0.5" />
        <p className="text-sm text-slate-400">
          Settings configuration is available in a future release. The panels below are UI placeholders.
        </p>
      </div>

      {/* Setting cards */}
      <div className="space-y-3">
        {settingSections.map(({ icon: Icon, title, description, color }) => (
          <div
            key={title}
            className="card p-4 flex items-center gap-4 cursor-pointer hover:border-slate-700 transition-colors group"
          >
            <div className={`p-2.5 rounded-xl flex-shrink-0 ${color}`}>
              <Icon size={18} />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-slate-100">{title}</p>
              <p className="text-xs text-slate-500 mt-0.5 truncate">{description}</p>
            </div>
            <ChevronRight size={16} className="text-slate-600 group-hover:text-slate-400 transition-colors flex-shrink-0" />
          </div>
        ))}
      </div>

      {/* Version info */}
      <div className="pt-4 border-t border-slate-800 flex items-center justify-between text-xs text-slate-600">
        <span>Pharma AI QMS · v1.0.0</span>
        <span>LangGraph Pipeline · FDA 21 CFR Part 11</span>
      </div>
    </div>
  );
}

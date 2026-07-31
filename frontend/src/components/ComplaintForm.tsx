import { useDispatch, useSelector } from 'react-redux';
import { Sparkles, PenLine } from 'lucide-react';
import { clsx } from 'clsx';
import type { RootState, AppDispatch } from '../store';
import { setFormField, resetForm } from '../features/uploadSlice';
import type { ComplaintFormState } from '../features/uploadSlice';

// Static demo data removed: Form relies on raw text fields for AI and Backend auto-resolution
const SEVERITY_OPTIONS = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'];
const TYPE_OPTIONS = [
  'Physical Defect', 'Chemical Contamination', 'Microbiological Contamination',
  'Labeling Error', 'Packaging Defect', 'Efficacy Issue', 'Adverse Event', 'Other'
];

/* ── Source badge ──────────────────────────────────────────────────── */
function SourceTag({ source }: { source: string }) {
  if (source === 'ai') return (
    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-brand-400 bg-brand-500/10 border border-brand-500/20 px-1.5 py-0.5 rounded-full">
      <Sparkles size={9} /> AI
    </span>
  );
  if (source === 'user') return (
    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-amber-400 bg-amber-500/10 border border-amber-500/20 px-1.5 py-0.5 rounded-full">
      <PenLine size={9} /> Edited
    </span>
  );
  return null;
}

/* ── Field wrapper ─────────────────────────────────────────────────── */
function Field({
  label, required, fieldKey, children, source,
}: {
  label: string;
  required?: boolean;
  fieldKey?: string;
  children: React.ReactNode;
  source: string;
}) {
  return (
    <div data-fieldkey={fieldKey}>
      <div className="flex items-center gap-2 mb-1.5">
        <label className={clsx('text-[10px] font-semibold uppercase tracking-wider', source === 'ai' ? 'text-brand-400' : 'text-slate-400')}>
          {label}
          {required && <span className="text-red-400 ml-0.5">*</span>}
        </label>
        <SourceTag source={source} />
      </div>
      {children}
    </div>
  );
}

/* ── Main ComplaintForm ─────────────────────────────────────────────── */
interface ComplaintFormProps {
  onSubmit: () => void;
  submitting?: boolean;
}

export default function ComplaintForm({ onSubmit, submitting }: ComplaintFormProps) {
  const dispatch = useDispatch<AppDispatch>();
  const { form, analysis, currentStep } = useSelector((s: RootState) => s.upload);
  const analysisReady = currentStep === 'completed' && !!analysis;

  const field = (key: keyof ComplaintFormState) => form[key];
  const set = (key: keyof ComplaintFormState, value: string) =>
    dispatch(setFormField({ key, value }));

  const inputClass = (src: string) => clsx(
    'input transition-all duration-200',
    src === 'ai' && 'border-brand-500/40 bg-brand-500/5 focus:ring-brand-500',
    src === 'user' && 'border-amber-500/40 bg-amber-500/5 focus:ring-amber-500',
  );

  return (
    <div className="space-y-5">
      {/* Customer & Product */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Field label="Customer Name" required fieldKey="customer_name" source={field('customer_name').source}>
          <input
            type="text"
            value={field('customer_name').value}
            onChange={e => set('customer_name', e.target.value)}
            className={inputClass(field('customer_name').source)}
            placeholder="e.g. John Doe"
            aria-label="Customer Name"
          />
        </Field>

        <Field label="Customer Email" fieldKey="customer_email" source={field('customer_email').source}>
          <input
            type="email"
            value={field('customer_email').value}
            onChange={e => set('customer_email', e.target.value)}
            className={inputClass(field('customer_email').source)}
            placeholder="e.g. john@example.com"
            aria-label="Customer Email"
          />
        </Field>

        <Field label="Customer Phone" fieldKey="customer_phone" source={field('customer_phone').source}>
          <input
            type="tel"
            value={field('customer_phone').value}
            onChange={e => set('customer_phone', e.target.value)}
            className={inputClass(field('customer_phone').source)}
            placeholder="e.g. +1 234 567 8900"
            aria-label="Customer Phone"
          />
        </Field>

        <Field label="Customer Organization" fieldKey="customer_organization" source={field('customer_organization').source}>
          <input
            type="text"
            value={field('customer_organization').value}
            onChange={e => set('customer_organization', e.target.value)}
            className={inputClass(field('customer_organization').source)}
            placeholder="e.g. City General Hospital"
            aria-label="Customer Organization"
          />
        </Field>

        <Field label="Customer Address" fieldKey="customer_address" source={field('customer_address').source}>
          <input
            type="text"
            value={field('customer_address').value}
            onChange={e => set('customer_address', e.target.value)}
            className={inputClass(field('customer_address').source)}
            placeholder="e.g. 123 Health Ave, NY"
            aria-label="Customer Address"
          />
        </Field>

        <Field label="Product" required fieldKey="product_name" source={field('product_name').source}>
          <input
            type="text"
            value={field('product_name').value}
            onChange={e => set('product_name', e.target.value)}
            className={inputClass(field('product_name').source)}
            placeholder="e.g. Testamol 500mg Tablets"
            aria-label="Product"
          />
        </Field>
      </div>

      {/* Batch, Mfg Date, Expiry */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Field label="Batch Number" required fieldKey="batch_number" source={field('batch_number').source}>
          <input
            type="text"
            value={field('batch_number').value}
            onChange={e => set('batch_number', e.target.value)}
            placeholder="e.g. BN-2024-001"
            className={inputClass(field('batch_number').source)}
            aria-label="Batch Number"
          />
        </Field>

        <Field label="Manufacturing Date" required fieldKey="manufacturing_date" source={field('manufacturing_date').source}>
          <input
            type="text"
            placeholder="MM/YYYY"
            value={field('manufacturing_date').value}
            onChange={e => set('manufacturing_date', e.target.value)}
            className={inputClass(field('manufacturing_date').source)}
            aria-label="Manufacturing Date"
          />
        </Field>

        <Field label="Expiry Date" required fieldKey="expiry_date" source={field('expiry_date').source}>
          <input
            type="text"
            placeholder="MM/YYYY"
            value={field('expiry_date').value}
            onChange={e => set('expiry_date', e.target.value)}
            className={inputClass(field('expiry_date').source)}
            aria-label="Expiry Date"
          />
        </Field>
      </div>

      {/* Complaint Date, Type & Severity */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Field label="Complaint Date" required fieldKey="complaint_date" source={field('complaint_date').source}>
          <input
            type="text"
            placeholder="YYYY-MM-DD"
            value={field('complaint_date').value}
            onChange={e => set('complaint_date', e.target.value)}
            className={inputClass(field('complaint_date').source)}
            aria-label="Complaint Date"
          />
        </Field>

        <Field label="Complaint Type" required fieldKey="complaint_type" source={field('complaint_type').source}>
          <input
            type="text"
            value={field('complaint_type').value}
            onChange={e => set('complaint_type', e.target.value)}
            className={inputClass(field('complaint_type').source)}
            placeholder="e.g. Physical Defect"
            aria-label="Complaint Type"
          />
        </Field>

        <Field label="Severity" required fieldKey="severity" source={field('severity').source}>
          <input
            type="text"
            value={field('severity').value}
            onChange={e => set('severity', e.target.value)}
            className={inputClass(field('severity').source)}
            placeholder="LOW, MEDIUM, HIGH, or CRITICAL"
            aria-label="Severity"
          />
        </Field>
      </div>

      {/* Description */}
      <Field label="Complaint Description" required fieldKey="description" source={field('description').source}>
        <textarea
          value={field('description').value}
          onChange={e => set('description', e.target.value)}
          rows={5}
          placeholder="Describe the complaint in detail…"
          className={clsx(inputClass(field('description').source), 'resize-none')}
          aria-label="Complaint Description"
        />
        <div className="flex justify-between mt-1">
          <span className="text-[10px] text-slate-600">Min 10 characters</span>
          <span className={clsx('text-[10px]', field('description').value.length > 4800 ? 'text-red-400' : 'text-slate-600')}>
            {field('description').value.length}/5000
          </span>
        </div>
      </Field>

      {/* Source (hidden, set by upload type) */}
      <input type="hidden" value={field('source').value} />

      {/* Legend */}
      {analysisReady && (
        <div className="flex items-center gap-4 text-[10px] text-slate-500 pt-1 border-t border-slate-800">
          <span className="flex items-center gap-1">
            <Sparkles size={10} className="text-brand-400" />
            <span className="text-brand-400 font-semibold">AI Generated</span> — populated by AI
          </span>
          <span className="flex items-center gap-1">
            <PenLine size={10} className="text-amber-400" />
            <span className="text-amber-400 font-semibold">Edited</span> — modified by QA officer
          </span>
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex gap-4">
        <button
          type="button"
          onClick={() => dispatch(resetForm())}
          className="w-1/3 flex items-center justify-center py-3 rounded-xl text-sm font-semibold text-slate-300 bg-slate-800 hover:bg-slate-700 transition-all duration-200"
          aria-label="Reset Form"
        >
          Reset Form
        </button>
        <button
          type="button"
          onClick={onSubmit}
          disabled={submitting || !analysisReady}
          className={clsx(
            'w-2/3 flex items-center justify-center gap-2 py-3 rounded-xl text-sm font-semibold transition-all duration-200',
            analysisReady
              ? 'bg-brand-600 hover:bg-brand-700 text-white shadow-lg shadow-brand-600/20'
              : 'bg-slate-800 text-slate-500 cursor-not-allowed'
          )}
          aria-label="Submit Complaint"
        >
          {submitting ? (
            <><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Submitting…</>
          ) : (
            'Submit Complaint'
          )}
        </button>
      </div>

      {!analysisReady && (
        <p className="text-center text-[11px] text-slate-600">
          Run AI analysis first to enable form submission
        </p>
      )}
    </div>
  );
}

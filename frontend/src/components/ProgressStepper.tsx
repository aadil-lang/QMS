import { CheckCircle, Loader, XCircle } from 'lucide-react';
import { clsx } from 'clsx';
import { PIPELINE_STEPS } from '../features/uploadSlice';
import type { UploadStep } from '../features/uploadSlice';

interface ProgressStepperProps {
  currentStep: UploadStep;
}

const activeStepKeys = PIPELINE_STEPS.map(s => s.key);

export default function ProgressStepper({ currentStep }: ProgressStepperProps) {
  const isError = currentStep === 'error';
  const currentIdx = activeStepKeys.indexOf(currentStep);

  return (
    <div className="w-full">
      <div className="flex items-start">
        {PIPELINE_STEPS.map((step, idx) => {
          const stepIdx = idx;
          const isDone = !isError && currentIdx > stepIdx;
          const isCurrent = currentStep === step.key;
          const isPending = currentIdx < stepIdx;

          return (
            <div key={step.key} className="flex flex-col items-center flex-1 min-w-0">
              {/* Connector + Node row */}
              <div className="flex items-center w-full">
                {/* Left connector */}
                {idx > 0 && (
                  <div className={clsx('flex-1 h-0.5 transition-colors duration-500',
                    isDone ? 'bg-brand-500' : 'bg-slate-800'
                  )} />
                )}

                {/* Node */}
                <div className={clsx(
                  'w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 transition-all duration-300 border-2',
                  isDone
                    ? 'bg-brand-600 border-brand-600'
                    : isCurrent && !isError
                    ? 'bg-slate-900 border-brand-500 shadow-[0_0_12px_rgba(99,102,241,0.5)]'
                    : isError && isCurrent
                    ? 'bg-red-600 border-red-600'
                    : 'bg-slate-900 border-slate-700'
                )}>
                  {isDone ? (
                    <CheckCircle size={14} className="text-white" />
                  ) : isCurrent && !isError ? (
                    <Loader size={12} className="text-brand-400 animate-spin" />
                  ) : isError && isCurrent ? (
                    <XCircle size={14} className="text-white" />
                  ) : (
                    <div className={clsx('w-2 h-2 rounded-full', isPending ? 'bg-slate-700' : 'bg-slate-500')} />
                  )}
                </div>

                {/* Right connector */}
                {idx < PIPELINE_STEPS.length - 1 && (
                  <div className={clsx('flex-1 h-0.5 transition-colors duration-500',
                    isDone ? 'bg-brand-500' : 'bg-slate-800'
                  )} />
                )}
              </div>

              {/* Label */}
              <p className={clsx(
                'text-[9px] font-semibold mt-1.5 text-center leading-tight px-0.5 transition-colors',
                isDone ? 'text-brand-400'
                : isCurrent && !isError ? 'text-brand-300'
                : isError && isCurrent ? 'text-red-400'
                : 'text-slate-600'
              )}>
                {step.label}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}

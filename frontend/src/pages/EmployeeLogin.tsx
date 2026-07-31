import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield, Lock, User, ArrowRight } from 'lucide-react';

export default function EmployeeLogin() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    
    // Simulate network delay for realism
    setTimeout(() => {
      setLoading(false);
      navigate('/');
    }, 800);
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 text-slate-100">
      <div className="max-w-md w-full">
        {/* Header */}
        <div className="text-center mb-8 animate-fade-in">
          <div className="flex items-center justify-center w-12 h-12 bg-brand-600 rounded-xl shadow-lg shadow-brand-600/30 mx-auto mb-4">
            <Shield size={24} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight mb-2">Quality Operations</h1>
          <p className="text-slate-400 text-sm">Sign in to the internal QMS workspace</p>
        </div>

        {/* Login Form */}
        <div className="card p-6 shadow-2xl shadow-black/50 animate-fade-in" style={{ animationDelay: '100ms' }}>
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                Employee ID / Email
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
                  <User size={16} />
                </div>
                <input
                  type="text"
                  required
                  defaultValue="qa.officer@company.com"
                  className="input w-full pl-10 bg-slate-900/50 border-slate-700 focus:border-brand-500 focus:ring-brand-500/20"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                Password
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
                  <Lock size={16} />
                </div>
                <input
                  type="password"
                  required
                  defaultValue="password123"
                  className="input w-full pl-10 bg-slate-900/50 border-slate-700 focus:border-brand-500 focus:ring-brand-500/20"
                />
              </div>
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={loading}
                className="w-full btn-primary py-2.5 flex items-center justify-center gap-2"
              >
                {loading ? (
                  <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <>Sign In <ArrowRight size={16} /></>
                )}
              </button>
            </div>
          </form>

          <div className="mt-6 text-center">
            <p className="text-[10px] text-slate-500">
              For demo purposes, any credentials will work.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

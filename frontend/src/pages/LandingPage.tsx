import { useNavigate } from 'react-router-dom';
import { UserCircle, Shield, ArrowRight } from 'lucide-react';

export default function LandingPage() {
  const navigate = useNavigate();

  const handleCustomerClick = () => {
    localStorage.setItem('workspaceRole', 'customer');
    navigate('/upload');
  };

  const handleQAClick = () => {
    localStorage.setItem('workspaceRole', 'qa');
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 text-slate-100">
      <div className="max-w-4xl w-full">
        {/* Header */}
        <div className="text-center mb-16 animate-fade-in">
          <div className="flex items-center justify-center gap-3 mb-6">
            <div className="flex items-center justify-center w-12 h-12 bg-brand-600 rounded-xl shadow-lg shadow-brand-600/30">
              <Shield size={24} className="text-white" />
            </div>
            <h1 className="text-4xl font-bold tracking-tight">PharmaGuard AI</h1>
          </div>
          <p className="text-xl text-brand-400 font-semibold mb-3 tracking-wide">
            AI-Powered Pharmaceutical Complaint Management
          </p>
          <p className="text-slate-400 max-w-2xl mx-auto leading-relaxed">
            Transform pharmaceutical complaint documents into structured quality records using AI-assisted automation.
          </p>
        </div>

        {/* Workspace Selection */}
        <div className="text-center mb-8">
          <h2 className="text-sm font-semibold uppercase tracking-widest text-slate-500">
            Choose Your Workspace
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-3xl mx-auto">
          {/* Customer Card */}
          <div 
            onClick={handleCustomerClick}
            className="card p-8 flex flex-col h-full hover:border-brand-500/50 hover:bg-slate-900/80 transition-all duration-300 group cursor-pointer"
          >
            <div className="w-12 h-12 bg-blue-500/10 rounded-xl flex items-center justify-center mb-6 text-blue-400">
              <UserCircle size={24} />
            </div>
            <h3 className="text-xl font-bold mb-3 text-slate-100 group-hover:text-brand-300 transition-colors">
              Customer
            </h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-8 flex-1">
              Submit and track pharmaceutical product complaints using an AI-assisted complaint registration workflow.
            </p>
            <div className="flex items-center text-brand-400 font-medium text-sm gap-2 opacity-0 group-hover:opacity-100 transition-opacity mt-auto">
              Open <ArrowRight size={14} />
            </div>
          </div>

          {/* QA Card */}
          <div 
            onClick={handleQAClick}
            className="card p-8 flex flex-col h-full hover:border-brand-500/50 hover:bg-slate-900/80 transition-all duration-300 group cursor-pointer"
          >
            <div className="w-12 h-12 bg-emerald-500/10 rounded-xl flex items-center justify-center mb-6 text-emerald-400">
              <Shield size={24} />
            </div>
            <h3 className="text-xl font-bold mb-3 text-slate-100 group-hover:text-brand-300 transition-colors">
              Quality Operations
            </h3>
            <p className="text-slate-400 text-sm leading-relaxed mb-8 flex-1">
              Review, investigate and manage customer complaints using AI-powered quality management tools.
            </p>
            <div className="flex items-center text-brand-400 font-medium text-sm gap-2 opacity-0 group-hover:opacity-100 transition-opacity mt-auto">
              Open <ArrowRight size={14} />
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="text-center mt-20">
          <p className="text-xs text-slate-600 font-medium">
            Powered by Aegis AI
          </p>
        </div>
      </div>
    </div>
  );
}

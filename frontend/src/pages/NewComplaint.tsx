import { useState, useRef, useCallback, useEffect } from 'react';
import { jsPDF } from 'jspdf';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import {
  Upload, FileText, Sparkles, AlertCircle, X, Send, Bot, CheckCircle
} from 'lucide-react';
import { clsx } from 'clsx';
import type { AppDispatch, RootState } from '../store';
import { runPipelineSimulation, resetUpload, setComplaintSource, setEmailBody, setEmailSubject } from '../features/uploadSlice';
import { complaintsApi, copilotApi } from '../api/complaintsApi';
import ComplaintForm from '../components/ComplaintForm';

const MAX_FILE_SIZE = 20 * 1024 * 1024;

interface ChatMsg {
  role: 'user' | 'assistant';
  content: string;
}

// Static lists removed in favor of AI text extraction and Backend dynamic auto-resolution

export default function NewComplaint() {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();

  const {
    currentStep, loading, error, analysis, form,
  } = useSelector((s: RootState) => s.upload);

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Chat interface states
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: 'assistant',
      content: 'Hello! I am Aegis AI Copilot.\n\nI can help you process and log pharmaceutical complaints automatically. Please provide a complaint document, or ask me any questions regarding compliance and risk.'
    }
  ]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const analysisReady = currentStep === 'completed' && !!analysis;
  const isProcessing = loading || (currentStep !== 'idle' && currentStep !== 'completed' && currentStep !== 'error');

  // Scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Update chat log when AI analysis finishes
  useEffect(() => {
    if (analysisReady && analysis) {
      const summaryText = analysis.summary?.summary || 'Complaint analyzed successfully.';
      const riskText = analysis.risk_assessment?.risk_level || 'LOW';
      const isValid = analysis.validation_result?.valid;
      
      if (isValid) {
        setMessages(prev => [
          ...prev,
          {
            role: 'assistant',
            content: `**Complaint structured successfully!** 🎉\n\nI have extracted all the information and populated the form on the left.\n\n**Quick Insights:**\n• Risk Classification: **${riskText}**\n• Summary: ${summaryText}\n\nPlease review the details and click Submit when you're ready.`
          }
        ]);
      } else {
        setMessages(prev => [
          ...prev,
          {
            role: 'assistant',
            content: `⚠️ **Action Required**\n\nI was able to extract most of the information, but some required fields are missing or unclear in the document. \n\nPlease review the form on the left and fill in any missing data before submitting.`
          }
        ]);
      }
    }
  }, [analysisReady, analysis]);

  // Handle pipeline error messages inside the chat window
  useEffect(() => {
    if (currentStep === 'error' && error) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `❌ **Processing Failed**\n\nI encountered an error: ${error}. Please ensure you provided a valid document or text format.`
        }
      ]);
    }
  }, [currentStep, error]);

  // ── File handling ─────────────────────────────────────────────────
  const validateAndSetFile = useCallback((file: File) => {
    if (file.type !== 'application/pdf') {
      setMessages(prev => [...prev, { role: 'assistant', content: `❌ I can only process PDF files right now.` }]);
      return;
    }
    if (file.size > MAX_FILE_SIZE) {
      setMessages(prev => [...prev, { role: 'assistant', content: `❌ The file is too large. Max size is 20MB.` }]);
      return;
    }

    setMessages(prev => [...prev, { role: 'user', content: `📎 Uploaded PDF: ${file.name}` }]);
    dispatch(setComplaintSource('pdf'));
    
    const fd = new FormData();
    fd.append('file', file);
    fd.append('product_name', form.product_name.value);
    dispatch(runPipelineSimulation(fd));
  }, [form.product_name.value, dispatch]);



  const handleSendChat = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!chatInput.trim() || chatLoading) return;

    const userMessage: ChatMsg = { role: 'user', content: chatInput };
    setMessages(prev => [...prev, userMessage]);
    const currentInput = chatInput;
    setChatInput('');
    
    // Auto-detect pasted email/complaint text vs. normal question
    // Heuristic: If it's > 80 characters, assume it's a pasted complaint to process.
    if (currentInput.length > 80) {
        setMessages(prev => [...prev, { role: 'assistant', content: '📝 I noticed you pasted a detailed message. Processing it through the AI extraction pipeline...' }]);
        
        dispatch(setComplaintSource('email'));
        const doc = new jsPDF();
        const splitText = doc.splitTextToSize(`Pasted Content:\n\n${currentInput}`, 180);
        
        // Add pages if text is very long
        let y = 20;
        for (let i = 0; i < splitText.length; i++) {
            if (y > 280) {
                doc.addPage();
                y = 20;
            }
            doc.text(splitText[i], 15, y);
            y += 7;
        }

        const pdfBlob = doc.output('blob');
        const emailFile = new File([pdfBlob], 'pasted-complaint.pdf', { type: 'application/pdf' });
        
        const fd = new FormData();
        fd.append('file', emailFile);
        fd.append('product_name', form.product_name.value);
        dispatch(runPipelineSimulation(fd));
        return;
    }

    setChatLoading(true);

    try {
      const response = await copilotApi.chat([...messages, userMessage]);
      setMessages(prev => [...prev, { role: 'assistant', content: response.data.response }]);
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I am having trouble connecting to the network right now.' }]);
    } finally {
      setChatLoading(false);
    }
  };

  const handleSuggestedPrompt = (prompt: string) => {
    setChatInput(prompt);
    setTimeout(() => handleSendChat(), 50);
  };

  // ── Submit ────────────────────────────────────────────────────────
  const handleSubmit = async () => {
    if (!analysis?.complaint?.id) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      let sev = form.severity.value.toUpperCase();
      if (!['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].includes(sev)) sev = 'MEDIUM';

      const payload = {
        customer_name: form.customer_name.value,
        customer_email: form.customer_email.value || null,
        customer_phone: form.customer_phone.value || null,
        customer_organization: form.customer_organization.value || null,
        customer_address: form.customer_address.value || null,
        product_name: form.product_name.value,
        batch_number: form.batch_number.value,
        manufacturing_date: form.manufacturing_date.value,
        expiry_date: form.expiry_date.value,
        complaint_type: form.complaint_type.value,
        description: form.description.value,
        severity: sev,
      };

      const updateRes = await complaintsApi.update(analysis.complaint.id, payload);
      const updatedAnalysis = { ...analysis, complaint: updateRes.data };
      navigate(`/complaint/${analysis.complaint.id}`, { state: { data: updatedAnalysis } });
    } catch {
      setSubmitError('Failed to submit complaint. Please try again.');
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setSubmitError(null);
    setMessages([
      {
        role: 'assistant',
        content: 'Hello! I am Aegis AI Copilot.\n\nI can help you process and log pharmaceutical complaints automatically. Please provide a complaint document, or ask me any questions regarding compliance and risk.'
      }
    ]);
    dispatch(resetUpload());
  };

  return (
    <div className="space-y-5 animate-fade-in max-w-[1500px] mx-auto h-[calc(100vh-100px)] flex flex-col">
      {/* ── Page Header ────────────────────────────────────────────── */}
      <div className="flex items-start justify-between flex-shrink-0">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Log Customer Complaint</h1>
          <p className="text-slate-400 text-sm mt-1">
            Leverage Aegis AI to automatically structure incoming complaints
          </p>
        </div>
        {(currentStep !== 'idle') && (
          <button onClick={handleReset} className="btn-ghost text-xs text-red-400 hover:text-red-300">
            <X size={14} /> Clear Session
          </button>
        )}
      </div>

      {/* ── Two-Column Layout ─────────────────────── */}
      <div className="flex-1 grid grid-cols-1 xl:grid-cols-[1fr_1fr] gap-6 min-h-0">

        {/* ── LEFT: Complaint Form ───────────────────────────────────── */}
        <div className="card p-5 h-full overflow-y-auto">
          <div className="flex items-center gap-2 mb-5 pb-4 border-b border-slate-800">
            <div className="p-1.5 bg-brand-500/10 rounded-lg">
              <FileText size={15} className="text-brand-400" />
            </div>
            <h2 className="text-sm font-semibold text-slate-100">Structured Complaint Form</h2>
            {analysisReady && (
              <span className="ml-auto text-[10px] font-semibold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded-full flex items-center gap-1">
                <CheckCircle size={10} /> Ready to Submit
              </span>
            )}
          </div>

          {submitError && (
            <div className="flex items-start gap-2 p-3 mb-4 bg-red-500/10 border border-red-500/20 rounded-lg text-xs text-red-400">
              <AlertCircle size={13} className="flex-shrink-0 mt-0.5" /> {submitError}
            </div>
          )}

          <ComplaintForm onSubmit={handleSubmit} submitting={submitting} />
        </div>

        {/* ── RIGHT: Enterprise AI Copilot ────────────────────────── */}
        <div className="card flex flex-col h-full overflow-hidden bg-slate-900 border border-slate-800 shadow-2xl relative">
          
          {/* Copilot Header */}
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800 bg-slate-950/50 backdrop-blur-md z-10 shadow-sm">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center shadow-lg shadow-brand-500/20">
                <Bot size={16} className="text-white" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-100 flex items-center gap-2">
                  Aegis Copilot
                </h2>
                <p className="text-[10px] text-brand-400 font-medium tracking-wide">ENTERPRISE QMS AI</p>
              </div>
            </div>
            {isProcessing && (
              <span className="text-xs text-slate-400 flex items-center gap-1.5 bg-slate-800 px-2.5 py-1 rounded-full">
                <span className="w-1.5 h-1.5 bg-brand-400 rounded-full animate-pulse" /> Processing
              </span>
            )}
          </div>

          {/* Chat Messages */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] bg-fixed bg-opacity-5">
            {messages.map((msg, i) => (
              <div key={i} className={clsx('flex', msg.role === 'user' ? 'justify-end' : 'justify-start')}>
                {msg.role === 'assistant' && (
                  <div className="w-7 h-7 rounded-full bg-slate-800 flex items-center justify-center mr-3 flex-shrink-0 border border-slate-700 shadow-sm mt-1">
                    <Sparkles size={13} className="text-brand-400" />
                  </div>
                )}
                <div className={clsx(
                  'max-w-[80%] px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-line shadow-sm',
                  msg.role === 'user'
                    ? 'bg-brand-600 text-white rounded-tr-sm font-medium'
                    : 'bg-slate-800 border border-slate-700 text-slate-200 rounded-tl-sm'
                )}>
                  {msg.content}
                </div>
              </div>
            ))}

            {(chatLoading || isProcessing) && (
              <div className="flex justify-start items-center gap-3 mt-4">
                <div className="w-7 h-7 rounded-full bg-slate-800 flex items-center justify-center flex-shrink-0 border border-slate-700">
                  <Sparkles size={13} className="text-brand-400" />
                </div>
                <div className="bg-slate-800 border border-slate-700 px-4 py-3.5 rounded-2xl rounded-tl-sm flex items-center gap-1.5 shadow-sm">
                  <span className="w-1.5 h-1.5 bg-brand-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                  <span className="w-1.5 h-1.5 bg-brand-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                  <span className="w-1.5 h-1.5 bg-brand-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="p-4 border-t border-slate-800 bg-slate-900 z-10 relative">
            
            {/* Suggested Prompts (Only show at the beginning) */}
            {messages.length === 1 && (
              <div className="flex gap-2 mb-3 overflow-x-auto pb-2 scrollbar-hide">
                <button onClick={() => handleSuggestedPrompt("What is the standard procedure for a Critical packaging complaint?")} className="flex-shrink-0 px-3 py-1.5 rounded-full border border-slate-700 bg-slate-800/50 text-xs text-slate-300 hover:text-brand-300 hover:border-brand-500/50 transition-colors">
                  "Critical packaging procedure"
                </button>
                <button onClick={() => handleSuggestedPrompt("How does Aegis determine FDA risk classifications?")} className="flex-shrink-0 px-3 py-1.5 rounded-full border border-slate-700 bg-slate-800/50 text-xs text-slate-300 hover:text-brand-300 hover:border-brand-500/50 transition-colors">
                  "FDA risk classifications"
                </button>
              </div>
            )}

            <div className="relative flex items-end gap-2 bg-slate-950 border border-slate-700 rounded-2xl p-2 shadow-inner focus-within:border-brand-500/50 transition-colors">
              
              {/* Actions */}
              <div className="flex gap-1 mb-1 ml-1">
                <button
                  type="button"
                  onClick={() => !isProcessing && fileInputRef.current?.click()}
                  disabled={isProcessing}
                  title="Upload Complaint PDF"
                  className="p-2 rounded-xl text-slate-400 hover:text-brand-400 hover:bg-slate-800 transition-colors disabled:opacity-50"
                >
                  <Upload size={18} />
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf"
                  className="hidden"
                  onChange={e => { const f = e.target.files?.[0]; if (f) validateAndSetFile(f); }}
                />
                
              </div>

              {/* Text Input */}
              <textarea
                value={chatInput}
                onChange={e => setChatInput(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSendChat();
                  }
                }}
                placeholder="Message Copilot or process a complaint..."
                className="flex-1 bg-transparent border-none focus:ring-0 text-sm text-slate-200 resize-none max-h-32 min-h-[40px] py-2.5 px-2"
                rows={1}
                disabled={chatLoading || isProcessing}
              />

              {/* Send */}
              <button
                onClick={handleSendChat}
                disabled={chatLoading || isProcessing || !chatInput.trim()}
                className="mb-1 mr-1 p-2.5 rounded-xl bg-brand-600 text-white hover:bg-brand-500 disabled:opacity-50 disabled:bg-slate-800 disabled:text-slate-500 transition-colors shadow-sm"
              >
                <Send size={16} />
              </button>
            </div>
            
            <p className="text-center text-[10px] text-slate-500 mt-3 font-medium">
              Aegis AI Copilot can make mistakes. Please verify critical form data.
            </p>
          </div>
        </div>

      </div>

    </div>
  );
}

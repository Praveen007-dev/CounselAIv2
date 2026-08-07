import { useEffect, useMemo, useState } from 'react';
import ErrorCard from '../components/ErrorCard';
import LoadingSpinner from '../components/LoadingSpinner';
import LoadingSkeleton from '../components/LoadingSkeleton';
import SuccessToast from '../components/SuccessToast';
import { askLegalQuestion } from '../services/chatService';
import { checkHealth } from '../services/healthService';
import type { ConsultationResponse } from '../types';

const examplePrompts = [
  'My employer has not paid my salary.',
  'My landlord refuses to return my deposit.',
  'I was a victim of cyber fraud.',
];

function LegalConsultation() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ConsultationResponse | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [ready, setReady] = useState(false);
  const [progress, setProgress] = useState(0);
  const sessionId = useMemo(() => sessionStorage.getItem('counselai-session-id') || crypto.randomUUID(), []);

  useEffect(() => {
    sessionStorage.setItem('counselai-session-id', sessionId);
    let mounted = true;

    const poll = async () => {
      try {
        const health = await checkHealth();
        if (mounted) {
          setReady(health.knowledge_base.ready);
          setProgress(health.knowledge_base.progress);
          setNotice(health.knowledge_base.message);
        }
      } catch {
        if (mounted) {
          setReady(false);
          setNotice('Unable to verify backend readiness right now.');
        }
      }
    };

    void poll();
    const interval = window.setInterval(() => void poll(), 4000);
    return () => {
      mounted = false;
      window.clearInterval(interval);
    };
  }, [sessionId]);

  const handleSubmit = async () => {
    if (!query.trim()) {
      return;
    }
    if (!ready) {
      setError('Legal knowledge base is still indexing. Please wait until querying is enabled.');
      return;
    }

    setLoading(true);
    setError('');
    setNotice('');
    try {
      const response = await askLegalQuestion(query, sessionId);
      if (response.success && response.data) {
        setResult(response.data as ConsultationResponse);
        setNotice('Response generated from retrieved legal context only.');
      } else {
        setError(response.error || 'Unable to get a legal response.');
      }
    } catch {
      setError('The AI service (NVIDIA NIM) is taking too long to respond or is temporarily unavailable. Your legal documents were retrieved successfully. Please try again in a moment.');
    } finally {
      setLoading(false);
    }
  };

  const renderBadges = (items: string[]) => (
    <div className="flex flex-wrap gap-2">
      {items.length
        ? items.map((item) => (
            <span key={item} className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-900">
              {item}
            </span>
          ))
        : <span className="text-sm text-slate-500">Not available in the current knowledge base.</span>}
    </div>
  );

  return (
    <div className="space-y-6">
      {!ready ? (
        <section className="rounded-[32px] border border-amber-200 bg-amber-50 p-6 shadow-sm">
          <p className="text-sm font-semibold text-amber-900">Indexing in progress</p>
          <p className="mt-2 text-sm text-amber-800">The legal knowledge base is preparing before queries are enabled.</p>
          <div className="mt-4 h-2 overflow-hidden rounded-full bg-amber-100">
            <div className="h-full rounded-full bg-amber-500 transition-all" style={{ width: `${Math.max(4, Math.round(progress * 100))}%` }} />
          </div>
          <p className="mt-2 text-xs text-amber-800">{notice || 'Preparing legal documents and embeddings.'}</p>
          <div className="mt-4">
            <LoadingSkeleton />
          </div>
        </section>
      ) : null}

      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <h2 className="text-2xl font-semibold text-slate-900">Legal Consultation</h2>
        <p className="mt-2 text-sm leading-7 text-slate-600">Describe the issue in plain language. CounselAI will return a grounded response using retrieved legal context.</p>
        <textarea
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Describe your legal issue here..."
          className="mt-5 min-h-[180px] w-full rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm outline-none focus:border-[#0B1F3A]"
        />
        <div className="mt-4 flex flex-wrap gap-2">
          {examplePrompts.map((prompt) => (
            <button key={prompt} type="button" onClick={() => setQuery(prompt)} className="rounded-full border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 transition hover:bg-slate-50">
              {prompt}
            </button>
          ))}
        </div>
        <button onClick={handleSubmit} disabled={loading || !ready} className="mt-6 rounded-full bg-[#0B1F3A] px-5 py-3 text-sm font-semibold text-white transition disabled:opacity-70">
          {loading ? 'Analyzing... (this may take up to 30s)' : ready ? 'Submit' : 'Waiting for indexing'}
        </button>
        {loading ? <div className="mt-4"><LoadingSpinner /></div> : null}
        {error ? <div className="mt-4"><ErrorCard message={error} /></div> : null}
        {notice && ready ? <div className="mt-4"><SuccessToast message={notice} /></div> : null}
      </section>

      {result ? (
        <section className="space-y-4 rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-2xl bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Detected Legal Domain</p>
              <p className="mt-2 text-lg font-semibold text-slate-900">{result.legal_domain || 'Not enough context'}</p>
            </div>
            <div className="rounded-2xl bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Issue Summary</p>
              <p className="mt-2 text-sm leading-7 text-slate-700">{result.issue_summary}</p>
            </div>
          </div>

          <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
            <p className="text-xs uppercase tracking-[0.28em] text-amber-700">Retrieved Summary</p>
            <p className="mt-3 text-sm leading-7 text-slate-700">{result.retrieved_summary}</p>
          </div>

          <div className="rounded-2xl border border-[#0B1F3A] bg-[#0B1F3A] p-5 text-white shadow-sm">
            <p className="text-xs uppercase tracking-[0.28em] text-white/70">Call to Action</p>
            <p className="mt-3 text-sm leading-7 text-white/95">{result.call_to_action}</p>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-amber-700">Applicable Acts</p>
              <div className="mt-3">{renderBadges(result.applicable_acts)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Relevant Sections</p>
              <div className="mt-3">{renderBadges(result.relevant_sections)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Relevant Constitutional Articles</p>
              <div className="mt-3">{renderBadges(result.constitutional_articles)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Evidence Required</p>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
                {result.evidence_required.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Authorities</p>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
                {result.authorities.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Suggested Next Steps</p>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
                {result.next_steps.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
            <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Explanation</p>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-7 text-slate-700">{result.explanation}</p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5 text-sm leading-7 text-slate-600">{result.disclaimer}</div>
        </section>
      ) : null}
    </div>
  );
}

export default LegalConsultation;

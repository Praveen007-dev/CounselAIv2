import { useEffect, useMemo, useState } from 'react';
import ErrorCard from '../components/ErrorCard';
import LoadingSpinner from '../components/LoadingSpinner';
import SuccessToast from '../components/SuccessToast';
import { generateCaseBrief } from '../services/caseBriefService';
import { checkHealth } from '../services/healthService';
import type { CaseBriefResult } from '../types';

function CaseBrief() {
  const [query, setQuery] = useState('');
  const [brief, setBrief] = useState<CaseBriefResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [ready, setReady] = useState(false);
  const sessionId = useMemo(() => sessionStorage.getItem('counselai-session-id') || crypto.randomUUID(), []);

  useEffect(() => {
    sessionStorage.setItem('counselai-session-id', sessionId);
    let mounted = true;

    const poll = async () => {
      try {
        const health = await checkHealth();
        if (mounted) {
          setReady(health.knowledge_base.ready);
        }
      } catch {
        if (mounted) {
          setReady(false);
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

  const handleGenerate = async () => {
    if (!query.trim()) return;
    if (!ready) {
      setError('The legal knowledge base is still indexing. Case brief generation is disabled until it is ready.');
      return;
    }

    setLoading(true);
    setError('');
    setSuccess('');
    try {
      const response = await generateCaseBrief(query, sessionId);
      if (response.success && response.data) {
        setBrief(response.data as CaseBriefResult);
        setSuccess('Case brief generated successfully.');
      } else {
        setError(response.error || 'Could not generate a case brief.');
      }
    } catch {
      setError('The case brief generation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = async () => {
    if (!brief) return;
    const text = [
      `Case Summary: ${brief.case_summary}`,
      `Applicable Laws: ${brief.applicable_laws.join(', ')}`,
      `Relevant Sections: ${brief.relevant_sections.join(', ')}`,
      `Relevant Constitutional Articles: ${brief.relevant_constitutional_articles.join(', ')}`,
      `Evidence Checklist: ${brief.evidence_checklist.join(', ')}`,
      `Questions for Lawyer: ${brief.suggested_questions_for_lawyer.join(', ')}`,
    ].join('\n\n');
    await navigator.clipboard.writeText(text);
    setSuccess('Case brief copied to clipboard.');
  };

  const handlePrint = () => window.print();

  const handleDownloadPdf = () => {
    if (!brief?.pdf_base64) return;
    const binary = atob(brief.pdf_base64);
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index += 1) {
      bytes[index] = binary.charCodeAt(index);
    }
    const blob = new Blob([bytes], { type: 'application/pdf' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'counselai-case-brief.pdf';
    link.click();
    URL.revokeObjectURL(url);
  };

  const renderTags = (items: string[]) => (
    <div className="flex flex-wrap gap-2">
      {items.length
        ? items.map((item) => (
            <span key={item} className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-700">
              {item}
            </span>
          ))
        : <span className="text-sm text-slate-500">No items extracted.</span>}
    </div>
  );

  return (
    <div className="space-y-6">
      {!ready ? <section className="rounded-[32px] border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900 shadow-sm">Case brief generation is paused until the knowledge base is ready.</section> : null}

      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <h2 className="text-2xl font-semibold text-slate-900">Case Brief</h2>
        <p className="mt-2 text-sm leading-7 text-slate-600">Generate a structured lawyer-ready brief from your legal issue and the retrieved context.</p>
        <textarea
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Describe the legal matter you want summarized..."
          className="mt-5 min-h-[140px] w-full rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm outline-none focus:border-[#0B1F3A]"
        />
        <div className="mt-4 flex flex-wrap gap-3">
          <button onClick={handleGenerate} disabled={loading || !ready} className="rounded-full bg-[#0B1F3A] px-5 py-3 text-sm font-semibold text-white transition disabled:opacity-70">
            {loading ? 'Generating...' : ready ? 'Generate Case Brief' : 'Waiting for indexing'}
          </button>
          <button type="button" onClick={handleCopy} disabled={!brief} className="rounded-full border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-50">
            Copy
          </button>
          <button type="button" onClick={handlePrint} disabled={!brief} className="rounded-full border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-50">
            Print
          </button>
          <button type="button" onClick={handleDownloadPdf} disabled={!brief?.pdf_base64} className="rounded-full border border-amber-200 bg-amber-50 px-5 py-3 text-sm font-semibold text-amber-900 transition hover:bg-amber-100 disabled:opacity-50">
            Download PDF
          </button>
        </div>
        {loading ? <div className="mt-4"><LoadingSpinner /></div> : null}
        {error ? <div className="mt-4"><ErrorCard message={error} /></div> : null}
        {success ? <div className="mt-4"><SuccessToast message={success} /></div> : null}
      </section>

      {brief ? (
        <section className="space-y-4 rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
          <h3 className="text-xl font-semibold text-slate-900">Generated Brief</h3>
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
            <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Case Summary</p>
            <p className="mt-3 text-sm leading-7 text-slate-700">{brief.case_summary}</p>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Timeline</p>
              <div className="mt-3">{renderTags(brief.timeline)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Facts</p>
              <div className="mt-3">{renderTags(brief.facts)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Applicable Laws</p>
              <div className="mt-3 flex flex-wrap gap-2">{brief.applicable_laws.map((item) => <span key={item} className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-900">{item}</span>)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Relevant Sections</p>
              <div className="mt-3">{renderTags(brief.relevant_sections)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Relevant Constitutional Articles</p>
              <div className="mt-3">{renderTags(brief.relevant_constitutional_articles)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Evidence Checklist</p>
              <div className="mt-3">{renderTags(brief.evidence_checklist)}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 p-4 lg:col-span-2">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Questions for Lawyer</p>
              <div className="mt-3">{renderTags(brief.suggested_questions_for_lawyer)}</div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}

export default CaseBrief;

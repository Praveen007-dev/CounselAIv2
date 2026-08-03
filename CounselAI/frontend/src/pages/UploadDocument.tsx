import { useEffect, useState } from 'react';
import ErrorCard from '../components/ErrorCard';
import LoadingSkeleton from '../components/LoadingSkeleton';
import LoadingSpinner from '../components/LoadingSpinner';
import SuccessToast from '../components/SuccessToast';
import UploadWidget from '../components/UploadWidget';
import { checkHealth } from '../services/healthService';
import { summarizeDocument, uploadDocument } from '../services/uploadService';
import type { DocumentSummary, UploadResult } from '../types';

function UploadDocument() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null);
  const [summary, setSummary] = useState<DocumentSummary | null>(null);
  const [progress, setProgress] = useState('Checking knowledge base readiness...');
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let mounted = true;

    const poll = async () => {
      try {
        const health = await checkHealth();
        if (mounted) {
          setReady(health.knowledge_base.ready);
          setProgress(health.knowledge_base.message);
        }
      } catch {
        if (mounted) {
          setProgress('Unable to verify knowledge base readiness.');
        }
      }
    };

    void poll();
    const interval = window.setInterval(() => void poll(), 5000);
    return () => {
      mounted = false;
      window.clearInterval(interval);
    };
  }, []);

  const handleUpload = async (file: File) => {
    setLoading(true);
    setError('');
    setSuccess('');
    try {
      const response = await uploadDocument(file, file.name);
      if (response.success && response.data) {
        const result = response.data as UploadResult;
        setUploadResult(result);
        setSuccess(`Document uploaded and indexed with ${result.chunks_indexed} chunks.`);
        const summaryResponse = await summarizeDocument(result.document_id);
        if (summaryResponse.success && summaryResponse.data) {
          setSummary(summaryResponse.data as DocumentSummary);
        }
      } else {
        setError(response.error || 'Upload failed.');
      }
    } catch {
      setError('The document upload could not be completed.');
    } finally {
      setLoading(false);
    }
  };

  const renderSummaryCard = (label: string, value: string[]) => (
    <div className="rounded-2xl border border-slate-200 p-4">
      <p className="text-xs uppercase tracking-[0.28em] text-slate-500">{label}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        {value.length ? value.map((item) => <span key={item} className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">{item}</span>) : <span className="text-sm text-slate-500">Not identified in the uploaded file.</span>}
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {!ready ? (
        <section className="rounded-[32px] border border-amber-200 bg-amber-50 p-6 shadow-sm">
          <p className="text-sm font-semibold text-amber-900">Knowledge base preparation</p>
          <p className="mt-2 text-sm text-amber-800">{progress}</p>
          <div className="mt-4">
            <LoadingSkeleton />
          </div>
        </section>
      ) : null}

      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <h2 className="text-2xl font-semibold text-slate-900">Upload Document</h2>
        <p className="mt-2 text-sm leading-7 text-slate-600">Upload a PDF, DOCX or TXT file for legal ingestion and retrieval.</p>
        <div className="mt-6"><UploadWidget onFileSelect={handleUpload} isUploading={loading} /></div>
        {loading ? <div className="mt-4"><LoadingSpinner /></div> : null}
        {error ? <div className="mt-4"><ErrorCard message={error} /></div> : null}
        {success ? <div className="mt-4"><SuccessToast message={success} /></div> : null}
      </section>

      {uploadResult ? (
        <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
          <h3 className="text-xl font-semibold text-slate-900">Document Summary</h3>
          <div className="mt-4 rounded-2xl bg-slate-50 p-4 text-sm text-slate-700">
            <p><strong>Title:</strong> {uploadResult.title}</p>
            <p className="mt-2"><strong>Filename:</strong> {uploadResult.filename}</p>
            <p className="mt-2"><strong>Chunks Indexed:</strong> {uploadResult.chunks_indexed}</p>
            {uploadResult.processing_time ? <p className="mt-2"><strong>Processing Time:</strong> {uploadResult.processing_time}</p> : null}
          </div>
          {summary ? (
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 p-4 lg:col-span-2">
                <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Executive Summary</p>
                <p className="mt-3 text-sm leading-7 text-slate-700">{summary.executive_summary}</p>
              </div>
              {renderSummaryCard('Parties', summary.parties)}
              {renderSummaryCard('Important Clauses', summary.key_clauses)}
              {renderSummaryCard('Financial Obligations', summary.financial_obligations)}
              {renderSummaryCard('Deadlines', summary.deadlines)}
              {renderSummaryCard('Termination Clauses', summary.termination_clauses)}
              {renderSummaryCard('Confidentiality', summary.confidentiality)}
              {renderSummaryCard('Arbitration', summary.arbitration)}
              {renderSummaryCard('Liability', summary.liability)}
              {renderSummaryCard('Risks', summary.risks)}
            </div>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}

export default UploadDocument;

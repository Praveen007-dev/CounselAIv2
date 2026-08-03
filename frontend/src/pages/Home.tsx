import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import FeatureCards from '../components/FeatureCards';
import HeroSection from '../components/HeroSection';
import LoadingSkeleton from '../components/LoadingSkeleton';
import { checkHealth } from '../services/healthService';
import type { HealthResponse } from '../types';

function Home() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;

    const load = async () => {
      try {
        const response = await checkHealth();
        if (mounted) {
          setHealth(response);
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    };

    void load();
    const interval = window.setInterval(() => void load(), 5000);

    return () => {
      mounted = false;
      window.clearInterval(interval);
    };
  }, []);

  return (
    <div className="space-y-8">
      <HeroSection />
      <FeatureCards />

      <section className="grid gap-4 rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm lg:grid-cols-4">
        {loading ? <LoadingSkeleton /> : null}
        {health ? (
          <>
            <div className="rounded-2xl bg-slate-50 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">Knowledge Base</p>
              <p className="mt-2 text-sm font-semibold text-slate-900">{health.knowledge_base.ready ? 'Ready' : 'Indexing'}</p>
              <p className="mt-1 text-xs text-slate-600">{Math.round(health.knowledge_base.progress * 100)}% complete</p>
            </div>
            <div className="rounded-2xl bg-slate-50 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">PostgreSQL</p>
              <p className="mt-2 text-sm font-semibold text-slate-900">{health.postgres.status}</p>
              <p className="mt-1 text-xs text-slate-600">{health.postgres.detail}</p>
            </div>
            <div className="rounded-2xl bg-slate-50 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">FAISS</p>
              <p className="mt-2 text-sm font-semibold text-slate-900">{health.faiss.status}</p>
              <p className="mt-1 text-xs text-slate-600">{health.faiss.detail}</p>
            </div>
            <div className="rounded-2xl bg-slate-50 p-4">
              <p className="text-xs uppercase tracking-[0.28em] text-slate-500">NVIDIA NIM</p>
              <p className="mt-2 text-sm font-semibold text-slate-900">{health.nvidia.status}</p>
              <p className="mt-1 text-xs text-slate-600">{health.nvidia.detail}</p>
            </div>
          </>
        ) : null}
      </section>

      <section className="grid gap-6 rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm lg:grid-cols-[1.2fr_0.8fr]">
        <div>
          <h2 className="text-2xl font-semibold text-slate-900">How CounselAI works</h2>
          <div className="mt-4 space-y-4 text-sm leading-7 text-slate-600">
            <p>1. Describe your issue in everyday language.</p>
            <p>2. Upload supporting legal documents or evidence.</p>
            <p>3. Ask questions and receive grounded guidance backed by retrieved context only.</p>
          </div>
        </div>
        <div className="rounded-2xl bg-slate-50 p-6">
          <h3 className="text-lg font-semibold text-slate-900">Technology stack</h3>
          <ul className="mt-4 space-y-2 text-sm text-slate-600">
            <li>• FastAPI backend</li>
            <li>• NVIDIA NIM for chat and embeddings</li>
            <li>• FAISS vector retrieval</li>
            <li>• React + Tailwind frontend</li>
          </ul>
        </div>
      </section>

      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 className="text-2xl font-semibold text-slate-900">Ready to begin?</h2>
            <p className="mt-2 text-sm text-slate-600">Start with a consultation request or upload a legal document to build a grounded case file. Querying is available only after indexing completes.</p>
          </div>
          <div className="flex gap-3">
            <Link to="/consult" className="rounded-full bg-[#0B1F3A] px-5 py-3 text-sm font-semibold text-white">Start Consultation</Link>
            <Link to="/upload" className="rounded-full border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-700">Upload Document</Link>
          </div>
        </div>
      </section>
    </div>
  );
}

export default Home;

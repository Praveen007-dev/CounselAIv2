import { ArrowRight, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';

function HeroSection() {
  return (
    <section className="rounded-[32px] border border-slate-200 bg-gradient-to-br from-slate-900 to-slate-800 p-8 text-white shadow-[0_20px_80px_rgba(11,31,58,0.16)] lg:p-12">
      <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
        <div className="max-w-2xl">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-sm text-slate-200">
            <ShieldCheck size={16} className="text-[#D4AF37]" />
            Grounded legal assistance for India
          </div>
          <h1 className="text-4xl font-semibold leading-tight sm:text-5xl">
            Ask legal questions with context, not guesswork.
          </h1>
          <p className="mt-4 text-lg text-slate-300">
            CounselAI combines NVIDIA NIM inference with retrieval-augmented generation so citizens and professionals can get grounded legal guidance from uploaded legal documents.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/consult" className="inline-flex items-center gap-2 rounded-full bg-[#D4AF37] px-5 py-3 font-semibold text-slate-900 transition hover:opacity-90">
              Get Started <ArrowRight size={18} />
            </Link>
            <Link to="/upload" className="rounded-full border border-white/20 px-5 py-3 font-semibold text-white transition hover:bg-white/10">
              Upload a document
            </Link>
          </div>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/10 p-6 backdrop-blur">
          <p className="text-sm uppercase tracking-[0.35em] text-slate-300">Legal-first workflow</p>
          <ul className="mt-4 space-y-2 text-sm text-slate-200">
            <li>• Describe your issue in plain language</li>
            <li>• Upload legal documents and evidence</li>
            <li>• Receive grounded answers with retrieved context</li>
          </ul>
        </div>
      </div>
    </section>
  );
}

export default HeroSection;

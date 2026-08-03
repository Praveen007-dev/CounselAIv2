function About() {
  return (
    <div className="space-y-6">
      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <h2 className="text-2xl font-semibold text-slate-900">About CounselAI</h2>
        <p className="mt-3 text-sm leading-7 text-slate-600">CounselAI is a grounded legal assistance experience built for Indian citizens, legal researchers, and professionals. It uses retrieval-augmented generation and NVIDIA NIM to respond only from uploaded legal documents and retrieved context.</p>
      </section>
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
          <h3 className="text-xl font-semibold text-slate-900">Why NVIDIA NIM?</h3>
          <p className="mt-3 text-sm leading-7 text-slate-600">NVIDIA NIM provides a robust inference layer for chat and embeddings, allowing CounselAI to keep legal responses fast and scalable.</p>
        </div>
        <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
          <h3 className="text-xl font-semibold text-slate-900">How RAG works</h3>
          <p className="mt-3 text-sm leading-7 text-slate-600">When a user asks a question, CounselAI turns the query into an embedding, searches the vector index, retrieves relevant chunks, and uses them to build a grounded answer.</p>
        </div>
      </section>
      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <h3 className="text-xl font-semibold text-slate-900">Disclaimer</h3>
        <p className="mt-3 text-sm leading-7 text-slate-600">CounselAI is an informational tool for legal research and general guidance. It does not replace the advice of a qualified lawyer. Always verify important legal matters with a licensed professional.</p>
      </section>
    </div>
  );
}

export default About;

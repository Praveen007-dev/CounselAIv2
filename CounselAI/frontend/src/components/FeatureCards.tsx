const features = [
  {
    title: 'Grounded Answers',
    description: 'The system replies only from retrieved legal context so it avoids fabricating statutes or articles.',
  },
  {
    title: 'Document-Aware Chat',
    description: 'Upload PDFs, DOCX files, and TXT documents to chat with the legal material in your own workspace.',
  },
  {
    title: 'Case Briefs',
    description: 'Turn legal issues into structured, lawyer-ready briefs with timeline, evidence, and next-step recommendations.',
  },
];

function FeatureCards() {
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      {features.map((feature) => (
        <div key={feature.title} className="rounded-2xl border border-slate-200 bg-slate-50 p-6 shadow-sm">
          <h3 className="text-lg font-semibold text-slate-900">{feature.title}</h3>
          <p className="mt-2 text-sm leading-6 text-slate-600">{feature.description}</p>
        </div>
      ))}
    </div>
  );
}

export default FeatureCards;

const prompts = [
  'Summarize the main obligations in this document.',
  'What are the key deadlines mentioned?',
  'What legal issues are covered here?',
];

type Props = {
  onSelect: (value: string) => void;
};

function SuggestedPrompts({ onSelect }: Props) {
  return (
    <div className="flex flex-wrap gap-2">
      {prompts.map((prompt) => (
        <button
          key={prompt}
          type="button"
          onClick={() => onSelect(prompt)}
          className="rounded-full border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700 transition hover:bg-slate-100"
        >
          {prompt}
        </button>
      ))}
    </div>
  );
}

export default SuggestedPrompts;

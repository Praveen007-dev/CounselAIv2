import { Send } from 'lucide-react';

type Props = {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
};

function MessageInput({ value, onChange, onSubmit, disabled }: Props) {
  return (
    <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm">
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Ask a question about your legal documents"
        className="flex-1 border-0 bg-transparent text-sm outline-none"
        disabled={disabled}
      />
      <button
        type="button"
        onClick={onSubmit}
        disabled={disabled || !value.trim()}
        className="rounded-full bg-[#0B1F3A] p-2 text-white transition disabled:cursor-not-allowed disabled:opacity-60"
      >
        <Send size={16} />
      </button>
    </div>
  );
}

export default MessageInput;

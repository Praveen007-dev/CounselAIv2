type Props = {
  role: 'user' | 'assistant';
  content: string;
};

function ChatBubble({ role, content }: Props) {
  const isUser = role === 'user';
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-6 shadow-sm ${isUser ? 'bg-[#0B1F3A] text-white' : 'border border-slate-200 bg-white text-slate-700'}`}>
        {content}
      </div>
    </div>
  );
}

export default ChatBubble;

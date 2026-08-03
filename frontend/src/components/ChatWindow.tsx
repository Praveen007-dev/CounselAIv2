import type { RefObject } from 'react';
import ChatBubble from './ChatBubble';
import LoadingSpinner from './LoadingSpinner';
import type { ChatMessageShape } from '../types';

type Props = {
  messages: ChatMessageShape[];
  loading: boolean;
  bottomRef: RefObject<HTMLDivElement>;
};

function ChatWindow({ messages, loading, bottomRef }: Props) {
  return (
    <div className="max-h-[420px] space-y-3 overflow-y-auto pr-2">
      {messages.map((message) => (
        <ChatBubble key={message.id} role={message.role} content={message.content} />
      ))}
      {loading ? <LoadingSpinner /> : null}
      <div ref={bottomRef} />
    </div>
  );
}

export default ChatWindow

import { useEffect, useMemo, useRef, useState } from 'react';
import ErrorCard from '../components/ErrorCard';
import MessageInput from '../components/MessageInput';
import ChatWindow from '../components/ChatWindow';
import SuggestedPrompts from '../components/SuggestedPrompts';
import { useLocalStorage } from '../hooks/useLocalStorage';
import { chatWithDocument } from '../services/chatService';
import { checkHealth } from '../services/healthService';
import type { ChatMessageShape } from '../types';

function Chat() {
  const [messages, setMessages] = useLocalStorage<ChatMessageShape[]>('counselai-chat', []);
  const [draft, setDraft] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [ready, setReady] = useState(false);
  const [progress, setProgress] = useState(0);
  const bottomRef = useRef<HTMLDivElement>(null);
  const sessionId = useMemo(() => sessionStorage.getItem('counselai-session-id') || crypto.randomUUID(), []);

  const initialAssistant = useMemo(
    () => ({
      id: 'assistant-intro',
      role: 'assistant' as const,
      content: 'Ask a question about your uploaded legal documents and I will respond using the retrieved context.',
    }),
    [],
  );

  useEffect(() => {
    sessionStorage.setItem('counselai-session-id', sessionId);
    if (!messages.length) {
      setMessages([initialAssistant]);
    }
  }, [initialAssistant, messages.length, sessionId, setMessages]);

  useEffect(() => {
    let mounted = true;

    const poll = async () => {
      try {
        const health = await checkHealth();
        if (mounted) {
          setReady(health.knowledge_base.ready);
          setProgress(health.knowledge_base.progress);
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
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const onSubmit = async (value = draft) => {
    if (!value.trim()) {
      return;
    }
    if (!ready) {
      setError('The legal knowledge base is still indexing. Please wait until querying is enabled.');
      return;
    }

    const nextUserMessage: ChatMessageShape = { id: crypto.randomUUID(), role: 'user', content: value.trim() };
    setMessages((prev) => [...prev, nextUserMessage]);
    setDraft('');
    setLoading(true);
    setError('');
    try {
      const response = await chatWithDocument(value.trim(), sessionId);
      if (response.success && response.data) {
        const answer = response.data as { explanation?: string };
        const nextAssistantMessage: ChatMessageShape = {
          id: crypto.randomUUID(),
          role: 'assistant',
          content: answer.explanation || 'No answer was produced.',
        };
        setMessages((prev) => [...prev, nextAssistantMessage]);
      } else {
        setError(response.error || 'Unable to answer the question.');
      }
    } catch {
      setError('The chat request failed. Please try again after the knowledge base becomes ready.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 className="text-2xl font-semibold text-slate-900">Chat With Document</h2>
            <p className="mt-2 text-sm text-slate-600">Ask follow-up questions and keep the conversation in the current browser session.</p>
          </div>
          <div className="rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-600">Knowledge base readiness: {ready ? '100%' : `${Math.round(progress * 100)}%`}</div>
        </div>
      </section>

      <section className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <div className="rounded-[28px] border border-slate-200 bg-slate-50 p-4">
          {!ready ? <div className="mb-4 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Querying is paused while indexing completes.</div> : null}
          <ChatWindow messages={messages} loading={loading} bottomRef={bottomRef} />
          <div className="mt-4 space-y-3">
            <SuggestedPrompts onSelect={(value) => setDraft(value)} />
            <MessageInput value={draft} onChange={setDraft} onSubmit={() => onSubmit()} disabled={loading || !ready} />
          </div>
        </div>
        {error ? <div className="mt-4"><ErrorCard message={error} /></div> : null}
      </section>
    </div>
  );
}

export default Chat;

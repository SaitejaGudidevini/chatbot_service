import { MessageList } from '../components/chat/MessageList'
import { ChatInput } from '../components/chat/ChatInput'
import { useChat } from '../hooks/use-chat'
import { useChatStore } from '../stores/chat-store'

export function ChatPage() {
  const messages = useChatStore((s) => s.messages)
  const chatMutation = useChat()

  return (
    <div className="flex flex-col h-full items-center">
      <MessageList messages={messages} />
      <ChatInput
        onSend={(q) => chatMutation.mutate(q)}
        disabled={chatMutation.isPending}
      />
    </div>
  )
}

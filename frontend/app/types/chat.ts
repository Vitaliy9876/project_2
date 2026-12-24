export interface ChatUser {
  id: string
  display_name: string
  identity_type: string
  avatar_url?: string | null
}

export interface ChatMember {
  user_id: string
  display_name: string
  identity_type: string
  avatar_url?: string | null
  joined_at: string
}

export interface ChatDetails {
  id: string
  kind: 'direct' | 'group'
  title: string
  owner_id: string | null
  created_at: string
  updated_at: string
  members: ChatMember[]
}

export interface ChatMessage {
  id: string
  chat_id: string
  sender: ChatUser
  text: string
  created_at: string
}

export interface ChatMessageListResponse {
  items: ChatMessage[]
}

export interface ChatSummary {
  id: string
  kind: 'direct' | 'group'
  title: string
  avatar_url?: string | null
  updated_at: string
  last_message: ChatMessage | null
}

export interface ChatListResponse {
  items: ChatSummary[]
}

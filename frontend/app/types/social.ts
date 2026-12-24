export interface SocialUser {
  user_id: string
  display_name: string
  identity_type: string
  avatar_url?: string | null
}

export interface UserSearchResponse {
  items: SocialUser[]
}

export interface PublicUserProfile {
  user_id: string
  display_name: string
  identity_type: string
  status: string
  created_at: string
  avatar_url?: string | null
}

export type FriendshipState =
  | 'none'
  | 'outgoing_pending'
  | 'incoming_pending'
  | 'friends'
  | 'self'

export interface FriendshipStatus {
  user_id: string
  status: FriendshipState
  friendship_id: string | null
  since: string | null
}

export interface FriendResponse {
  friendship_id: string
  user: SocialUser
  since: string
}

export interface FriendItem {
  friendship_id: string
  user: SocialUser
  since: string
}

export interface FriendListResponse {
  items: FriendItem[]
}

export interface FriendRequestItem {
  id: string
  user: SocialUser
  created_at: string
}

export interface FriendRequestListResponse {
  items: FriendRequestItem[]
}

export interface FriendRequestCreated {
  id: string
  user: SocialUser
  status: string
  created_at: string
}

export interface FeedAuthor {
  id: string
  display_name: string
  identity_type: string
  avatar_url?: string | null
}

export interface FeedPost {
  id: string
  author: FeedAuthor
  text: string
  created_at: string
  likes_count: number
  comments_count: number
  liked_by_me: boolean
}

export interface FeedResponse {
  items: FeedPost[]
}

export interface PostLikeResult {
  post_id: string
  likes_count: number
  liked_by_me: boolean
}

export interface FeedComment {
  id: string
  post_id: string
  author: FeedAuthor
  text: string
  created_at: string
}

export interface FeedCommentListResponse {
  items: FeedComment[]
}

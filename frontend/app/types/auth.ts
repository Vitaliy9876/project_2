export type IdentityType = 'email' | 'phone' | 'username'

export interface RegisterPayload {
  identity_type: IdentityType
  identifier: string
  password: string
  display_name?: string
}

export interface RegisterResponse {
  user_id: string
  status: string
  identity_type: IdentityType
  identifier: string
}

export interface LoginPayload {
  identifier: string
  password: string
}

export interface UserBrief {
  id: string
  status: string
  created_at: string
  display_name?: string | null
  avatar_url?: string | null
}

export interface LoginResponse {
  access_token: string
  token_type: 'bearer'
  user: UserBrief
  expires_at: string
}

export interface UserIdentity {
  identity_type: IdentityType
  identifier: string
}

export interface CurrentUser {
  user_id: string
  status: string
  created_at: string
  display_name: string | null
  avatar_url: string | null
  identities: UserIdentity[]
}

export interface AvatarResponse {
  avatar_url: string
}

export interface ProfileUpdateResponse {
  display_name: string | null
  avatar_url: string | null
}

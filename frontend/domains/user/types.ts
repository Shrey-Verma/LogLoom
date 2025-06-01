export interface User {
  id: string
  username: string
  email: string
  created_at: string
  has_access: boolean
  is_onboarded: boolean
  connection_id: string
  updated_at: string
  name?: string
  encrypted_connection_provider_data?: string
  share_with_org: boolean
}
